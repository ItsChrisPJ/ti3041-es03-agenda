# Agenda de Contactos Inteligente — REST API (ES04: OneShot - The World Machine Edition)

[![Django](https://img.shields.io/badge/Django-6.1-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.18-red?style=for-the-badge&logo=django)](https://www.django-rest-framework.org/)
[![GroqCloud](https://img.shields.io/badge/AI-GroqCloud-F55036?style=for-the-badge)](https://console.groq.com/)
[![Supabase](https://img.shields.io/badge/Supabase-Postgres%20%2B%20RLS%20%2B%20Realtime-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://vercel.com/)

Evolución oficial de la **Evaluación Sumativa 3 (ES03)** hacia la **Evaluación Sumativa 4 (ES04)** de **Programación Backend (TI3041 - INACAP)**. Mantiene operativo todo el CRUD, autenticación **SimpleJWT**, validaciones, **CORS** y despliegue público en Vercel + Supabase PostgreSQL, e integra **tres características avanzadas conectadas al dominio**:

1. **Procesamiento con Inteligencia Artificial (GroqCloud)**: Clasificación automática de contactos (`categoria_ia`, `prioridad_ia`, `etiquetas_ia`, `resumen_ia`, `sugerencia_ia`), consulta semántica con *grounding* exclusivo sobre contactos reales de la BD (`/api/ia/consultar/`) y extracción estructurada desde texto libre (`/api/ia/extraer-contacto/`).
2. **Datos en Tiempo Real + Seguridad RLS (Supabase Realtime & Presence)**: Bus de eventos sanitizados sin PII (`contactos_eventotiemporeal`) publicado en `supabase_realtime`, con sincronización instantánea entre sesiones sin recargar la página, presencia de operadores online y reconexión automática.
3. **Visualización 3D y Gráficos Dinámicos**: Soporte de datos y métricas ampliadas (`/api/contactos/stats/` y filtros por categoría/prioridad) que alimentan la Constelación 3D en Three.js y los gráficos interactivos en Chart.js 4.4.7 del cliente SPA.

---

## 🌐 Enlaces Públicos y Credenciales de Prueba

- **API REST en Producción (Vercel):** `https://ti3041-es03-agenda.vercel.app/api/`
- **Estado y Metadatos Públicos:** `https://ti3041-es03-agenda.vercel.app/api/status/`
- **Cliente Web SPA en Producción (Vercel):** `https://ti3041-es03-cliente.vercel.app/`
- **Repositorio Cliente Web:** `https://github.com/ItsChrisPJ/ti3041-es03-cliente`
- **Video Explicativo (Google Drive, 6m 23s):** https://drive.google.com/file/d/1iSPbQsIw39-MYl3cPJpcmsUkjrCQ94da/view?usp=sharing
- **Credenciales de Evaluación (no sensibles / sandbox académico):**
  - Usuario API: `niko` | Contraseña: `TheWorldMachine123!`

---

## 🎯 Problema Resuelto y Valor Agregado

| Característica | Problema que resuelve | Usuario beneficiado | Evidencia verificable |
|---|---|---|---|
| **GroqCloud IA** | Clasificación manual lenta, búsqueda rígida por subcadena y digitación propensa a errores al registrar firmas/mensajes. | Coordinadores académicos, soporte y operadores de agenda. | Endpoints `/analizar-ia/`, `/ia/consultar/`, `/ia/extraer-contacto/` con persistencia en `AnalisisIA` y `Contacto`. |
| **Supabase Realtime + RLS** | Desincronización entre múltiples pestañas u operadores y necesidad de recargar el navegador para ver cambios recientes. | Equipos colaborativos monitoreando la agenda en vivo. | Tabla `contactos_eventotiemporeal` en publicación `supabase_realtime`, RLS verificada (HTTP 401 para `anon` en PII). |
| **Three.js 3D + Chart.js** | Tablas planas que dificultan priorizar contactos críticos o entender la composición por área/dominio. | Gestores que requieren visión ejecutiva inmediata. | `/api/contactos/stats/` consumido por gráficos interactivos y nodos orbitales 3D por categoría y prioridad. |

---

## 🏛️ Arquitectura y Límites de Seguridad

Consulta el documento detallado y diagrama en [`docs/arquitectura_es04.md`](docs/arquitectura_es04.md) y [`docs/arquitectura_es04.svg`](docs/arquitectura_es04.svg).

- **Límite 1 (Cliente -> Backend):** Autenticación `SimpleJWT` (`Bearer <access>`), `CORS_ALLOWED_ORIGINS` + regex Vercel, `ScopedRateThrottle` (`20/min` en inferencia IA).
- **Límite 2 (Backend -> GroqCloud):** `GROQ_API_KEY` reside únicamente en `.env` (ignorado en Git) y como variable `sensitive` en Vercel. Nunca se expone al navegador. Validación estricta de esquema JSON, categorías permitidas e IDs reales en BD, más manejo explícito de errores `400`, `429`, `502`, `503` y `504`.
- **Límite 3 (Supabase PostgreSQL + RLS):**
  - `public.contactos_contacto` y `public.contactos_analisisia`: RLS habilitado y `REVOKE ALL` para `anon` y `authenticated` (bloqueo HTTP 401 vía PostgREST para proteger PII).
  - `public.contactos_eventotiemporeal`: tabla dedicada sin correos, teléfonos ni direcciones; `GRANT SELECT` limitado por política RLS `realtime_events_read_active_channel` (`canal = 'world-machine-agenda'` y últimas 24h). Script completo en [`supabase/rls_realtime.sql`](supabase/rls_realtime.sql).

---

## 🧭 Especificación de Endpoints REST y Eventos Realtime

| Método | Endpoint | Auth / Throttle | Descripción |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/status/` | Pública | Estado operacional, versión `2.0.0 (ES04)` y flags de Groq/Realtime |
| `POST` | `/api/token/` | Pública | Emite tokens JWT (`access` + `refresh`) |
| `POST` | `/api/token/refresh/` | Pública | Renueva `access` token |
| `GET/POST` | `/api/contactos/` | JWT Bearer | Lista paginada (`?search=`, `?categoria_ia=`, `?prioridad_ia=`) y creación (emite `CONTACTO_CREADO`) |
| `GET/PUT/PATCH/DELETE` | `/api/contactos/{id}/` | JWT Bearer | Detalle, edición y borrado (emiten eventos `CONTACTO_ACTUALIZADO` / `CONTACTO_ELIMINADO`) |
| `GET` | `/api/contactos/stats/` | JWT Bearer | Proveedores, categorías IA, prioridades IA, latencia promedio y conteo Realtime |
| `POST` | `/api/contactos/{id}/analizar-ia/` | JWT + `20/min` | Clasifica contacto con GroqCloud (`openai/gpt-oss-120b`), persiste en `Contacto` y `AnalisisIA` |
| `POST` | `/api/ia/consultar/` | JWT + `20/min` | Consulta semántica con *grounding* sobre contactos reales |
| `POST` | `/api/ia/extraer-contacto/` | JWT + `20/min` | Extrae borrador validado de contacto desde texto libre |
| `GET` | `/api/ia/historial/` | JWT Bearer | Últimos 20 registros de auditoría en `AnalisisIA` |
| `GET` | `/api/realtime/config/` | JWT Bearer | Parámetros públicos de suscripción Supabase Realtime (`canal`, `tabla`, `url`, `anon_key`) |
| `GET` | `/api/realtime/eventos/` | JWT Bearer | Últimos 25 eventos no-PII emitidos |

**Eventos emitidos en `contactos_eventotiemporeal`:** `CONTACTO_CREADO`, `CONTACTO_ACTUALIZADO`, `CONTACTO_ELIMINADO`, `ANALISIS_IA_COMPLETADO`, `CONSULTA_IA_EJECUTADA`, `EXTRACCION_IA_EJECUTADA`.

---

## 🛠️ Instalación y Ejecución Local Reproducible

```bash
git clone https://github.com/ItsChrisPJ/ti3041-es03-agenda.git
cd ti3041-es03-agenda

# Crear entorno virtual (Python 3.12+)
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# Configurar variables de entorno sin exponer secretos en Git
cp .env.example .env
# Editar .env: USE_SQLITE=True para modo local rápido y colocar tu GROQ_API_KEY

python manage.py migrate
python manage.py seed_oneshot
python manage.py runserver 127.0.0.1:8000
```

Consulta `.env.example` para ver todas las variables (`USE_SQLITE`, `SECRET_KEY`, `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `REALTIME_CHANNEL`, `CORS_ALLOWED_ORIGINS`).

---

## 🧪 Pruebas Automatizadas, Colección y Evidencias

- **Suite Django (`manage.py test`)**: **36 pruebas** (24 de ES03 + 12 de ES04 para IA, validaciones 400, errores 429/502/503/504, Realtime y ausencia de PII) — **36/36 aprobadas**.
- **Colección Postman**: [`docs/postman_collection_es04.json`](docs/postman_collection_es04.json) (casos exitosos y de error por cada integración).
- **Scripts de verificación en vivo**: [`scripts/test_es04_api.ps1`](scripts/test_es04_api.ps1) (PowerShell) y [`scripts/test_es04_api.sh`](scripts/test_es04_api.sh) (cURL).
- **Evidencias reales de producción**: [`docs/evidencias/resultados_produccion_es04.md`](docs/evidencias/resultados_produccion_es04.md).

---

## 🤖 Declaración de Uso de IA Generativa

En cumplimiento con las condiciones de evaluación de la asignatura TI3041, se declara que se utilizó asistencia de IA generativa (Antigravity / modelos Gemini y asistencia de código) para acelerar la redacción de *boilerplate*, diseño de casos de prueba unitarios, refinamiento de reglas SQL RLS y documentación técnica. Toda la arquitectura, credenciales, migraciones, lógica de integración con GroqCloud/Supabase y validaciones en producción fueron revisadas, ajustadas, ejecutadas y verificadas directamente por el estudiante Christopher Toloza (`ItsChrisPJ`).
