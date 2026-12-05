# Evidencias Verificables de Producción — ES04 (TI3041)

**Fecha de verificación:** 2026-12-05  
**API Pública (Vercel):** `https://ti3041-es03-agenda.vercel.app`  
**Cliente Web SPA (Vercel):** `https://ti3041-es03-cliente.vercel.app`  
**Base de datos + Realtime (Supabase):** `https://jzhstyxgearyywpcrghp.supabase.co`

---

## 1. Suite de Pruebas Unitarias e Integración Django (`manage.py test`)

```text
Found 36 test(s).
...
Ran 36 tests in 34.627s

OK
System check identified no issues (0 silenced).
```

---

## 2. Script Automatizado End-to-End en Producción (`scripts/test_es04_api.ps1`)

```text
=== ES04 API & Security Verification against https://ti3041-es03-agenda.vercel.app ===
[OK] /api/status/ -> version=2.0.0 (ES04), groq=True, realtime=True
[OK-ERR] /api/realtime/config/ sin token -> HTTP 401
[OK] /api/token/ -> JWT obtenido para niko
[OK] /api/contactos/ -> 11 contactos | /stats/ -> total=11
[OK] /api/contactos/2/analizar-ia/ -> cat=Profesional, prio=media, lat=574ms
[OK] /api/ia/consultar/ -> 4 recomendados (614ms)
[OK-ERR] /api/ia/consultar/ pregunta invalida -> HTTP 400
[OK] /api/ia/extraer-contacto/ -> nombre=Elena Rojas, listo=True
[OK] /api/realtime/config/ enabled=True, eventos=3
[OK-ERR] Supabase RLS contactos_contacto anon bloqueado -> HTTP 401
=== Verificacion ES04 completada exitosamente ===
```

---

## 3. Respuestas HTTP/JSON Verificadas en Producción (Sanitizadas)

### 3.1 `GET /api/status/` (HTTP 200)
```json
{
  "status": "operational",
  "api_name": "Agenda de Contactos REST API",
  "theme": "OneShot (The World Machine Edition)",
  "version": "2.0.0 (ES04)",
  "auth_required": true,
  "features": {
    "groq_ai_configured": true,
    "groq_model": "openai/gpt-oss-120b",
    "supabase_realtime_configured": true,
    "realtime_channel": "world-machine-agenda",
    "visualizacion_3d_y_graficos": true
  }
}
```

### 3.2 `POST /api/contactos/11/analizar-ia/` (HTTP 200 — GroqCloud Real + Persistencia)
```json
{
  "status": "success",
  "contacto": {
    "id": 11,
    "nombre": "Dra. Kip Silverpoint",
    "correo": "kip.research@inacap.cl",
    "categoria_ia": "Academico",
    "prioridad_ia": "media",
    "etiquetas_ia": ["investigacion", "robotica", "colaboracion"]
  },
  "analisis": {
    "id": 4,
    "tipo": "clasificacion",
    "modelo": "openai/gpt-oss-120b",
    "latencia_ms": 448,
    "exito": true
  }
}
```

### 3.3 `POST /api/ia/consultar/` (HTTP 200 — Grounding en Contactos Reales)
Consulta: `"Quienes pertenecen a INACAP?"`
```json
{
  "status": "success",
  "respuesta": "Los contactos que pertenecen a INACAP son: Cedric el Piloto, Dra. Kip Silverpoint, Gonzalo Valenzuela y Sebastián Soto.",
  "insights": [
    "Todos usan el dominio @inacap.cl en su correo.",
    "Los cuatro tienen prioridad media o alta, indicando relevancia.",
    "Dos están clasificados como Profesional/Académico, los otros como Sin Clasificar."
  ],
  "modelo": "openai/gpt-oss-120b",
  "latencia_ms": 809,
  "analisis_id": 5
}
```

### 3.4 `POST /api/ia/extraer-contacto/` (HTTP 200)
```json
{
  "status": "success",
  "borrador": {
    "nombre": "Elena Rojas",
    "correo": "elena.rojas@inacap.cl",
    "telefono": "+56 9 7788 6655",
    "direccion": "INACAP Santiago"
  },
  "confianza": 0.99,
  "listo_para_guardar": true,
  "modelo": "openai/gpt-oss-120b",
  "latencia_ms": 391,
  "analisis_id": 6
}
```

### 3.5 `GET /api/realtime/eventos/` (HTTP 200 — Sin PII)
```json
[
  {
    "id": 6,
    "canal": "world-machine-agenda",
    "tipo_evento": "EXTRACCION_IA_EJECUTADA",
    "actor": "niko",
    "etiqueta": "Extraccion inteligente de contacto lista para revision",
    "categoria": "IA"
  },
  {
    "id": 4,
    "canal": "world-machine-agenda",
    "tipo_evento": "ANALISIS_IA_COMPLETADO",
    "entidad_id": 11,
    "actor": "niko",
    "etiqueta": "IA clasifico a Dra. Kip Silverpoint como Academico (media)",
    "categoria": "Academico"
  }
]
```

### 3.6 Verificación Directa de Seguridad RLS en Supabase
- `GET https://jzhstyxgearyywpcrghp.supabase.co/rest/v1/contactos_contacto?select=*` (con `anon` key): **HTTP 401 Unauthorized** (PII protegida).
- `POST https://jzhstyxgearyywpcrghp.supabase.co/rest/v1/contactos_eventotiemporeal` (con `anon` key): **HTTP 401 Unauthorized** (escritura bloqueada).
- `GET https://jzhstyxgearyywpcrghp.supabase.co/rest/v1/contactos_eventotiemporeal?select=*` (con `anon` key): **HTTP 200 OK** (solo lectura de eventos sanitizados del canal activo).
