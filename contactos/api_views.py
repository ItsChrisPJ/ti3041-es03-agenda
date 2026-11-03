from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Count, Q
from .models import Contacto
from .serializers import ContactoSerializer


class ContactoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para operaciones CRUD sobre Contactos.
    Requiere autenticación JWT (Bearer Token).
    Soporta búsqueda por texto y ordenamiento dinámico.
    """
    queryset = Contacto.objects.all().order_by('nombre')
    serializer_class = ContactoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['nombre', 'correo', 'telefono', 'direccion']
    ordering_fields = ['nombre', 'correo', 'id']
    ordering = ['nombre']

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def stats(self, request):
        """
        Retorna estadísticas agregadas de la agenda (útil para dashboards temáticos).
        """
        total = Contacto.objects.count()
        gmail_count = Contacto.objects.filter(correo__icontains='@gmail.com').count()
        outlook_count = Contacto.objects.filter(
            Q(correo__icontains='@outlook.com') | Q(correo__icontains='@hotmail.com')
        ).count()
        inacap_count = Contacto.objects.filter(correo__icontains='@inacap.cl').count()
        otros_count = total - (gmail_count + outlook_count + inacap_count)

        return Response({
            'total_contactos': total,
            'proveedores': {
                'gmail': gmail_count,
                'outlook': outlook_count,
                'inacap': inacap_count,
                'otros': max(0, otros_count),
            }
        }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def api_status(request):
    """
    Endpoint público de estado y metadatos de la API REST.
    Permite comprobar disponibilidad, CORS y metadatos sin requerir token.
    """
    user_info = None
    if request.user and request.user.is_authenticated:
        user_info = {
            'username': request.user.username,
            'email': request.user.email,
            'is_staff': request.user.is_staff,
        }

    return Response({
        'status': 'operational',
        'api_name': 'Agenda de Contactos REST API',
        'theme': 'OneShot (The World Machine Edition)',
        'version': '1.0.0 (ES03)',
        'auth_required': True,
        'current_user': user_info,
        'endpoints': {
            'token_obtain': '/api/token/',
            'token_refresh': '/api/token/refresh/',
            'contactos_list': '/api/contactos/',
            'contactos_stats': '/api/contactos/stats/',
            'status': '/api/status/',
        }
    })
