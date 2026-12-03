param([ValidateSet("mock", "gemini")][string]$Modo = "mock")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$salida = Join-Path "evidencias" ($Modo + "-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Force -Path $salida | Out-Null
$composeArgs = @("compose", "-f", "compose.yaml")
if ($Modo -eq "mock") { $composeArgs += @("-f", "compose.mock.yaml") }
function Guardar-Docker {
    param([string]$Nombre, [string[]]$Argumentos)
    $anterior = $ErrorActionPreference
    try {
        # Windows PowerShell 5.1 convierte stderr nativo (incluido progreso) en ErrorRecord.
        $ErrorActionPreference = "Continue"
        & docker @Argumentos 2>&1 | Tee-Object -FilePath (Join-Path $salida $Nombre)
        $codigo = $LASTEXITCODE
    } finally { $ErrorActionPreference = $anterior }
    if ($codigo -ne 0) { throw "Falló docker; revisar $Nombre" }
}
Guardar-Docker -Nombre "01-versiones.txt" -Argumentos @("version")
Guardar-Docker -Nombre "02-contenedores.txt" -Argumentos ($composeArgs + @("ps"))
foreach ($puerto in @(9200, 9201, 9202)) {
    Invoke-WebRequest -Uri "http://127.0.0.1:$puerto/.well-known/agent-card.json" -OutFile (Join-Path $salida "card-$puerto.json")
}
Guardar-Docker -Nombre "03-mcp.txt" -Argumentos ($composeArgs + @("exec", "-T", "especialistas", "python", "-m", "sma.probe_mcp"))
Guardar-Docker -Nombre "04-a2a.txt" -Argumentos ($composeArgs + @("exec", "-T", "coordinador", "python", "-m", "sma.client", "--format", "json", "--url", "http://coordinador:9200", "--output", "/tmp/resultado.json"))
Guardar-Docker -Nombre "05-validacion.txt" -Argumentos ($composeArgs + @("exec", "-T", "coordinador", "python", "-m", "sma.verify_result", "/tmp/resultado.json", "--mode", $Modo))
Guardar-Docker -Nombre "06-copia.txt" -Argumentos ($composeArgs + @("cp", "coordinador:/tmp/resultado.json", (Join-Path $salida "resultado.json")))
Guardar-Docker -Nombre "07-logs.txt" -Argumentos ($composeArgs + @("logs", "--no-color"))
# No guardar docker inspect completo ni compose config expandido: pueden contener la API key.
Guardar-Docker -Nombre "08-red.txt" -Argumentos @("network", "inspect", "sma-incidentes_sma", "--format", "{{json .Containers}}")
Copy-Item -LiteralPath "compose.yaml" -Destination (Join-Path $salida "compose.yaml")
Write-Output "Evidencias guardadas en $salida. Las ejecuciones mock no prueban Gemini."
