#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-https://ti3041-es03-agenda.vercel.app}"
echo "=== Verificacion ES04 cURL contra $BASE_URL ==="

echo "1) GET /api/status/"
curl -sS "$BASE_URL/api/status/" | head -c 400; echo ""

echo "2) ERROR esperado 401 sin JWT en /api/realtime/config/"
curl -s -o /dev/null -w "HTTP %{http_code}\n" "$BASE_URL/api/realtime/config/"

echo "3) POST /api/token/ (niko)"
TOKEN=$(curl -sS -X POST "$BASE_URL/api/token/" \
  -H "Content-Type: application/json" \
  -d '{"username":"niko","password":"TheWorldMachine123!"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access'])")

echo "4) GET /api/contactos/stats/"
curl -sS -H "Authorization: Bearer $TOKEN" "$BASE_URL/api/contactos/stats/" | head -c 400; echo ""

echo "5) POST /api/ia/consultar/ (Exitoso)"
curl -sS -X POST "$BASE_URL/api/ia/consultar/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"pregunta":"Quienes pertenecen a INACAP?"}' | head -c 400; echo ""

echo "6) POST /api/ia/consultar/ (Error 400 validacion)"
curl -s -o /dev/null -w "HTTP %{http_code}\n" -X POST "$BASE_URL/api/ia/consultar/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"pregunta":"hi"}'

echo "7) GET /api/realtime/eventos/"
curl -sS -H "Authorization: Bearer $TOKEN" "$BASE_URL/api/realtime/eventos/" | head -c 400; echo ""
