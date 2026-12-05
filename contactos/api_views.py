from django.conf import settings
from django.db.models import Avg, Count, Q
from django.utils import timezone
from rest_framework import filters, generics, permissions, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import AnalisisIA, Contacto, EventoTiempoReal
from .serializers import (
    AnalisisIASerializer,
    ConsultaIAInputSerializer,
    ContactoSerializer,
    EventoTiempoRealSerializer,
    ExtraccionIAInputSerializer,
)
from .services.groq_service import (
    GroqServiceError,
    analizar_contacto,
    consultar_agenda_semantica,
    extraer_contacto_desde_texto,
)
from .services.realtime_service import emitir_evento_tiempo_real


def _error_payload(detail: str, code: str) -> dict:
    return {"detail": detail, "code": code, "status": "error"}


class ContactoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para operaciones CRUD sobre Contactos.
    Requiere autenticacion JWT (Bearer Token).
    Soporta busqueda, ordenamiento, clasificacion IA (GroqCloud) y emision Realtime.
    """

    serializer_class = ContactoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nombre", "correo", "telefono", "direccion", "categoria_ia", "resumen_ia"]
    ordering_fields = ["nombre", "correo", "id", "categoria_ia", "prioridad_ia"]
    ordering = ["nombre"]

    def get_throttles(self):
        if getattr(self, "action", None) == "analizar_ia":
            self.throttle_scope = "ai_inference"
            return [ScopedRateThrottle()]
        return []

    def get_queryset(self):
        qs = Contacto.objects.all().order_by("nombre")
        categoria = self.request.query_params.get("categoria_ia")
        prioridad = self.request.query_params.get("prioridad_ia")
        if categoria:
            qs = qs.filter(categoria_ia__iexact=categoria.strip())
        if prioridad:
            qs = qs.filter(prioridad_ia__iexact=prioridad.strip())
        return qs

    def perform_create(self, serializer):
        contacto = serializer.save()
        actor = getattr(self.request.user, "username", "sistema")
        emitir_evento_tiempo_real(
            tipo_evento="CONTACTO_CREADO",
            etiqueta=f"Nuevo contacto registrado: {contacto.nombre}",
            actor=actor,
            entidad_id=contacto.id,
            categoria=contacto.categoria_ia,
        )

    def perform_update(self, serializer):
        contacto = serializer.save()
        actor = getattr(self.request.user, "username", "sistema")
        emitir_evento_tiempo_real(
            tipo_evento="CONTACTO_ACTUALIZADO",
            etiqueta=f"Contacto actualizado: {contacto.nombre}",
            actor=actor,
            entidad_id=contacto.id,
            categoria=contacto.categoria_ia,
        )

    def perform_destroy(self, instance):
        nombre = instance.nombre
        entidad_id = instance.id
        categoria = instance.categoria_ia
        instance.delete()
        actor = getattr(self.request.user, "username", "sistema")
        emitir_evento_tiempo_real(
            tipo_evento="CONTACTO_ELIMINADO",
            etiqueta=f"Contacto eliminado de la memoria: {nombre}",
            actor=actor,
            entidad_id=entidad_id,
            categoria=categoria,
        )

    @action(detail=False, methods=["get"], permission_classes=[permissions.IsAuthenticated])
    def stats(self, request):
        """
        Retorna estadisticas agregadas de la agenda (proveedores ES03 + metricas IA y Realtime ES04).
        """
        total = Contacto.objects.count()
        gmail_count = Contacto.objects.filter(correo__icontains="@gmail.com").count()
        outlook_count = Contacto.objects.filter(
            Q(correo__icontains="@outlook.com") | Q(correo__icontains="@hotmail.com")
        ).count()
        inacap_count = Contacto.objects.filter(correo__icontains="@inacap.cl").count()
        otros_count = total - (gmail_count + outlook_count + inacap_count)

        cat_rows = Contacto.objects.values("categoria_ia").annotate(total=Count("id"))
        categorias_ia = {
            "Academico": 0,
            "Profesional": 0,
            "Personal": 0,
            "Soporte": 0,
            "Sin Clasificar": 0,
        }
        for row in cat_rows:
            key = row["categoria_ia"] or "Sin Clasificar"
            categorias_ia[key] = row["total"]

        prio_rows = Contacto.objects.values("prioridad_ia").annotate(total=Count("id"))
        prioridades_ia = {"alta": 0, "media": 0, "baja": 0}
        for row in prio_rows:
            key = row["prioridad_ia"] or "media"
            prioridades_ia[key] = row["total"]

        ia_agg = AnalisisIA.objects.filter(exito=True).aggregate(
            total=Count("id"),
            avg_ms=Avg("latencia_ms"),
        )

        return Response(
            {
                "total_contactos": total,
                "proveedores": {
                    "gmail": gmail_count,
                    "outlook": outlook_count,
                    "inacap": inacap_count,
                    "otros": max(0, otros_count),
                },
                "categorias_ia": categorias_ia,
                "prioridades_ia": prioridades_ia,
                "total_analisis_ia": ia_agg["total"] or 0,
                "latencia_promedio_ia_ms": round(ia_agg["avg_ms"] or 0),
                "ultimos_eventos_count": EventoTiempoReal.objects.count(),
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="analizar-ia",
        permission_classes=[permissions.IsAuthenticated],
    )
    def analizar_ia(self, request, pk=None):
        """
        Ejecuta clasificacion contextual con GroqCloud sobre un contacto real,
        persiste el resultado en Contacto + AnalisisIA y emite evento Realtime.
        """
        contacto = self.get_object()
        actor = getattr(request.user, "username", "sistema")

        try:
            resultado = analizar_contacto(contacto)
        except GroqServiceError as exc:
            AnalisisIA.objects.create(
                contacto=contacto,
                usuario=request.user,
                tipo="clasificacion",
                entrada=f"Contacto #{contacto.id}: {contacto.nombre} ({contacto.correo})",
                resultado_json={},
                resumen="",
                modelo=getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b"),
                latencia_ms=0,
                exito=False,
                error_detalle=str(exc),
            )
            return Response(
                _error_payload(str(exc), exc.code),
                status=exc.status_code,
            )

        contacto.categoria_ia = resultado["categoria"]
        contacto.prioridad_ia = resultado["prioridad"]
        contacto.etiquetas_ia = resultado["etiquetas"]
        contacto.resumen_ia = resultado["resumen_perfil"]
        contacto.sugerencia_ia = resultado["sugerencia_accion"]
        contacto.ultima_evaluacion_ia = timezone.now()
        contacto.save(
            update_fields=[
                "categoria_ia",
                "prioridad_ia",
                "etiquetas_ia",
                "resumen_ia",
                "sugerencia_ia",
                "ultima_evaluacion_ia",
            ]
        )

        analisis = AnalisisIA.objects.create(
            contacto=contacto,
            usuario=request.user,
            tipo="clasificacion",
            entrada=f"Contacto #{contacto.id}: {contacto.nombre} | {contacto.correo}",
            resultado_json=resultado,
            resumen=resultado["resumen_perfil"],
            modelo=resultado["modelo"],
            latencia_ms=resultado["latencia_ms"],
            exito=True,
        )

        emitir_evento_tiempo_real(
            tipo_evento="ANALISIS_IA_COMPLETADO",
            etiqueta=f"IA clasifico a {contacto.nombre} como {contacto.categoria_ia} ({contacto.prioridad_ia})",
            actor=actor,
            entidad_id=contacto.id,
            categoria=contacto.categoria_ia,
        )

        return Response(
            {
                "status": "success",
                "contacto": ContactoSerializer(contacto).data,
                "analisis": AnalisisIASerializer(analisis).data,
            },
            status=status.HTTP_200_OK,
        )


class ConsultaSemanticaIAView(APIView):
    """Consulta semantica y recomendaciones sobre los contactos reales usando GroqCloud."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_inference"

    def post(self, request):
        serializer = ConsultaIAInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        pregunta = serializer.validated_data["pregunta"]

        contactos_qs = Contacto.objects.all().order_by("nombre")
        if not contactos_qs.exists():
            return Response(
                _error_payload(
                    "No hay contactos registrados en la agenda para analizar.",
                    "agenda_empty",
                ),
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            resultado = consultar_agenda_semantica(pregunta, contactos_qs)
        except GroqServiceError as exc:
            AnalisisIA.objects.create(
                usuario=request.user,
                tipo="consulta",
                entrada=pregunta,
                resultado_json={},
                modelo=getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b"),
                exito=False,
                error_detalle=str(exc),
            )
            return Response(
                _error_payload(str(exc), exc.code),
                status=exc.status_code,
            )

        recomendados_qs = Contacto.objects.filter(id__in=resultado["contactos_recomendados"])
        recomendados_data = ContactoSerializer(recomendados_qs, many=True).data

        analisis = AnalisisIA.objects.create(
            usuario=request.user,
            tipo="consulta",
            entrada=pregunta,
            resultado_json=resultado,
            resumen=resultado["respuesta"][:250],
            modelo=resultado["modelo"],
            latencia_ms=resultado["latencia_ms"],
            exito=True,
        )

        emitir_evento_tiempo_real(
            tipo_evento="CONSULTA_IA_EJECUTADA",
            etiqueta=f"Consulta semantica IA completada ({len(recomendados_data)} coincidencias)",
            actor=getattr(request.user, "username", "sistema"),
            categoria="IA",
        )

        return Response(
            {
                "status": "success",
                "respuesta": resultado["respuesta"],
                "contactos_recomendados": recomendados_data,
                "insights": resultado["insights"],
                "accion_sugerida": resultado["accion_sugerida"],
                "modelo": resultado["modelo"],
                "latencia_ms": resultado["latencia_ms"],
                "analisis_id": analisis.id,
            },
            status=status.HTTP_200_OK,
        )


class ExtraerContactoIAView(APIView):
    """Extrae datos estructurados de contacto desde texto libre mediante GroqCloud."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_inference"

    def post(self, request):
        serializer = ExtraccionIAInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        texto = serializer.validated_data["texto"]

        try:
            extraido = extraer_contacto_desde_texto(texto)
        except GroqServiceError as exc:
            AnalisisIA.objects.create(
                usuario=request.user,
                tipo="extraccion",
                entrada=texto[:500],
                resultado_json={},
                modelo=getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b"),
                exito=False,
                error_detalle=str(exc),
            )
            return Response(
                _error_payload(str(exc), exc.code),
                status=exc.status_code,
            )

        # Validacion preliminar contra las reglas del modelo Contacto
        check_serializer = ContactoSerializer(
            data={
                "nombre": extraido["nombre"],
                "correo": extraido["correo"],
                "telefono": extraido["telefono"],
                "direccion": extraido["direccion"],
            }
        )
        es_valido = check_serializer.is_valid()
        errores_validacion = {} if es_valido else check_serializer.errors

        analisis = AnalisisIA.objects.create(
            usuario=request.user,
            tipo="extraccion",
            entrada=texto[:500],
            resultado_json=extraido,
            resumen=f"Extraido: {extraido['nombre'] or 'Sin nombre'} (confianza {extraido['confianza']})",
            modelo=extraido["modelo"],
            latencia_ms=extraido["latencia_ms"],
            exito=True,
        )

        emitir_evento_tiempo_real(
            tipo_evento="EXTRACCION_IA_EJECUTADA",
            etiqueta="Extraccion inteligente de contacto lista para revision",
            actor=getattr(request.user, "username", "sistema"),
            categoria="IA",
        )

        return Response(
            {
                "status": "success",
                "borrador": {
                    "nombre": extraido["nombre"],
                    "correo": extraido["correo"],
                    "telefono": extraido["telefono"],
                    "direccion": extraido["direccion"],
                },
                "confianza": extraido["confianza"],
                "notas": extraido["notas"],
                "listo_para_guardar": es_valido,
                "errores_validacion": errores_validacion,
                "modelo": extraido["modelo"],
                "latencia_ms": extraido["latencia_ms"],
                "analisis_id": analisis.id,
            },
            status=status.HTTP_200_OK,
        )


class HistorialAnalisisIAView(generics.ListAPIView):
    """Lista los ultimos 20 analisis ejecutados por GroqCloud."""

    serializer_class = AnalisisIASerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return AnalisisIA.objects.select_related("contacto", "usuario").all()[:20]


class EventoTiempoRealListView(generics.ListAPIView):
    """Lista los ultimos 25 eventos no-PII emitidos en el canal Realtime."""

    serializer_class = EventoTiempoRealSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        canal = getattr(settings, "REALTIME_CHANNEL", "world-machine-agenda")
        return EventoTiempoReal.objects.filter(canal=canal)[:25]


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def realtime_config_view(request):
    """
    Entrega los parametros publicos de suscripcion a Supabase Realtime
    unicamente a usuarios autenticados mediante JWT.
    """
    supabase_url = getattr(settings, "SUPABASE_URL", "")
    supabase_anon_key = getattr(settings, "SUPABASE_ANON_KEY", "")
    channel_name = getattr(settings, "REALTIME_CHANNEL", "world-machine-agenda")
    enabled = bool(supabase_url and supabase_anon_key)

    return Response(
        {
            "enabled": enabled,
            "provider": "supabase-realtime",
            "supabase_url": supabase_url if enabled else "",
            "supabase_anon_key": supabase_anon_key if enabled else "",
            "table": "contactos_eventotiemporeal",
            "schema": "public",
            "channel": channel_name,
            "filter": f"canal=eq.{channel_name}",
            "rls_protected": True,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def api_status(request):
    """
    Endpoint publico de estado y metadatos de la API REST (ES04).
    Permite comprobar disponibilidad, CORS y estado de integraciones sin exponer secretos.
    """
    user_info = None
    if request.user and request.user.is_authenticated:
        user_info = {
            "username": request.user.username,
            "email": request.user.email,
            "is_staff": request.user.is_staff,
        }

    return Response(
        {
            "status": "operational",
            "api_name": "Agenda de Contactos REST API",
            "theme": "OneShot (The World Machine Edition)",
            "version": "2.0.0 (ES04)",
            "auth_required": True,
            "current_user": user_info,
            "features": {
                "groq_ai_configured": bool(getattr(settings, "GROQ_API_KEY", "")),
                "groq_model": getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b"),
                "supabase_realtime_configured": bool(
                    getattr(settings, "SUPABASE_URL", "")
                    and getattr(settings, "SUPABASE_ANON_KEY", "")
                ),
                "realtime_channel": getattr(settings, "REALTIME_CHANNEL", "world-machine-agenda"),
                "visualizacion_3d_y_graficos": True,
            },
            "endpoints": {
                "token_obtain": "/api/token/",
                "token_refresh": "/api/token/refresh/",
                "contactos_list": "/api/contactos/",
                "contactos_stats": "/api/contactos/stats/",
                "contacto_analizar_ia": "/api/contactos/{id}/analizar-ia/",
                "ia_consultar": "/api/ia/consultar/",
                "ia_extraer_contacto": "/api/ia/extraer-contacto/",
                "ia_historial": "/api/ia/historial/",
                "realtime_config": "/api/realtime/config/",
                "realtime_eventos": "/api/realtime/eventos/",
                "status": "/api/status/",
            },
        }
    )
