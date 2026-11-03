import re
from rest_framework import serializers
from .models import Contacto


class ContactoSerializer(serializers.ModelSerializer):
    """
    Serializador para el modelo Contacto.
    Implementa validaciones de reglas de negocio consistentes con ES01 y ES02.
    """
    class Meta:
        model = Contacto
        fields = ['id', 'nombre', 'telefono', 'correo', 'direccion']
        read_only_fields = ['id']

    def validate_nombre(self, value):
        nombre = value.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError("El nombre debe tener al menos 3 caracteres.")
        return nombre

    def validate_telefono(self, value):
        telefono = value.strip()
        # Permite dígitos, espacios, +, - y paréntesis
        if not re.match(r'^[0-9+\-\s\(\)]+$', telefono):
            raise serializers.ValidationError("El teléfono contiene caracteres no válidos.")
        
        digitos = re.sub(r'\D', '', telefono)
        if len(digitos) < 8:
            raise serializers.ValidationError("El número telefónico debe tener al menos 8 dígitos.")
        return telefono

    def validate_direccion(self, value):
        direccion = value.strip()
        if not direccion:
            raise serializers.ValidationError("La dirección no puede estar vacía.")
        return direccion
