from django.conf import settings
from django.contrib.auth.models import User
from django.core.validators import EmailValidator
from django.db import models


class Contacto(models.Model):
    CATEGORIA_CHOICES = [
        ("Academico", "Académico"),
        ("Profesional", "Profesional"),
        ("Personal", "Personal"),
        ("Soporte", "Soporte"),
        ("Sin Clasificar", "Sin Clasificar"),
    ]

    PRIORIDAD_CHOICES = [
        ("alta", "Alta"),
        ("media", "Media"),
        ("baja", "Baja"),
    ]

    nombre = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField(
        validators=[EmailValidator(message="El formato del correo electrónico no es válido.")],
        unique=True,
    )
    direccion = models.CharField(max_length=250)

    # Campos enriquecidos por Inteligencia Artificial (GroqCloud - ES04)
    categoria_ia = models.CharField(
        max_length=30,
        choices=CATEGORIA_CHOICES,
        default="Sin Clasificar",
    )
    prioridad_ia = models.CharField(
        max_length=15,
        choices=PRIORIDAD_CHOICES,
        default="media",
    )
    etiquetas_ia = models.JSONField(default=list, blank=True)
    resumen_ia = models.TextField(blank=True, default="")
    sugerencia_ia = models.CharField(max_length=255, blank=True, default="")
    ultima_evaluacion_ia = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.nombre} ({self.correo})"


class AnalisisIA(models.Model):
    """Registro persistente de inferencias ejecutadas con GroqCloud vinculadas al dominio."""

    TIPO_CHOICES = [
        ("clasificacion", "Clasificación de Contacto"),
        ("consulta", "Consulta Semántica"),
        ("extraccion", "Extracción desde Texto"),
    ]

    contacto = models.ForeignKey(
        Contacto,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analisis_ia",
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analisis_ia",
    )
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    entrada = models.TextField()
    resultado_json = models.JSONField(default=dict)
    resumen = models.TextField(blank=True, default="")
    modelo = models.CharField(max_length=100, default="openai/gpt-oss-120b")
    latencia_ms = models.PositiveIntegerField(default=0)
    exito = models.BooleanField(default=True)
    error_detalle = models.TextField(blank=True, default="")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "Análisis IA"
        verbose_name_plural = "Análisis IA"

    def __str__(self):
        return f"[{self.tipo}] {self.modelo} ({self.latencia_ms}ms)"


class EventoTiempoReal(models.Model):
    """
    Tabla de eventos sanitizados (sin PII) publicada en Supabase Realtime.
    Permite sincronizar múltiples clientes SPA en vivo sin exponer correos ni teléfonos.
    """

    canal = models.CharField(
        max_length=64,
        default=getattr(settings, "REALTIME_CHANNEL", "world-machine-agenda"),
        db_index=True,
    )
    tipo_evento = models.CharField(max_length=40)
    entidad_id = models.IntegerField(null=True, blank=True)
    actor = models.CharField(max_length=64, default="sistema")
    etiqueta = models.CharField(max_length=180)
    categoria = models.CharField(max_length=40, default="Sistema")
    creado_en = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-creado_en"]
        verbose_name = "Evento en Tiempo Real"
        verbose_name_plural = "Eventos en Tiempo Real"

    def __str__(self):
        return f"[{self.tipo_evento}] {self.etiqueta} ({self.actor})"
