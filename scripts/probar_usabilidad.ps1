<#
.SYNOPSIS
Levanta Ariadna en local (web y API en http://localhost:8080) para pruebas de usabilidad.

.PARAMETER Limpio
Empieza sin solicitudes anteriores. El estado previo no se borra: la carpeta backend/estado-api se renombra.

.PARAMETER Gemini
Usa los agentes reales (requiere la llave y los modelos en backend/.env; gasta cuota).
Sin este parametro las respuestas son fijas: Ariadna no entiende el mensaje.

.EXAMPLE
.\scripts\probar_usabilidad.ps1 -Limpio
#>
[CmdletBinding()]
param(
    [switch]$Limpio,
    [switch]$Gemini
)

$ErrorActionPreference = 'Stop'

$puerto = 8080
$url = "http://localhost:$puerto"
# Solo para las cuentas sinteticas en este equipo: el servidor escucha en 127.0.0.1.
$clave = 'prueba-ariadna-2026'

$raiz = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $raiz 'backend'
$frontend = Join-Path $raiz 'frontend'

function Invoke-Paso([string]$Descripcion, [scriptblock]$Orden) {
    Write-Host "==> $Descripcion" -ForegroundColor Cyan
    & $Orden
    if ($LASTEXITCODE -ne 0) { throw "Falló: $Descripcion (código $LASTEXITCODE)" }
}

if (Get-NetTCPConnection -LocalPort $puerto -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "El puerto $puerto ya está en uso. Cierra el otro servidor y vuelve a ejecutar." -ForegroundColor Red
    exit 1
}

Push-Location $frontend
try {
    if (-not (Test-Path 'node_modules')) { Invoke-Paso 'Instalando el frontend' { npm.cmd ci } }
    Invoke-Paso 'Compilando el frontend' { npm.cmd run build }
}
finally { Pop-Location }

Push-Location $backend
try {
    if (-not (Test-Path '.env')) {
        Copy-Item '.env.example' '.env'
        Invoke-Paso 'Creando backend/.env' { uv run python -m scripts.generar_secretos }
    }

    if ($Limpio -and (Test-Path 'estado-api')) {
        $respaldo = "estado-api-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Rename-Item 'estado-api' $respaldo
        Write-Host "==> Estado anterior guardado en backend/$respaldo" -ForegroundColor Cyan
    }

    # Valen solo mientras corre el script y ganan sobre backend/.env, que no se modifica.
    $variables = @{
        ARIADNA_AGENTES          = $(if ($Gemini) { 'gemini' } else { 'simulados' })
        ARIADNA_CORREO           = 'simulado'
        LANGSMITH_TRACING        = 'false'
        ARIADNA_CLAVE_USUARIO    = $clave
        ARIADNA_CLAVE_TI         = $clave
        ARIADNA_CLAVE_SUPERVISOR = $clave
    }
    $anteriores = @{}
    foreach ($nombre in $variables.Keys) {
        $anteriores[$nombre] = [Environment]::GetEnvironmentVariable($nombre)
        [Environment]::SetEnvironmentVariable($nombre, $variables[$nombre])
    }

    $abrirNavegador = $null
    try {
        Write-Host ''
        Write-Host "  Web:         $url/acceso"
        Write-Host "  Usuario:     ana.ruiz@alfa.example"
        Write-Host "  TI (mesa):   luis.herrera@alfa.example"
        Write-Host "  Supervisor:  sara.molina@alfa.example"
        Write-Host "  Contraseña:  $clave"
        Write-Host ''
        Write-Host "  Abre usuario en una ventana normal y TI en una de incógnito: comparten la sesión."
        Write-Host "  Cinco contraseñas mal escritas bloquean el acceso; reinicia el script para desbloquear."
        if (-not $Gemini) {
            Write-Host "  Agentes simulados: el borrador siempre es el mismo. Usa -Gemini para respuestas reales." -ForegroundColor Yellow
        }
        Write-Host "  Ctrl+C detiene el servidor."
        Write-Host ''

        $abrirNavegador = Start-Job -ArgumentList $url, $puerto -ScriptBlock {
            param($url, $puerto)
            foreach ($intento in 1..60) {
                try {
                    # 127.0.0.1 y no localhost: PowerShell 5.1 prueba antes ::1 y agota la espera.
                    Invoke-RestMethod "http://127.0.0.1:$puerto/api/salud" -TimeoutSec 2 | Out-Null
                    Start-Process "$url/acceso"
                    return
                }
                catch { Start-Sleep -Seconds 1 }
            }
        }

        uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 127.0.0.1 --port $puerto
    }
    finally {
        if ($abrirNavegador) { Remove-Job $abrirNavegador -Force }
        foreach ($nombre in $anteriores.Keys) {
            [Environment]::SetEnvironmentVariable($nombre, $anteriores[$nombre])
        }
    }
}
finally { Pop-Location }
