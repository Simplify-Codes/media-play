. (Join-Path $PSScriptRoot "common.ps1")

$root = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $root ".run"
$pidFile = Join-Path $runtimeDir "backend.pid"

Write-Step "media_play - stop"

$stopped = 0

$processId = Read-PidFile -Path $pidFile
if ($processId -and (Stop-ProcessTree -ProcessId $processId)) {
    $stopped++
}
if (Test-Path $pidFile) { Remove-Item -Path $pidFile -Force -ErrorAction SilentlyContinue }

# Fallback: caso o arquivo de PID esteja desatualizado ou ausente, procura por
# qualquer uvicorn ainda rodando a partir da pasta deste projeto.
$stopped += Stop-ProjectProcessesByCommandLine -ProjectRoot $root

if ($stopped -gt 0) {
    Write-Ok "$stopped processo(s) do media_play encerrado(s)."
} else {
    Write-Info "Nenhum processo do media_play estava rodando."
}

Write-Info "O Ollama nao foi encerrado - ele e um servico compartilhado com outros projetos seus."
