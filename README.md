# Agenda de Contactos - REST API (ES03: OneShot - The World Machine Edition)

[![Django](https://img.shields.io/badge/Django-6.1-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Django REST Framework](https://img.shields.io/badge/DRF-3.18-red?style=for-the-badge&logo=django)](https://www.django-rest-framework.org/)
[![JWT](https://img.shields.io/badge/Auth-SimpleJWT-black?style=for-the-badge&logo=jsonwebtokens)](https://django-rest-framework-simplejwt.readthedocs.io/)
[![PostgreSQL](https://img.shields.io/badge/Supabase-PostgreSQL-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://vercel.com/)

API RESTful desarrollada con **Django REST Framework (DRF)** y autenticación mediante **JSON Web Tokens (SimpleJWT)** para la gestión integral de una agenda de contactos, ambientada en el universo del aclamado juego indie **OneShot** (*The World Machine*).

Corresponde a la **Evaluación Sumativa 3 (ES03)** de la asignatura *Programación Backend*, evolucionando la solución previa (ES01 y ES02) hacia una arquitectura desacoplada y orientada a servicios.

---

## 🌟 Características y Requerimientos Cumplidos

### 1. Django REST Framework (DRF)
- Configuración global centralizada en `settings.py` (`REST_FRAMEWORK`).
- `ContactoSerializer` con validaciones de negocio estrictas (longitud mínima de nombre, formato regex y longitud de teléfono, formato y unicidad de correo electrónico).
- `ContactoViewSet` basado en `ModelViewSet` con operaciones CRUD completas (`list`, `create`, `retrieve`, `update`, `partial_update`, `destroy`).
- Búsqueda en texto completo (`SearchFilter`) sobre campos `nombre`, `correo`, `telefono` y `direccion`.
- Paginación estandarizada (`PageNumberPagination`) con tamaño de página configurable.
- Endpoint de agregación y analítica: `GET /api/contactos/stats/` para segmentación por proveedor de correo (Gmail, Outlook, Inacap, Otros).

### 2. Autenticación Robusta con SimpleJWT
- Clases de autenticación configuradas: `JWTAuthentication` como método principal seguro para clientes API, con soporte complementario de `SessionAuthentication` para la API Navegable de DRF.
- Generación de pares de tokens en `/api/token/` (`TokenObtainPairView`).
- Renovación transparente de sesión en `/api/token/refresh/` (`TokenRefreshView`).
- Tokens con encabezado estándar `Authorization: Bearer <access_token>`.
- Control de acceso por defecto con `permissions.IsAuthenticated`, protegiendo todos los endpoints de datos contra accesos no autorizados (HTTP 401).

### 3. Configuración Segura de CORS
- Integración de `django-cors-headers` con middleware `CorsMiddleware` posicionado estratégicamente antes de `CommonMiddleware`.
- Lista explícita de orígenes permitidos (`CORS_ALLOWED_ORIGINS`) para desarrollo (`localhost:3000`, `localhost:5173`, `localhost:5500`, `localhost:8080`) y producción mediante variable de entorno.
- Soporte para credenciales seguras (`CORS_ALLOW_CREDENTIALS = True`).

### 4. Soporte Dual de Base de Datos y Preparación para Vercel
- **Producción (Cloud)**: Supabase PostgreSQL mediante `psycopg2-binary`.
- **Desarrollo / Offline**: Fallback automático a SQLite local activable con `USE_SQLITE=True` en `.env` para garantizar ejecución inmediata sin depender de la conectividad de la base de datos remota.
- Despliegue en Vercel Serverless mediante `vercel.json` y `agenda/wsgi.py`.

### 5. Suite de Pruebas Automatizadas
- **24 Pruebas Unitarias** (100% pasando):
  - 7 pruebas para modelos, formularios y vistas tradicionales.
  - 17 pruebas con `APITestCase` para la API REST (autenticación válida/inválida, renovación, permisos 401, CRUD completo, validaciones 400 y filtros).
- **Script cURL ejecutable** (`scripts/test_api.sh`): Ejecuta el flujo end-to-end con salida coloreada y códigos de estado HTTP explicados.

---

## 🧭 Especificación de Endpoints REST

| Método | Endpoint | Autenticación | Descripción |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/status/` | Pública (AllowAny) | Estado de salud, versión y metadatos de la API |
| `POST` | `/api/token/` | Pública (AllowAny) | Obtiene par de tokens JWT (`access` y `refresh`) |
| `POST` | `/api/token/refresh/` | Pública (AllowAny) | Renueva un token de acceso usando el refresh token |
| `GET` | `/api/contactos/` | Bearer Token | Lista paginada de contactos (soporta `?search=` y `?ordering=`) |
| `POST` | `/api/contactos/` | Bearer Token | Crea un nuevo contacto |
| `GET` | `/api/contactos/{id}/` | Bearer Token | Detalle de un contacto específico |
| `PUT` | `/api/contactos/{id}/` | Bearer Token | Actualización completa de un contacto |
| `PATCH` | `/api/contactos/{id}/` | Bearer Token | Actualización parcial de campos |
| `DELETE`| `/api/contactos/{id}/` | Bearer Token | Eliminación física del contacto |
| `GET` | `/api/contactos/stats/`| Bearer Token | Métricas y desglose por dominio de correo |

---

## 🛠️ Instalación y Puesta en Marcha Local

### 1. Clonar el repositorio y acceder
```bash
git clone <URL_DEL_REPOSITORIO_BACKEND>
cd ES03_Agenda
```

### 2. Crear y activar el entorno virtual
```bash
python3 -m venv venv
source venv/bin/activate  # En Linux/macOS
# venv\Scripts\activate   # En Windows
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno (`.env`)
Crea tu archivo `.env` basado en `.env.example`:
```env
# Para desarrollo local rápido con SQLite:
USE_SQLITE=True
DEBUG=True
SECRET_KEY=clave-secreta-para-desarrollo-oneshot

# Para conectar con Supabase en la nube:
# host=aws-1-us-west-2.pooler.supabase.com
# port=6543
# database=postgres
# user=postgres.tu_id_proyecto
# password=tu_password_supabase
```

### 5. Aplicar migraciones y sembrar datos de prueba (OneShot)
```bash
python manage.py migrate
python manage.py seed_oneshot
```
> **Credenciales de prueba generadas por `seed_oneshot`:**
> - Usuario API: `niko` | Contraseña: `TheWorldMachine123!`
> - Superusuario Admin: `admin` | Contraseña: `admin1234`

### 6. Ejecutar servidor de desarrollo
```bash
python manage.py runserver 127.0.0.1:8000
```

---

## 🧪 Ejecución de Pruebas

### Pruebas Unitarias de Django (APITestCase)
```bash
python manage.py test
```

### Pruebas de Integración con cURL (Terminal)
Con el servidor en ejecución, ejecuta en otra terminal:
```bash
./scripts/test_api.sh
```

---

## 📜 Ejemplos de Peticiones con cURL

### 1. Obtener Token JWT
```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "niko", "password": "TheWorldMachine123!"}'
```

### 2. Listar Contactos (Autenticado)
```bash
curl -X GET http://127.0.0.1:8000/api/contactos/ \
  -H "Authorization: Bearer <TU_ACCESS_TOKEN>"
```

### 3. Crear Contacto (Autenticado)
```bash
curl -X POST http://127.0.0.1:8000/api/contactos/ \
  -H "Authorization: Bearer <TU_ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "nombre": "Cedric Piloto",
    "telefono": "+56 9 9999 0000",
    "correo": "cedric.flight@inacap.cl",
    "direccion": "Hangar de la Máquina Voladora, El Refugio"
  }'
```

---

## 🌐 Despliegue en Producción (Vercel + Supabase)

- **URL Pública de la API en Producción**: `https://ti3041-es03-agenda.vercel.app/api/`
- **Endpoint de Estado**: `https://ti3041-es03-agenda.vercel.app/api/status/`
- **Base de Datos**: PostgreSQL alojado en Supabase (AWS us-west-2).
  1. Configura en el panel de Vercel las variables de entorno (`host`, `port`, `database`, `user`, `password`, `SECRET_KEY`, `DEBUG=False`).
  2. Ejecuta `vercel --prod` o conecta el repositorio de GitHub.

---

## 🎥 Video Explicativo (Demostración End-to-End)

- **Enlace al Video (Google Drive)**: [Ver Video de Demostración ES03](https://drive.google.com/file/d/1MgzglV5iOcjIMc1DSFR75TjQVYB4pd0L/view?usp=drive_link)
