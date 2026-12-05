"""
Servicio de Inteligencia Artificial con GroqCloud (ES04).
Protege GROQ_API_KEY en el backend, ejecuta inferencia JSON estructurada,
valida salidas contra el dominio de Agenda de Contactos y maneja errores,
timeouts, limites de uso (429) y fallback entre modelos.
"""

import json
import logging
import re
import time
import unicodedata
from typing import Any, Dict, Iterable, Tuple

from django.conf import settings
from groq import APIConnectionError, APIError, APITimeoutError, Groq, RateLimitError

logger = logging.getLogger(__name__)


class GroqServiceError(Exception):
    """Error base del servicio GroqCloud."""

    status_code = 502
    code = "groq_service_error"


class GroqConfigError(GroqServiceError):
    """La variable GROQ_API_KEY no esta configurada en el servidor."""

    status_code = 503
    code = "groq_not_configured"


class GroqRateLimitError(GroqServiceError):
    """Se alcanzo el limite de peticiones o tokens en GroqCloud."""

    status_code = 429
    code = "groq_rate_limit"


class GroqTimeoutError(GroqServiceError):
    """La solicitud hacia GroqCloud excedio el tiempo limite."""

    status_code = 504
    code = "groq_timeout"


class GroqInvalidResponseError(GroqServiceError):
    """El modelo devolvio una respuesta vacia o con formato JSON invalido."""

    status_code = 502
    code = "groq_invalid_response"


ALLOWED_CATEGORIES = {
    "academico": "Academico",
    "profesional": "Profesional",
    "personal": "Personal",
    "soporte": "Soporte",
}

ALLOWED_PRIORITIES = {"alta", "media", "baja"}


def _strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _normalize_category(raw_category: Any) -> str:
    cleaned = _strip_accents(str(raw_category or "")).strip().lower()
    return ALLOWED_CATEGORIES.get(cleaned, "Profesional")


def _normalize_priority(raw_priority: Any) -> str:
    cleaned = _strip_accents(str(raw_priority or "")).strip().lower()
    if cleaned in ALLOWED_PRIORITIES:
        return cleaned
    return "media"


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Extrae y valida un objeto JSON desde la respuesta textual del LLM."""
    if not raw_text or not isinstance(raw_text, str):
        raise GroqInvalidResponseError("El modelo de IA devolvio una respuesta vacia.")

    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            cleaned = cleaned[start : end + 1]

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise GroqInvalidResponseError(
            f"La respuesta de GroqCloud no es un JSON valido: {exc.msg}"
        ) from exc

    if not isinstance(parsed, dict):
        raise GroqInvalidResponseError("La respuesta de GroqCloud debe ser un objeto JSON.")

    return parsed


def _get_groq_client() -> Groq:
    api_key = getattr(settings, "GROQ_API_KEY", "") or ""
    if not api_key:
        raise GroqConfigError(
            "GROQ_API_KEY no esta configurada en las variables de entorno del servidor."
        )
    timeout = getattr(settings, "GROQ_TIMEOUT_SECONDS", 25)
    return Groq(api_key=api_key, timeout=timeout, max_retries=1)


def _call_groq_json(system_prompt: str, user_prompt: str) -> Tuple[Dict[str, Any], str, int]:
    """Ejecuta inferencia en GroqCloud con modelo principal y fallback automatico."""
    client = _get_groq_client()
    primary_model = getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b")
    fallback_model = getattr(settings, "GROQ_FALLBACK_MODEL", "llama-3.3-70b-versatile")

    models_to_try = [primary_model]
    if fallback_model and fallback_model != primary_model:
        models_to_try.append(fallback_model)

    last_error: Exception | None = None
    for idx, model_name in enumerate(models_to_try):
        started = time.perf_counter()
        try:
            kwargs: Dict[str, Any] = {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
                "max_completion_tokens": 1200,
                "top_p": 0.95,
                "stream": False,
            }
            if "gpt-oss" in model_name:
                kwargs["reasoning_effort"] = "low"

            completion = client.chat.completions.create(**kwargs)
            latency_ms = max(1, int((time.perf_counter() - started) * 1000))

            choices = getattr(completion, "choices", None) or []
            if not choices or not getattr(choices[0].message, "content", None):
                raise GroqInvalidResponseError("GroqCloud no retorno contenido en choices[0].")

            parsed = _extract_json_object(choices[0].message.content)
            return parsed, model_name, latency_ms

        except RateLimitError as exc:
            last_error = GroqRateLimitError(
                "Limite de tasa de GroqCloud alcanzado. Intenta nuevamente en unos segundos."
            )
            logger.warning("Groq rate limit con %s: %s", model_name, exc)
            if idx + 1 < len(models_to_try):
                continue
            raise last_error from exc
        except APITimeoutError as exc:
            last_error = GroqTimeoutError(
                "Tiempo de espera agotado al consultar el motor de IA en GroqCloud."
            )
            logger.warning("Groq timeout con %s: %s", model_name, exc)
            raise last_error from exc
        except APIConnectionError as exc:
            last_error = GroqServiceError(
                "No fue posible establecer conexion con GroqCloud."
            )
            logger.warning("Groq connection error con %s: %s", model_name, exc)
            raise last_error from exc
        except APIError as exc:
            logger.warning("Groq APIError con %s: %s", model_name, exc)
            last_error = GroqServiceError(f"Error del proveedor GroqCloud: {exc}")
            if idx + 1 < len(models_to_try):
                continue
            raise last_error from exc
        except GroqInvalidResponseError as exc:
            last_error = exc
            if idx + 1 < len(models_to_try):
                continue
            raise

    if last_error:
        raise last_error
    raise GroqServiceError("No fue posible completar la inferencia con GroqCloud.")


def analizar_contacto(contacto) -> Dict[str, Any]:
    """
    Clasifica un contacto real del dominio y genera prioridad, etiquetas y accion sugerida.
    """
    system_prompt = (
        "Eres el modulo analitico de The World Machine, asistente de una agenda de contactos "
        "academica y profesional en Chile (INACAP). Responde SIEMPRE exclusivamente con un objeto JSON valido "
        "sin texto adicional ni markdown. Las claves obligatorias son:\n"
        '- "categoria": una sola de ["Academico", "Profesional", "Personal", "Soporte"]\n'
        '- "prioridad": una sola de ["alta", "media", "baja"]\n'
        '- "etiquetas": arreglo JSON de 2 a 4 etiquetas cortas en espanol (strings)\n'
        '- "resumen_perfil": string breve (maximo 220 caracteres) describiendo el rol del contacto\n'
        '- "sugerencia_accion": string concreto (maximo 180 caracteres) de siguiente paso util\n'
    )
    user_prompt = (
        f"Analiza este contacto real:\n"
        f"- ID: {contacto.id}\n"
        f"- Nombre: {contacto.nombre}\n"
        f"- Correo: {contacto.correo}\n"
        f"- Telefono: {contacto.telefono}\n"
        f"- Direccion/Ubicacion: {contacto.direccion}\n"
    )

    parsed, model_name, latency_ms = _call_groq_json(system_prompt, user_prompt)

    categoria = _normalize_category(parsed.get("categoria"))
    prioridad = _normalize_priority(parsed.get("prioridad"))

    raw_tags = parsed.get("etiquetas", [])
    if not isinstance(raw_tags, list):
        raise GroqInvalidResponseError("El campo 'etiquetas' debe ser una lista.")
    etiquetas = [str(tag).strip()[:32] for tag in raw_tags if str(tag).strip()][:5]
    if not etiquetas:
        etiquetas = [categoria.lower(), "agenda"]

    resumen_perfil = str(parsed.get("resumen_perfil") or "").strip()[:300]
    sugerencia_accion = str(parsed.get("sugerencia_accion") or "").strip()[:240]
    if not resumen_perfil or not sugerencia_accion:
        raise GroqInvalidResponseError(
            "La respuesta de clasificacion IA omitio 'resumen_perfil' o 'sugerencia_accion'."
        )

    return {
        "categoria": categoria,
        "prioridad": prioridad,
        "etiquetas": etiquetas,
        "resumen_perfil": resumen_perfil,
        "sugerencia_accion": sugerencia_accion,
        "modelo": model_name,
        "latencia_ms": latency_ms,
    }


def consultar_agenda_semantica(pregunta: str, contactos: Iterable[Any]) -> Dict[str, Any]:
    """
    Responde preguntas contextuales usando exclusivamente los contactos reales de la BD.
    """
    contact_list = list(contactos)
    valid_ids = {c.id for c in contact_list}
    context_payload = [
        {
            "id": c.id,
            "nombre": c.nombre,
            "correo": c.correo,
            "telefono": c.telefono,
            "direccion": c.direccion,
            "categoria_ia": c.categoria_ia,
            "prioridad_ia": c.prioridad_ia,
            "etiquetas_ia": c.etiquetas_ia or [],
        }
        for c in contact_list
    ]

    system_prompt = (
        "Eres The World Machine Oracle, analista de una agenda de contactos real. "
        "Responde UNICAMENTE basandote en la lista JSON de contactos reales entregada. "
        "No inventes personas, correos ni IDs que no existan en la lista. "
        "Devuelve SIEMPRE exclusivamente un objeto JSON valido con estas claves:\n"
        '- "respuesta": respuesta clara y concisa en espanol (maximo 500 caracteres)\n'
        '- "contactos_recomendados": lista de enteros con los IDs reales relevantes (maximo 6)\n'
        '- "insights": lista de 2 a 4 hallazgos breves sobre los datos analizados\n'
        '- "accion_sugerida": recomendacion practica para el usuario (maximo 180 caracteres)\n'
    )
    user_prompt = (
        f"Pregunta del usuario: {pregunta}\n\n"
        f"Contactos reales en base de datos ({len(context_payload)} registros):\n"
        f"{json.dumps(context_payload, ensure_ascii=False)}"
    )

    parsed, model_name, latency_ms = _call_groq_json(system_prompt, user_prompt)

    respuesta = str(parsed.get("respuesta") or "").strip()
    if not respuesta:
        raise GroqInvalidResponseError("El motor de IA devolvio una respuesta semantica vacia.")

    raw_ids = parsed.get("contactos_recomendados", [])
    if not isinstance(raw_ids, list):
        raw_ids = []
    recomendados_ids = []
    for item in raw_ids:
        try:
            cid = int(item)
        except (TypeError, ValueError):
            continue
        if cid in valid_ids and cid not in recomendados_ids:
            recomendados_ids.append(cid)

    raw_insights = parsed.get("insights", [])
    if not isinstance(raw_insights, list):
        raw_insights = []
    insights = [str(ins).strip()[:200] for ins in raw_insights if str(ins).strip()][:4]

    accion_sugerida = str(parsed.get("accion_sugerida") or "Revisar contactos destacados.").strip()[:200]

    return {
        "respuesta": respuesta[:800],
        "contactos_recomendados": recomendados_ids,
        "insights": insights,
        "accion_sugerida": accion_sugerida,
        "modelo": model_name,
        "latencia_ms": latency_ms,
    }


def extraer_contacto_desde_texto(texto: str) -> Dict[str, Any]:
    """
    Extrae datos estructurados de contacto desde firma de correo, mensaje o tarjeta de texto.
    """
    system_prompt = (
        "Eres un extractor estructurado de datos de contacto. Analiza el texto entregado "
        "y extrae unicamente informacion presente en el texto (no inventes datos). "
        "Responde SIEMPRE exclusivamente con un objeto JSON valido:\n"
        '- "nombre": string (minimo 3 caracteres si se detecta, sino "")\n'
        '- "correo": string con el email encontrado o ""\n'
        '- "telefono": string con el telefono encontrado o ""\n'
        '- "direccion": string con cargo/organizacion/ubicacion encontrada o ""\n'
        '- "confianza": numero entre 0 y 1\n'
        '- "notas": breve explicacion de que campos faltaron o se inferieron (maximo 180 chars)\n'
    )
    user_prompt = f"Texto a estructurar como contacto:\n{texto}"

    parsed, model_name, latency_ms = _call_groq_json(system_prompt, user_prompt)

    nombre = str(parsed.get("nombre") or "").strip()[:100]
    correo = str(parsed.get("correo") or "").strip()[:254]
    telefono = str(parsed.get("telefono") or "").strip()[:20]
    direccion = str(parsed.get("direccion") or "").strip()[:250]
    notas = str(parsed.get("notas") or "").strip()[:200]

    try:
        confianza = float(parsed.get("confianza", 0.0))
        confianza = max(0.0, min(1.0, round(confianza, 2)))
    except (TypeError, ValueError):
        confianza = 0.0

    if not any([nombre, correo, telefono, direccion]):
        raise GroqInvalidResponseError(
            "No fue posible extraer ningun campo util del texto ingresado."
        )

    return {
        "nombre": nombre,
        "correo": correo,
        "telefono": telefono,
        "direccion": direccion,
        "confianza": confianza,
        "notas": notas,
        "modelo": model_name,
        "latencia_ms": latency_ms,
    }
