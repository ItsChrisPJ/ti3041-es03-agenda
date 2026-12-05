"""
URL configuration for agenda project (ES03 + ES04).
"""

from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from contactos.api_views import (
    ConsultaSemanticaIAView,
    ContactoViewSet,
    EventoTiempoRealListView,
    ExtraerContactoIAView,
    HistorialAnalisisIAView,
    api_status,
    realtime_config_view,
)

# Configuracion del Router de Django REST Framework
router = DefaultRouter()
router.register(r"contactos", ContactoViewSet, basename="contacto")

urlpatterns = [
    # Panel de administracion de Django
    path("admin/", admin.site.urls),

    # Autenticacion JWT (SimpleJWT)
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    # Autenticacion para Browsable API de DRF
    path("api-auth/", include("rest_framework.urls", namespace="rest_framework")),

    # Estado y metadatos de la API
    path("api/status/", api_status, name="api_status"),

    # Endpoints Inteligencia Artificial (GroqCloud - ES04)
    path("api/ia/consultar/", ConsultaSemanticaIAView.as_view(), name="ia_consultar"),
    path("api/ia/extraer-contacto/", ExtraerContactoIAView.as_view(), name="ia_extraer_contacto"),
    path("api/ia/historial/", HistorialAnalisisIAView.as_view(), name="ia_historial"),

    # Endpoints Tiempo Real (Supabase Realtime - ES04)
    path("api/realtime/config/", realtime_config_view, name="realtime_config"),
    path("api/realtime/eventos/", EventoTiempoRealListView.as_view(), name="realtime_eventos"),

    # Endpoints RESTful (/api/contactos/)
    path("api/", include(router.urls)),

    # Vistas web tradicionales Django (compatibilidad con ES01 y ES02)
    path("", include("contactos.urls")),
]
