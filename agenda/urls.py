"""
URL configuration for agenda project (ES03).
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from contactos.api_views import ContactoViewSet, api_status

# Configuración del Router de Django REST Framework
router = DefaultRouter()
router.register(r'contactos', ContactoViewSet, basename='contacto')

urlpatterns = [
    # Panel de administración de Django
    path('admin/', admin.site.urls),

    # Autenticación JWT (SimpleJWT)
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Autenticación para Browsable API de DRF
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),

    # Estado y metadatos de la API
    path('api/status/', api_status, name='api_status'),

    # Endpoints RESTful (/api/contactos/)
    path('api/', include(router.urls)),

    # Vistas web tradicionales Django (manteniendo compatibilidad con ES01 y ES02)
    path('', include('contactos.urls')),
]
