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
    Write-Ok "Ja esta rodando (PID $existingPid). Acesse http://127.0.0.1:8000"
    exit 0
}

if (-not (Test-Path $venvPython)) {
    Write-Warn "Ambiente virtual nao encontrado em .venv"
    Write-Info "Rode: python -m venv .venv"
    Write-Info "Depois: .venv\Scripts\python.exe -m pip install -r requirements.txt"
    exit 1
}

if (Test-HttpReady -Url "http://127.0.0.1:11434/api/tags") {
    Write-Ok "Ollama respondendo (traducao disponivel)."
} else {
    Write-Warn "Ollama nao respondeu em http://127.0.0.1:11434 - a traducao vai falhar ate ele estar rodando."
    Write-Info "Abra o Ollama (icone na bandeja) ou rode 'ollama serve'."
}

Write-Step "Iniciando servidor"
$command = "call `"$venvPython`" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 1>> `"$stdoutLog`" 2>> `"$stderrLog`""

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

if (-not (Wait-ForHttpReady -Url $backendUrl -TimeoutSeconds 30)) {
    Write-Warn "O servidor nao respondeu a tempo. Ultimas linhas do log:"
    if (Test-Path $stderrLog) { Get-Content -Path $stderrLog -Tail 20 }
    exit 1
}

Write-Ok "Rodando em http://127.0.0.1:8000"
