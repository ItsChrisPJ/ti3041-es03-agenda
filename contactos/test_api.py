from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Contacto


class ContactoAPITests(APITestCase):
    """
    Suite de pruebas para la API REST de Contactos (DRF + SimpleJWT).
    Verifica autenticación, seguridad, permisos, serializadores y operaciones CRUD.
    """

    def setUp(self):
        # Crear usuario de prueba
        self.username = "niko"
        self.password = "TheWorldMachine123!"
        self.user = User.objects.create_user(
            username=self.username,
            password=self.password,
            email="niko@oneshot.world"
        )

        # Crear contacto inicial
        self.contacto = Contacto.objects.create(
            nombre="Prophetbot",
            telefono="+56911223344",
            correo="prophet@oneshot.world",
            direccion="The Barrens, Dock 4"
        )

        # Obtener tokens JWT para el usuario
        token_url = reverse('token_obtain_pair')
        response = self.client.post(token_url, {
            'username': self.username,
            'password': self.password,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.access_token = response.data['access']
        self.refresh_token = response.data['refresh']

        # URLs de endpoints
        self.list_url = reverse('contacto-list')
        self.detail_url = reverse('contacto-detail', args=[self.contacto.pk])
        self.stats_url = reverse('contacto-stats')
        self.status_url = reverse('api_status')

    def authenticate_client(self):
        """Asigna el Bearer token al cliente de pruebas."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')

    # --- Pruebas de Estado de la API ---

    def test_api_status_public(self):
        """El endpoint /api/status/ debe ser accesible sin autenticación."""
        response = self.client.get(self.status_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'operational')
        self.assertIn('theme', response.data)

    # --- Pruebas de Autenticación SimpleJWT ---

    def test_token_obtain_pair_valid_credentials(self):
        """Obtener token con credenciales válidas retorna 200 y tokens access/refresh."""
        response = self.client.post(reverse('token_obtain_pair'), {
            'username': self.username,
            'password': self.password,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_token_obtain_pair_invalid_credentials(self):
        """Credenciales inválidas retornan 401 Unauthorized."""
        response = self.client.post(reverse('token_obtain_pair'), {
            'username': self.username,
            'password': 'wrongpassword',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_refresh(self):
        """Renovar token usando refresh token válido retorna un nuevo access token."""
        response = self.client.post(reverse('token_refresh'), {
            'refresh': self.refresh_token,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)

    # --- Pruebas de Permisos (Seguridad) ---

    def test_contactos_list_unauthenticated(self):
        """Peticiones sin Bearer Token deben ser rechazadas con 401 Unauthorized."""
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_contacto_create_unauthenticated(self):
        """Creación sin Bearer Token debe ser rechazada con 401 Unauthorized."""
        response = self.client.post(self.list_url, {
            'nombre': 'Cedric',
            'telefono': '+56988776655',
            'correo': 'cedric@oneshot.world',
            'direccion': 'The Refuge Tower'
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Pruebas CRUD Autenticadas ---

    def test_contactos_list_authenticated(self):
        """Usuario autenticado lista los contactos exitosamente."""
        self.authenticate_client()
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # DRF PageNumberPagination retorna estructura con 'results'
        self.assertIn('results', response.data)
        self.assertGreaterEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['nombre'], self.contacto.nombre)

    def test_contacto_create_valid(self):
        """Creación de contacto con datos válidos retorna 201 Created."""
        self.authenticate_client()
        payload = {
            'nombre': 'Alula Bird',
            'telefono': '+56955443322',
            'correo': 'alula@ruins.world',
            'direccion': 'The Glen, Forest Sanctuary'
        }
        response = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['nombre'], payload['nombre'])
        self.assertTrue(Contacto.objects.filter(correo=payload['correo']).exists())

    def test_contacto_create_invalid_name(self):
        """Nombre menor a 3 caracteres debe ser rechazado con 400 Bad Request."""
        self.authenticate_client()
        payload = {
            'nombre': 'Al',
            'telefono': '+56955443322',
            'correo': 'shortname@world.com',
            'direccion': 'The Glen'
        }
        response = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('nombre', response.data)

    def test_contacto_create_invalid_phone(self):
        """Teléfono con menos de 8 dígitos debe ser rechazado con 400 Bad Request."""
        self.authenticate_client()
        payload = {
            'nombre': 'Calamus Bird',
            'telefono': '1234',
            'correo': 'calamus@ruins.world',
            'direccion': 'The Glen'
        }
        response = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('telefono', response.data)

    def test_contacto_create_duplicate_email(self):
        """Correo duplicado debe ser rechazado con 400 Bad Request."""
        self.authenticate_client()
        payload = {
            'nombre': 'Clon Prophetbot',
            'telefono': '+56999887766',
            'correo': self.contacto.correo,  # Correo ya existente
            'direccion': 'The Barrens'
        }
        response = self.client.post(self.list_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('correo', response.data)

    def test_contacto_retrieve_detail(self):
        """Obtener el detalle de un contacto específico retorna 200 OK."""
        self.authenticate_client()
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nombre'], self.contacto.nombre)
        self.assertEqual(response.data['correo'], self.contacto.correo)

    def test_contacto_update_put(self):
        """Actualizar completamente un contacto con PUT retorna 200 OK."""
        self.authenticate_client()
        payload = {
            'nombre': 'Prophetbot Upgrade',
            'telefono': '+56900112233',
            'correo': 'prophet.v2@oneshot.world',
            'direccion': 'The Refuge Central'
        }
        response = self.client.put(self.detail_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.contacto.refresh_from_db()
        self.assertEqual(self.contacto.nombre, 'Prophetbot Upgrade')

    def test_contacto_partial_update_patch(self):
        """Actualización parcial con PATCH modifica solo los campos enviados."""
        self.authenticate_client()
        payload = {'telefono': '+56999001122'}
        response = self.client.patch(self.detail_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.contacto.refresh_from_db()
        self.assertEqual(self.contacto.telefono, '+56999001122')
        self.assertEqual(self.contacto.nombre, 'Prophetbot')  # Sin cambios

    def test_contacto_delete(self):
        """Eliminar un contacto con DELETE retorna 204 No Content."""
        self.authenticate_client()
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Contacto.objects.filter(pk=self.contacto.pk).exists())

    def test_contacto_search_filter(self):
        """Búsqueda por query param '?search=' filtra resultados correctamente."""
        self.authenticate_client()
        Contacto.objects.create(
            nombre="Silver",
            telefono="+56912345678",
            correo="silver@oneshot.world",
            direccion="Barrens Mine"
        )
        response = self.client.get(f"{self.list_url}?search=Silver")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['nombre'], 'Silver')

    def test_contactos_stats(self):
        """Endpoint /api/contactos/stats/ retorna el total y conteo por proveedor."""
        self.authenticate_client()
        response = self.client.get(self.stats_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_contactos', response.data)
        self.assertIn('proveedores', response.data)


from unittest.mock import patch
from django.test import override_settings
from contactos.models import AnalisisIA, EventoTiempoReal
from contactos.services.groq_service import (
    GroqConfigError,
    GroqInvalidResponseError,
    GroqRateLimitError,
    GroqTimeoutError,
)


class ES04AdvancedFeaturesTests(APITestCase):
    """
    Suite de pruebas ES04 para GroqCloud IA, Supabase Realtime (no-PII),
    validaciones de entrada, manejo de errores (429/502/503/504) y stats ampliadas.
    """

    def setUp(self):
        self.username = "niko"
        self.password = "TheWorldMachine123!"
        self.user = User.objects.create_user(
            username=self.username,
            password=self.password,
            email="niko@oneshot.world",
        )
        self.contacto = Contacto.objects.create(
            nombre="Dra. Kip Silverpoint",
            telefono="+56 9 2222 3333",
            correo="kip.research@inacap.cl",
            direccion="Laboratorio de Robots, El Refugio",
        )
        token_resp = self.client.post(
            reverse("token_obtain_pair"),
            {"username": self.username, "password": self.password},
            format="json",
        )
        self.access_token = token_resp.data["access"]
        self.analyze_url = reverse("contacto-analizar-ia", args=[self.contacto.pk])
        self.consultar_url = reverse("ia_consultar")
        self.extraer_url = reverse("ia_extraer_contacto")
        self.historial_url = reverse("ia_historial")
        self.rt_config_url = reverse("realtime_config")
        self.rt_eventos_url = reverse("realtime_eventos")

    def auth(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access_token}")

    @patch("contactos.api_views.analizar_contacto")
    def test_analizar_contacto_ia_success_persists_and_emits_realtime(self, mock_analizar):
        mock_analizar.return_value = {
            "categoria": "Academico",
            "prioridad": "alta",
            "etiquetas": ["inacap", "robotica", "investigacion"],
            "resumen_perfil": "Investigadora principal en robotica aplicada en INACAP.",
            "sugerencia_accion": "Coordinar reunion tecnica de laboratorio esta semana.",
            "modelo": "openai/gpt-oss-120b",
            "latencia_ms": 340,
        }
        self.auth()
        res = self.client.post(self.analyze_url, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.contacto.refresh_from_db()
        self.assertEqual(self.contacto.categoria_ia, "Academico")
        self.assertEqual(self.contacto.prioridad_ia, "alta")
        self.assertEqual(AnalisisIA.objects.filter(contacto=self.contacto, exito=True).count(), 1)
        self.assertTrue(
            EventoTiempoReal.objects.filter(
                tipo_evento="ANALISIS_IA_COMPLETADO", entidad_id=self.contacto.id
            ).exists()
        )

    @patch("contactos.api_views.analizar_contacto", side_effect=GroqConfigError("Sin GROQ_API_KEY"))
    def test_analizar_contacto_ia_missing_key_returns_503(self, _mock):
        self.auth()
        res = self.client.post(self.analyze_url, format="json")
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(res.data["code"], "groq_not_configured")

    @patch("contactos.api_views.analizar_contacto", side_effect=GroqRateLimitError("Rate limit"))
    def test_analizar_contacto_ia_rate_limit_returns_429(self, _mock):
        self.auth()
        res = self.client.post(self.analyze_url, format="json")
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(res.data["code"], "groq_rate_limit")

    @patch("contactos.api_views.analizar_contacto", side_effect=GroqTimeoutError("Timeout"))
    def test_analizar_contacto_ia_timeout_returns_504(self, _mock):
        self.auth()
        res = self.client.post(self.analyze_url, format="json")
        self.assertEqual(res.status_code, status.HTTP_504_GATEWAY_TIMEOUT)
        self.assertEqual(res.data["code"], "groq_timeout")

    @patch("contactos.api_views.analizar_contacto", side_effect=GroqInvalidResponseError("JSON invalido"))
    def test_analizar_contacto_ia_invalid_json_returns_502(self, _mock):
        self.auth()
        res = self.client.post(self.analyze_url, format="json")
        self.assertEqual(res.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(res.data["code"], "groq_invalid_response")

    @patch("contactos.api_views.consultar_agenda_semantica")
    def test_consulta_semantica_ia_success_returns_real_contacts(self, mock_consultar):
        mock_consultar.return_value = {
            "respuesta": "Se encontro a Dra. Kip Silverpoint como contacto academico de INACAP.",
            "contactos_recomendados": [self.contacto.id],
            "insights": ["1 contacto pertenece al dominio @inacap.cl"],
            "accion_sugerida": "Priorizar seguimiento academico.",
            "modelo": "openai/gpt-oss-120b",
            "latencia_ms": 280,
        }
        self.auth()
        res = self.client.post(
            self.consultar_url,
            {"pregunta": "Quienes son de INACAP?"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data["contactos_recomendados"]), 1)
        self.assertEqual(res.data["contactos_recomendados"][0]["id"], self.contacto.id)

    def test_consulta_semantica_ia_invalid_short_question_returns_400(self):
        self.auth()
        res = self.client.post(self.consultar_url, {"pregunta": "hi"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("contactos.api_views.extraer_contacto_desde_texto")
    def test_extraer_contacto_ia_success(self, mock_extraer):
        mock_extraer.return_value = {
            "nombre": "Cedric el Piloto",
            "correo": "cedric.flight@inacap.cl",
            "telefono": "+56 9 9999 0000",
            "direccion": "Hangar del Refugio",
            "confianza": 0.96,
            "notas": "Todos los campos extraidos.",
            "modelo": "openai/gpt-oss-120b",
            "latencia_ms": 250,
        }
        self.auth()
        res = self.client.post(
            self.extraer_url,
            {"texto": "Cedric el Piloto, cedric.flight@inacap.cl, +56 9 9999 0000, Hangar del Refugio"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["listo_para_guardar"])
        self.assertEqual(res.data["borrador"]["correo"], "cedric.flight@inacap.cl")

    def test_extraer_contacto_ia_invalid_short_text_returns_400(self):
        self.auth()
        res = self.client.post(self.extraer_url, {"texto": "corto"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_historial_and_realtime_require_jwt(self):
        self.assertEqual(self.client.get(self.historial_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(self.rt_config_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(self.rt_eventos_url).status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(
        SUPABASE_URL="https://demo.supabase.co",
        SUPABASE_ANON_KEY="demo-anon-key",
        REALTIME_CHANNEL="world-machine-agenda",
    )
    def test_realtime_config_authenticated_and_crud_emits_no_pii_event(self):
        self.auth()
        cfg = self.client.get(self.rt_config_url)
        self.assertEqual(cfg.status_code, status.HTTP_200_OK)
        self.assertTrue(cfg.data["enabled"])
        self.assertEqual(cfg.data["table"], "contactos_eventotiemporeal")

        create_res = self.client.post(
            reverse("contacto-list"),
            {
                "nombre": "Alula Bird",
                "telefono": "+56 9 7777 8888",
                "correo": "alula.es04@ruins.world",
                "direccion": "El Valle, Santuario",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)

        ev_res = self.client.get(self.rt_eventos_url)
        self.assertEqual(ev_res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(ev_res.data), 1)
        # Verificar que el evento no expone PII (correo ni telefono)
        latest_label = ev_res.data[0]["etiqueta"]
        self.assertNotIn("alula.es04@ruins.world", latest_label)
        self.assertNotIn("+56 9 7777 8888", latest_label)

    def test_stats_includes_es04_ai_and_realtime_fields(self):
        self.auth()
        res = self.client.get(reverse("contacto-stats"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("categorias_ia", res.data)
        self.assertIn("prioridades_ia", res.data)
        self.assertIn("total_analisis_ia", res.data)
        self.assertIn("ultimos_eventos_count", res.data)
