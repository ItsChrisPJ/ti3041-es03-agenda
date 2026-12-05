import re
from rest_framework import serializers
from .models import AnalisisIA, Contacto, EventoTiempoReal


class ContactoSerializer(serializers.ModelSerializer):
    """
    Serializador para el modelo Contacto.
    Conserva las validaciones estrictas de ES03 y expone campos enriquecidos por IA (solo lectura).
    """

    class Meta:
        model = Contacto
        fields = [
            "id",
            "nombre",
            "telefono",
            "correo",
            "direccion",
            "categoria_ia",
            "prioridad_ia",
            "etiquetas_ia",
            "resumen_ia",
            "sugerencia_ia",
            "ultima_evaluacion_ia",
        ]
        read_only_fields = [
            "id",
            "categoria_ia",
            "prioridad_ia",
            "etiquetas_ia",
            "resumen_ia",
            "sugerencia_ia",
            "ultima_evaluacion_ia",
        ]

    def validate_nombre(self, value):
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError("El nombre debe tener al menos 3 caracteres.")
        return nombre

    def validate_telefono(self, value):
        telefono = value.strip()
        # Permite digitos, espacios, +, - y parentesis
        if not re.match(r"^[0-9+\-\s\(\)]+$", telefono):
            raise serializers.ValidationError("El teléfono contiene caracteres no válidos.")

        digitos = re.sub(r"\D", "", telefono)
        if len(digitos) < 8:
            raise serializers.ValidationError("El número telefónico debe tener al menos 8 dígitos.")
        return telefono

    def validate_direccion(self, value):
        direccion = value.strip()
        if not direccion:
            raise serializers.ValidationError("La dirección no puede estar vacía.")
        return direccion


class AnalisisIASerializer(serializers.ModelSerializer):
    contacto_nombre = serializers.CharField(source="contacto.nombre", read_only=True, default=None)
    usuario_username = serializers.CharField(source="usuario.username", read_only=True, default=None)

    class Meta:
        model = AnalisisIA
        fields = [
            "id",
            "contacto",
            "contacto_nombre",
            "usuario_username",
            "tipo",
            "entrada",
            "resultado_json",
            "resumen",
            "modelo",
            "latencia_ms",
            "exito",
            "error_detalle",
            "creado_en",
        ]
        read_only_fields = fields


class EventoTiempoRealSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventoTiempoReal
        fields = [
            "id",
            "canal",
            "tipo_evento",
            "entidad_id",
            "actor",
            "etiqueta",
            "categoria",
            "creado_en",
        ]
        read_only_fields = fields


class ConsultaIAInputSerializer(serializers.Serializer):
    pregunta = serializers.CharField(
        min_length=4,
        max_length=500,
        trim_whitespace=True,
        error_messages={
            "blank": "Debes ingresar una consulta para The World Machine Oracle.",
            "min_length": "La consulta debe tener al menos 4 caracteres.",
            "max_length": "La consulta no puede superar los 500 caracteres.",
        },
    )


class ExtraccionIAInputSerializer(serializers.Serializer):
    texto = serializers.CharField(
        min_length=10,
        max_length=1500,
        trim_whitespace=True,
        error_messages={
            "blank": "Debes pegar texto o firma de contacto para extraer.",
            "min_length": "El texto a analizar debe tener al menos 10 caracteres.",
            "max_length": "El texto no puede superar los 1500 caracteres.",
        },
    )
