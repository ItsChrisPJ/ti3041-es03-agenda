"""
Servicio de emision de eventos en tiempo real (Supabase Realtime).
Registra eventos no-PII en la tabla contactos_eventotiemporeal para que
Postgres los transmita por WebSocket a clientes autenticados sin exponer datos sensibles.
"""

import logging
from typing import Optional

from django.conf import settings

from contactos.models import EventoTiempoReal

logger = logging.getLogger(__name__)


def emitir_evento_tiempo_real(
    tipo_evento: str,
    etiqueta: str,
    actor: str = "sistema",
    entidad_id: Optional[int] = None,
    categoria: str = "Sistema",
) -> Optional[EventoTiempoReal]:
    """
    Guarda un evento sanitizado (sin correos, telefonos ni direcciones) en EventoTiempoReal.
    Captura excepciones para evitar que un fallo secundario interrumpa el flujo CRUD principal.
    """
    try:
        canal = getattr(settings, "REALTIME_CHANNEL", "world-machine-agenda")
        evento = EventoTiempoReal.objects.create(
            canal=canal[:64],
            tipo_evento=str(tipo_evento)[:40],
            entidad_id=entidad_id,
            actor=str(actor or "sistema")[:64],
            etiqueta=str(etiqueta)[:180],
            categoria=str(categoria or "Sistema")[:40],
        )
        return evento
    except Exception as exc:
        logger.warning("No se pudo registrar EventoTiempoReal (%s): %s", tipo_evento, exc)
        return None
