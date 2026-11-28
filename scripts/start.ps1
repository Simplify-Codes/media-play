. (Join-Path $PSScriptRoot "common.ps1")

$root = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $root ".run"
$pidFile = Join-Path $runtimeDir "backend.pid"
$stdoutLog = Join-Path $runtimeDir "backend.out.log"
$stderrLog = Join-Path $runtimeDir "backend.err.log"
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$backendUrl = "http://127.0.0.1:8000/api/courses"

New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null

Write-Step "media_play - start"

$existingPid = Read-PidFile -Path $pidFile
if ($existingPid -and (Test-ProcessAlive -ProcessId $existingPid)) {
    Write-Ok "Ja esta rodando (PID $existingPid). Abrindo http://127.0.0.1:8000"
    Start-Process "http://127.0.0.1:8000"
    exit 0
}

if (-not (Test-Path $venvPython)) {
    Write-Warn "O media//play ainda nao foi instalado."
    Write-Info "De dois cliques em instalar.cmd (na pasta do projeto) e tente de novo."
    exit 1
}

if (Import-ProjectConfig -ProjectRoot $root) {
    Write-Ok "Modo de transcricao: $env:MEDIA_PLAY_WHISPER_DEVICE (config.env)"
} else {
    Write-Warn "config.env nao encontrado - usando o padrao (NVIDIA/CUDA). Rode instalar.cmd para detectar automaticamente."
}

if (Start-OllamaIfNeeded) {
    Write-Ok "Ollama respondendo (traducao disponivel)."
} else {
    Write-Warn "Ollama nao respondeu em http://127.0.0.1:11434 - a traducao vai falhar ate ele estar rodando."
    Write-Info "Abra o Ollama pelo menu Iniciar ou rode instalar.cmd de novo."
}

$listenHost = if ($env:MEDIA_PLAY_HOST) { $env:MEDIA_PLAY_HOST } else { "0.0.0.0" }
$env:MEDIA_PLAY_HOST = $listenHost

Write-Step "Iniciando servidor"
$command = "call `"$venvPython`" -m uvicorn backend.app.main:app --host $listenHost --port 8000 1>> `"$stdoutLog`" 2>> `"$stderrLog`""

$startInfo = New-Object System.Diagnostics.ProcessStartInfo
$startInfo.FileName = "cmd.exe"
$startInfo.Arguments = "/c $command"
$startInfo.WorkingDirectory = $root
$startInfo.UseShellExecute = $false
$startInfo.CreateNoWindow = $true

$process = [System.Diagnostics.Process]::Start($startInfo)
if (-not $process) {
    throw "Falha ao iniciar o processo em segundo plano."
}
Save-PidFile -Path $pidFile -ProcessId $process.Id
Write-Info "Processo iniciado (PID $($process.Id)). Aguardando responder..."
Write-Info "(na primeira vez pode levar 1-2 minutos)"

$ready = $false
$deadline = (Get-Date).AddSeconds(180)
while ((Get-Date) -lt $deadline) {
    if (Test-HttpReady -Url $backendUrl) { $ready = $true; break }
    if ($process.HasExited) { break }
    Start-Sleep -Seconds 1
}

if (-not $ready) {
    if ($process.HasExited) {
        Write-Warn "O servidor fechou sozinho. Ultimas linhas do log:"
        if (Test-Path $pidFile) { Remove-Item -Path $pidFile -Force -ErrorAction SilentlyContinue }
    } else {
        Write-Warn "O servidor nao respondeu a tempo. Ultimas linhas do log:"
    }
    if (Test-Path $stderrLog) { Get-Content -Path $stderrLog -Tail 20 }
    exit 1
}

Write-Host ""
Write-Ok "media//play aberto no navegador:  http://127.0.0.1:8000"
Start-Process "http://127.0.0.1:8000"

$lanUrl = $null
try { $lanUrl = (Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/system" -TimeoutSec 10).lan_url } catch { }
if ($lanUrl) {
    Write-Host ""
    Write-Host "  No celular (mesma rede Wi-Fi):  $lanUrl" -ForegroundColor Cyan
    Write-Info "Ou leia o QR code no painel 'Ver no celular' da pagina inicial."
    if (-not (Test-FirewallRule)) {
        Write-Warn "O firewall do Windows pode bloquear o celular. Rode instalar.cmd de novo para liberar."
    }
    $publicNet = Get-PublicNetworkName
    if ($publicNet) {
        Write-Warn "A rede '$publicNet' esta marcada como Publica - o celular nao vai conseguir acessar."
        Write-Info "Se for a rede da sua casa: Configuracoes > Rede e Internet > Wi-Fi/Ethernet > '$publicNet' > Perfil de rede: Privada."
    }
}

Write-Host ""
Write-Info "Para fechar o servidor depois, use stop.cmd."
