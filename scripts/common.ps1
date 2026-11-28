$ErrorActionPreference = "Stop"

function Write-Info { param([string]$Text) Write-Host "  $Text" }
function Write-Ok { param([string]$Text) Write-Host "[OK] $Text" -ForegroundColor Green }
function Write-Warn { param([string]$Text) Write-Host "[!] $Text" -ForegroundColor Yellow }
function Write-Step { param([string]$Text) Write-Host ""; Write-Host "== $Text ==" -ForegroundColor Cyan }

function Save-PidFile {
    param([string]$Path, [int]$ProcessId)
    Set-Content -Path $Path -Value ([string]$ProcessId) -Encoding ascii
}

function Read-PidFile {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return $null }
    $raw = (Get-Content -Path $Path -Raw).Trim()
    $parsed = 0
    if ([int]::TryParse($raw, [ref]$parsed)) { return $parsed }
    return $null
}

function Test-ProcessAlive {
    param([int]$ProcessId)
    return $null -ne (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)
}

function Get-ChildProcessIds {
    param([int]$ParentProcessId)
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId = $ParentProcessId" -ErrorAction SilentlyContinue
    $ids = @()
    foreach ($child in $children) {
        $ids += $child.ProcessId
        $ids += Get-ChildProcessIds -ParentProcessId $child.ProcessId
    }
    return $ids
}

function Stop-ProcessTree {
    param([int]$ProcessId)
    $allIds = @(Get-ChildProcessIds -ParentProcessId $ProcessId)
    $allIds += $ProcessId
    $stoppedAny = $false
    foreach ($id in ($allIds | Sort-Object -Unique -Descending)) {
        try {
            Stop-Process -Id $id -Force -ErrorAction Stop
            $stoppedAny = $true
        } catch { continue }
    }
    return $stoppedAny
}

function Stop-ProjectProcessesByCommandLine {
    param([string]$ProjectRoot)
    $escapedRoot = [regex]::Escape($ProjectRoot)
    $processes = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandLine -and $_.CommandLine -match $escapedRoot -and $_.CommandLine -match "uvicorn"
    }
    $stopped = 0
    foreach ($process in ($processes | Sort-Object ProcessId -Unique)) {
        if (Stop-ProcessTree -ProcessId $process.ProcessId) { $stopped++ }
    }
    return $stopped
}

function Test-HttpReady {
    param([string]$Url)
    try {
        $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        return $resp.StatusCode -eq 200
    } catch { return $false }
}

function Wait-ForHttpReady {
    param([string]$Url, [int]$TimeoutSeconds = 30)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-HttpReady -Url $Url) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

# ---------- config persistida (config.env) ----------

function Import-ProjectConfig {
    param([string]$ProjectRoot)
    $configFile = Join-Path $ProjectRoot "config.env"
    if (-not (Test-Path $configFile)) { return $false }
    foreach ($line in Get-Content -Path $configFile) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("#") -or -not $trimmed.Contains("=")) { continue }
        $name, $value = $trimmed.Split("=", 2)
        $name = $name.Trim()
        # Variaveis ja definidas na janela atual tem prioridade sobre o arquivo.
        if (-not [Environment]::GetEnvironmentVariable($name, "Process")) {
            [Environment]::SetEnvironmentVariable($name, $value.Trim(), "Process")
        }
    }
    return $true
}

# ---------- Ollama ----------

$OllamaApiUrl = "http://127.0.0.1:11434/api/tags"

function Find-OllamaExe {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"),
        (Join-Path $env:ProgramFiles "Ollama\ollama.exe")
    )
    foreach ($path in $candidates) { if (Test-Path $path) { return $path } }
    return $null
}

function Start-OllamaIfNeeded {
    if (Test-HttpReady -Url $OllamaApiUrl) { return $true }
    $exe = Find-OllamaExe
    if (-not $exe) { return $false }
    $appExe = Join-Path (Split-Path -Parent $exe) "ollama app.exe"
    if (Test-Path $appExe) {
        Start-Process -FilePath $appExe | Out-Null
    } else {
        Start-Process -FilePath $exe -ArgumentList "serve" -WindowStyle Hidden | Out-Null
    }
    return (Wait-ForHttpReady -Url $OllamaApiUrl -TimeoutSeconds 40)
}

# ---------- rede local (celular) ----------

$FirewallRuleName = "media play"

function Test-FirewallRule {
    return $null -ne (Get-NetFirewallRule -DisplayName $FirewallRuleName -ErrorAction SilentlyContinue)
}

function Get-PublicNetworkName {
    # Retorna o nome da rede atual se ela estiver marcada como Publica (o firewall bloqueia o celular).
    $profiles = Get-NetConnectionProfile -ErrorAction SilentlyContinue | Where-Object {
        $_.IPv4Connectivity -ne "Disconnected" -and $_.NetworkCategory -eq "Public"
    }
    if ($profiles) { return ($profiles | Select-Object -First 1).Name }
    return $null
}
