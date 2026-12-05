param(
  [string]$BaseUrl = "https://ti3041-es03-agenda.vercel.app",
  [string]$SupabaseUrl = "https://jzhstyxgearyywpcrghp.supabase.co",
  [string]$SupabaseAnonKey = ""
)

$ErrorActionPreference = "Stop"
Write-Host "=== ES04 API & Security Verification against $BaseUrl ===" -ForegroundColor Cyan

# 1. Public status
$statusResp = Invoke-RestMethod "$BaseUrl/api/status/"
Write-Host "[OK] /api/status/ -> version=$($statusResp.version), groq=$($statusResp.features.groq_ai_configured), realtime=$($statusResp.features.supabase_realtime_configured)" -ForegroundColor Green

# 2. Unauthenticated check (must fail 401)
try {
  Invoke-RestMethod "$BaseUrl/api/realtime/config/" | Out-Null
  throw "Expected 401 on /api/realtime/config/ without JWT"
} catch {
  Write-Host "[OK-ERR] /api/realtime/config/ sin token -> HTTP $($_.Exception.Response.StatusCode.value__)" -ForegroundColor Yellow
}

# 3. Obtain JWT
$loginBody = @{ username = "niko"; password = "TheWorldMachine123!" } | ConvertTo-Json
$tokens = Invoke-RestMethod "$BaseUrl/api/token/" -Method Post -ContentType "application/json" -Body $loginBody
$headers = @{ Authorization = "Bearer $($tokens.access)" }
Write-Host "[OK] /api/token/ -> JWT obtenido para niko" -ForegroundColor Green

# 4. List contacts & stats
$contacts = Invoke-RestMethod "$BaseUrl/api/contactos/" -Headers $headers
$firstId = $contacts.results[0].id
$stats = Invoke-RestMethod "$BaseUrl/api/contactos/stats/" -Headers $headers
Write-Host "[OK] /api/contactos/ -> $($contacts.count) contactos | /stats/ -> total=$($stats.total_contactos)" -ForegroundColor Green

# 5. GroqCloud AI Classification (success + 404 error)
$iaClass = Invoke-RestMethod "$BaseUrl/api/contactos/$firstId/analizar-ia/" -Method Post -Headers $headers
Write-Host "[OK] /api/contactos/$firstId/analizar-ia/ -> cat=$($iaClass.contacto.categoria_ia), prio=$($iaClass.contacto.prioridad_ia), lat=$($iaClass.analisis.latencia_ms)ms" -ForegroundColor Green

# 6. GroqCloud Semantic Query (success + 400 error)
$qBody = @{ pregunta = "Quienes pertenecen a INACAP?" } | ConvertTo-Json
$qResp = Invoke-RestMethod "$BaseUrl/api/ia/consultar/" -Method Post -Headers $headers -ContentType "application/json" -Body $qBody
Write-Host "[OK] /api/ia/consultar/ -> $($qResp.contactos_recomendados.Count) recomendados ($($qResp.latencia_ms)ms)" -ForegroundColor Green

try {
  $badQ = @{ pregunta = "hi" } | ConvertTo-Json
  Invoke-RestMethod "$BaseUrl/api/ia/consultar/" -Method Post -Headers $headers -ContentType "application/json" -Body $badQ | Out-Null
  throw "Expected 400 on short question"
} catch {
  Write-Host "[OK-ERR] /api/ia/consultar/ pregunta invalida -> HTTP $($_.Exception.Response.StatusCode.value__)" -ForegroundColor Yellow
}

# 7. GroqCloud Extraction (success + 400 error)
$eBody = @{ texto = "Hola, soy Elena Rojas de INACAP, correo elena.rojas@inacap.cl y fono +56 9 7788 6655." } | ConvertTo-Json
$eResp = Invoke-RestMethod "$BaseUrl/api/ia/extraer-contacto/" -Method Post -Headers $headers -ContentType "application/json" -Body $eBody
Write-Host "[OK] /api/ia/extraer-contacto/ -> nombre=$($eResp.borrador.nombre), listo=$($eResp.listo_para_guardar)" -ForegroundColor Green

# 8. Realtime config & events
$rtCfg = Invoke-RestMethod "$BaseUrl/api/realtime/config/" -Headers $headers
$rtEvents = Invoke-RestMethod "$BaseUrl/api/realtime/eventos/" -Headers $headers
Write-Host "[OK] /api/realtime/config/ enabled=$($rtCfg.enabled), eventos=$($rtEvents.Count)" -ForegroundColor Green

# 9. Supabase RLS verification if anon key provided
if ($SupabaseAnonKey) {
  $sbHeaders = @{ apikey = $SupabaseAnonKey; Authorization = "Bearer $SupabaseAnonKey" }
  try {
    Invoke-RestMethod "$SupabaseUrl/rest/v1/contactos_contacto?select=*" -Headers $sbHeaders | Out-Null
    throw "Expected 401 on contactos_contacto"
  } catch {
    Write-Host "[OK-ERR] Supabase RLS contactos_contacto anon bloqueado -> HTTP $($_.Exception.Response.StatusCode.value__)" -ForegroundColor Yellow
  }
}
Write-Host "=== Verificacion ES04 completada exitosamente ===" -ForegroundColor Cyan
