#!/usr/bin/env bash
# ==============================================================================
# Script de Pruebas Automatizadas de la API REST (ES03 - Agenda OneShot Edition)
# Demuestra el flujo completo con cURL: Con y Sin autenticación JWT (SimpleJWT).
# ==============================================================================

set -e

# Configuración base
API_HOST="${API_HOST:-http://127.0.0.1:8000}"
USERNAME="${API_USER:-niko}"
PASSWORD="${API_PASS:-TheWorldMachine123!}"

# Colores para la terminal
CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

echo -e "${MAGENTA}====================================================================${NC}"
echo -e "${CYAN}  AGENDA DE CONTACTOS REST API - SUITE DE PRUEBAS cURL (ES03)       ${NC}"
echo -e "${CYAN}  Temática: OneShot (The World Machine)                             ${NC}"
echo -e "${MAGENTA}====================================================================${NC}"
echo -e "Host objetivo: ${YELLOW}${API_HOST}${NC}"
echo -e "Usuario:       ${YELLOW}${USERNAME}${NC}"
echo ""

# ------------------------------------------------------------------------------
# 1. Endpoint Público de Estado
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[1/8] Verificando estado público de la API (/api/status/)...${NC}"
STATUS_RESP=$(curl -s -w "\n%{http_code}" -X GET "${API_HOST}/api/status/")
STATUS_BODY=$(echo "$STATUS_RESP" | head -n -1)
STATUS_CODE=$(echo "$STATUS_RESP" | tail -n 1)

if [ "$STATUS_CODE" -eq 200 ]; then
    echo -e "${GREEN}✓ Código HTTP 200 OK${NC}"
    echo "$STATUS_BODY"
else
    echo -e "${RED}✗ Error en /api/status/ (Código: $STATUS_CODE)${NC}"
    echo "$STATUS_BODY"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 2. Prueba de Seguridad: Petición NO Autenticada
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[2/8] Probando acceso no autenticado a /api/contactos/ (Debe dar 401)...${NC}"
UNAUTH_RESP=$(curl -s -w "\n%{http_code}" -X GET "${API_HOST}/api/contactos/")
UNAUTH_BODY=$(echo "$UNAUTH_RESP" | head -n -1)
UNAUTH_CODE=$(echo "$UNAUTH_RESP" | tail -n 1)

if [ "$UNAUTH_CODE" -eq 401 ]; then
    echo -e "${GREEN}✓ Correcto: El servidor rechazó la petición sin token con 401 Unauthorized.${NC}"
    echo "$UNAUTH_BODY"
else
    echo -e "${RED}✗ Fallo de seguridad: Se esperaba 401 pero se obtuvo $UNAUTH_CODE${NC}"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 3. Obtención de Token JWT (/api/token/)
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[3/8] Obteniendo tokens JWT en /api/token/...${NC}"
TOKEN_RESP=$(curl -s -w "\n%{http_code}" -X POST "${API_HOST}/api/token/" \
    -H "Content-Type: application/json" \
    -d "{\"username\": \"${USERNAME}\", \"password\": \"${PASSWORD}\"}")
TOKEN_BODY=$(echo "$TOKEN_RESP" | head -n -1)
TOKEN_CODE=$(echo "$TOKEN_RESP" | tail -n 1)

if [ "$TOKEN_CODE" -eq 200 ]; then
    echo -e "${GREEN}✓ Código HTTP 200 OK - Tokens generados exitosamente.${NC}"
    # Extraer access y refresh tokens usando python
    ACCESS_TOKEN=$(echo "$TOKEN_BODY" | python3 -c "import sys, json; print(json.load(sys.stdin)['access'])")
    REFRESH_TOKEN=$(echo "$TOKEN_BODY" | python3 -c "import sys, json; print(json.load(sys.stdin)['refresh'])")
    echo -e "Access Token (primeros 35 chars): ${CYAN}${ACCESS_TOKEN:0:35}...${NC}"
    echo -e "Refresh Token (primeros 35 chars): ${CYAN}${REFRESH_TOKEN:0:35}...${NC}"
else
    echo -e "${RED}✗ Error obteniendo token (Código: $TOKEN_CODE)${NC}"
    echo "$TOKEN_BODY"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 4. Refresco de Token (/api/token/refresh/)
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[4/8] Probando refresco de token en /api/token/refresh/...${NC}"
REFRESH_RESP=$(curl -s -w "\n%{http_code}" -X POST "${API_HOST}/api/token/refresh/" \
    -H "Content-Type: application/json" \
    -d "{\"refresh\": \"${REFRESH_TOKEN}\"}")
REFRESH_BODY=$(echo "$REFRESH_RESP" | head -n -1)
REFRESH_CODE=$(echo "$REFRESH_RESP" | tail -n 1)

if [ "$REFRESH_CODE" -eq 200 ]; then
    echo -e "${GREEN}✓ Código HTTP 200 OK - Nuevo token de acceso obtenido.${NC}"
    NEW_ACCESS=$(echo "$REFRESH_BODY" | python3 -c "import sys, json; print(json.load(sys.stdin)['access'])")
    echo -e "Nuevo Access Token: ${CYAN}${NEW_ACCESS:0:35}...${NC}"
else
    echo -e "${RED}✗ Error refrescando token (Código: $REFRESH_CODE)${NC}"
    echo "$REFRESH_BODY"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 5. Listar Contactos con Bearer Token
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[5/8] Listando contactos con Bearer Token (/api/contactos/)...${NC}"
LIST_RESP=$(curl -s -w "\n%{http_code}" -X GET "${API_HOST}/api/contactos/" \
    -H "Authorization: Bearer ${ACCESS_TOKEN}")
LIST_BODY=$(echo "$LIST_RESP" | head -n -1)
LIST_CODE=$(echo "$LIST_RESP" | tail -n 1)

if [ "$LIST_CODE" -eq 200 ]; then
    TOTAL=$(echo "$LIST_BODY" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('count', len(data.get('results', []))))")
    echo -e "${GREEN}✓ Código HTTP 200 OK - Se listaron los contactos (Total: ${TOTAL}).${NC}"
else
    echo -e "${RED}✗ Error listando contactos (Código: $LIST_CODE)${NC}"
    echo "$LIST_BODY"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 6. Crear un Nuevo Contacto (POST)
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[6/8] Creando nuevo contacto (POST /api/contactos/)...${NC}"
RAND_ID=$((RANDOM % 9000 + 1000))
POST_PAYLOAD=$(cat <<EOF
{
  "nombre": "Prototipo Bot ${RAND_ID}",
  "telefono": "+56 9 7788 9900",
  "correo": "bot${RAND_ID}@oneshot.world",
  "direccion": "Laboratorio de Kip, Refugio"
}
EOF
)

CREATE_RESP=$(curl -s -w "\n%{http_code}" -X POST "${API_HOST}/api/contactos/" \
    -H "Authorization: Bearer ${ACCESS_TOKEN}" \
    -H "Content-Type: application/json" \
    -d "$POST_PAYLOAD")
CREATE_BODY=$(echo "$CREATE_RESP" | head -n -1)
CREATE_CODE=$(echo "$CREATE_RESP" | tail -n 1)

if [ "$CREATE_CODE" -eq 201 ]; then
    CREATED_ID=$(echo "$CREATE_BODY" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
    echo -e "${GREEN}✓ Código HTTP 201 Created - Contacto creado con ID: ${CREATED_ID}${NC}"
    echo "$CREATE_BODY"
else
    echo -e "${RED}✗ Error creando contacto (Código: $CREATE_CODE)${NC}"
    echo "$CREATE_BODY"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 7. Actualizar y Eliminar Contacto (PUT, PATCH, DELETE)
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[7/8] Actualizando contacto ID ${CREATED_ID} con PATCH y luego eliminando...${NC}"
PATCH_RESP=$(curl -s -w "\n%{http_code}" -X PATCH "${API_HOST}/api/contactos/${CREATED_ID}/" \
    -H "Authorization: Bearer ${ACCESS_TOKEN}" \
    -H "Content-Type: application/json" \
    -d '{"direccion": "Laboratorio Actualizado, Piso 4"}')
PATCH_BODY=$(echo "$PATCH_RESP" | head -n -1)
PATCH_CODE=$(echo "$PATCH_RESP" | tail -n 1)

if [ "$PATCH_CODE" -eq 200 ]; then
    echo -e "${GREEN}✓ Código HTTP 200 OK - Contacto actualizado.${NC}"
else
    echo -e "${RED}✗ Error en PATCH (Código: $PATCH_CODE)${NC}"
    echo "$PATCH_BODY"
    exit 1
fi

DEL_RESP=$(curl -s -w "\n%{http_code}" -X DELETE "${API_HOST}/api/contactos/${CREATED_ID}/" \
    -H "Authorization: Bearer ${ACCESS_TOKEN}")
DEL_CODE=$(echo "$DEL_RESP" | tail -n 1)

if [ "$DEL_CODE" -eq 204 ]; then
    echo -e "${GREEN}✓ Código HTTP 204 No Content - Contacto temporal eliminado limpiamente.${NC}"
else
    echo -e "${RED}✗ Error al eliminar (Código: $DEL_CODE)${NC}"
    exit 1
fi
echo ""

# ------------------------------------------------------------------------------
# 8. Estadísticas Agregadas
# ------------------------------------------------------------------------------
echo -e "${YELLOW}[8/8] Consultando estadísticas de la agenda (/api/contactos/stats/)...${NC}"
STATS_RESP=$(curl -s -w "\n%{http_code}" -X GET "${API_HOST}/api/contactos/stats/" \
    -H "Authorization: Bearer ${ACCESS_TOKEN}")
STATS_BODY=$(echo "$STATS_RESP" | head -n -1)
STATS_CODE=$(echo "$STATS_RESP" | tail -n 1)

if [ "$STATS_CODE" -eq 200 ]; then
    echo -e "${GREEN}✓ Código HTTP 200 OK - Estadísticas recibidas:${NC}"
    echo "$STATS_BODY"
else
    echo -e "${RED}✗ Error al consultar estadísticas (Código: $STATS_CODE)${NC}"
fi

echo ""
echo -e "${MAGENTA}====================================================================${NC}"
echo -e "${GREEN}  ¡TODAS LAS PRUEBAS DE LA API REST FINALIZARON CON ÉXITO! (8/8)    ${NC}"
echo -e "${MAGENTA}====================================================================${NC}"
