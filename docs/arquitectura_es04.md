# Arquitectura Técnica — Evaluación Sumativa 4 (TI3041)

**Proyecto:** Agenda de Contactos *The World Machine (OneShot Edition)*  
**Estudiante:** Christopher Toloza (`ItsChrisPJ`)  
**Stack:** Django 6 + DRF + SimpleJWT + GroqCloud (`openai/gpt-oss-120b`) + Supabase (PostgreSQL + RLS + Realtime + Presence) + Three.js + Chart.js + Vercel.

---

## 1. Diagrama de Arquitectura End-to-End y Límites de Seguridad

```mermaid
flowchart LR
    subgraph Browser["Cliente Web SPA (Vercel: ti3041-es03-cliente.vercel.app)"]
        UI["HTML5 + Bootstrap 5<br/>OneShot UI"]
        APIJS["api.js<br/>JWT Bearer + Auto-Refresh"]
        THREE["three-scene.js<br/>Constelación 3D + Raycasting"]
        CHARTS["charts.js<br/>Chart.js 4.4.7 Dinámico"]
        RTJS["realtime.js<br/>Supabase Realtime + Presence"]
    end

    subgraph SecurityBoundary["Límite de Seguridad 1: CORS + SimpleJWT + ScopedRateThrottle (20/min IA)"]
        DJ["Backend Django REST Framework<br/>(Vercel: ti3041-es03-agenda.vercel.app)"]
        GROQSVC["groq_service.py<br/>Validación JSON + Fallback + Timeout"]
        RTSVC["realtime_service.py<br/>Emisor de Eventos No-PII"]
    end

    subgraph ExternalAI["Límite de Seguridad 2: API Key Exclusiva en Backend (.env / Vercel Secret)"]
        GROQ["GroqCloud API<br/>openai/gpt-oss-120b<br/>(Fallback: llama-3.3-70b-versatile)"]
    end

    subgraph SupabaseBoundary["Límite de Seguridad 3: PostgreSQL RLS + Grants Mínimos"]
        DB_PII[("contactos_contacto<br/>contactos_analisisia<br/>RLS: DENY anon/auth")]
        DB_RT[("contactos_eventotiemporeal<br/>RLS: SELECT canal activo 24h<br/>Publicación supabase_realtime")]
        RTWS["Supabase Realtime<br/>WebSocket + Presence"]
    end

    UI --> APIJS
    UI --> THREE
    UI --> CHARTS
    UI --> RTJS

    APIJS -- "HTTPS + Authorization: Bearer JWT" --> DJ
    DJ -- "CRUD / Stats / Auth" --> DB_PII
    DJ --> GROQSVC
    GROQSVC -- "HTTPS + GROQ_API_KEY (Backend only)" --> GROQ
    GROQSVC -- "Persiste resultado validado" --> DB_PII
    DJ --> RTSVC
    RTSVC -- "INSERT sanitizado (sin PII)" --> DB_RT
    DB_RT -- "Logical Replication (postgres_changes)" --> RTWS
    RTWS -- "WSS (solo anon key + canal RLS)" --> RTJS
    RTJS -- "Actualiza feed, pulso 3D y gráficos sin recargar" --> UI
```

---

## 2. Matriz de Responsabilidades y Controles de Seguridad

| Componente | Responsabilidad Principal | Controles de Seguridad Aplicados |
|---|---|---|
| **Cliente SPA (`ti3041-es03-cliente`)** | Interfaz responsive, autenticación JWT, Constelación 3D, Chart.js, consola IA y feed Realtime. | Cero secretos en frontend (`GROQ_API_KEY` jamás llega al browser). Suscripción Realtime solo tras validar JWT (`/api/realtime/config/`). Escape XSS (`escapeHtml`). |
| **Backend Django (`ti3041-es03-agenda`)** | Autenticación SimpleJWT, validación de negocio (`ContactoSerializer`), orquestación IA y registro de eventos. | `IsAuthenticated` por defecto en API, `ScopedRateThrottle` (`20/min` en IA), `CORS_ALLOWED_ORIGINS` + regex Vercel, manejo explícito de errores `400/401/429/502/503/504`. |
| **GroqCloud (`groq_service.py`)** | Clasificación de contactos, consulta semántica con *grounding* de BD real y extracción desde texto libre. | Clave protegida en `.env` (ignorado en Git) y variable `sensitive` en Vercel. Validación estricta de esquema JSON, *whitelist* de categorías/prioridades e IDs existentes en BD. |
| **Supabase PostgreSQL + Realtime** | Persistencia relacional de contactos y auditoría IA; bus de eventos en vivo y presencia. | RLS activado en todas las tablas. `REVOKE ALL` para `anon`/`authenticated` en `contactos_contacto` y `contactos_analisisia` (cero PII expuesta vía PostgREST). `contactos_eventotiemporeal` solo expone eventos sanitizados (`GRANT SELECT`) acotados por política RLS a 24h y canal activo. |
