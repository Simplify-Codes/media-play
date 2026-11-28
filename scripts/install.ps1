param(
    # auto = detecta NVIDIA sozinho; nvidia = forca CUDA; cpu = forca processador
    [ValidateSet("auto", "nvidia", "cpu")]
    [string]$Modo = "auto",
    [switch]$SemAtalho
)

. (Join-Path $PSScriptRoot "common.ps1")

$root = Split-Path -Parent $PSScriptRoot
$venvDir = Join-Path $root ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$configFile = Join-Path $root "config.env"
$downloadDir = Join-Path $root ".run\downloads"
$ollamaModel = "qwen3.5:latest"

$PythonInstallerUrl = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
$OllamaInstallerUrl = "https://ollama.com/download/OllamaSetup.exe"

$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Fail {
    param([string]$Text)
    Write-Host ""
    Write-Host "[X] $Text" -ForegroundColor Red
    exit 1
}

function Test-Winget { return $null -ne (Get-Command winget -ErrorAction SilentlyContinue) }

function Install-WithWinget {
    param([string]$Id)
    if (-not (Test-Winget)) { return $false }
    Write-Info "Instalando $Id pelo winget..."
    & winget install --id $Id -e --scope user --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        # Alguns pacotes nao aceitam --scope user; tenta sem.
        & winget install --id $Id -e --silent --accept-package-agreements --accept-source-agreements
    }
    return ($LASTEXITCODE -eq 0)
}

function Invoke-Download {
    param([string]$Url, [string]$Name)
    New-Item -ItemType Directory -Force -Path $downloadDir | Out-Null
    $target = Join-Path $downloadDir $Name
    Write-Info "Baixando $Url ..."
    Invoke-WebRequest -Uri $Url -OutFile $target -UseBasicParsing
    return $target
}

# ---------- Python 3.11 ----------

function Find-Python311 {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        (Join-Path $env:ProgramFiles "Python311\python.exe")
    )
    foreach ($path in $candidates) { if (Test-Path $path) { return $path } }

    $launchers = @("py", (Join-Path $env:LOCALAPPDATA "Programs\Python\Launcher\py.exe"), (Join-Path $env:WINDIR "py.exe"))
    foreach ($launcher in $launchers) {
        if (-not (Get-Command $launcher -ErrorAction SilentlyContinue)) { continue }
        try {
            $exe = & $launcher -3.11 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe -and (Test-Path $exe.Trim())) { return $exe.Trim() }
        } catch { continue }
    }
    return $null
}

function Install-Python311 {
    if (Install-WithWinget -Id "Python.Python.3.11") {
        $found = Find-Python311
        if ($found) { return $found }
    }
    $installer = Invoke-Download -Url $PythonInstallerUrl -Name "python-3.11-installer.exe"
    Write-Info "Executando instalador do Python (sem janelas)..."
    $proc = Start-Process -FilePath $installer -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_test=0" -Wait -PassThru
    if ($proc.ExitCode -ne 0) { Fail "O instalador do Python terminou com erro ($($proc.ExitCode))." }
    return (Find-Python311)
}

# ---------- Ollama ----------

function Install-Ollama {
    if (Install-WithWinget -Id "Ollama.Ollama") {
        $found = Find-OllamaExe
        if ($found) { return $found }
    }
    $installer = Invoke-Download -Url $OllamaInstallerUrl -Name "OllamaSetup.exe"
    Write-Info "Executando instalador do Ollama (sem janelas)..."
    $proc = Start-Process -FilePath $installer -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait -PassThru
    if ($proc.ExitCode -ne 0) { Fail "O instalador do Ollama terminou com erro ($($proc.ExitCode))." }
    return (Find-OllamaExe)
}

# ---------- GPU ----------

function Test-NvidiaGpu {
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if (-not $smi) {
        $fallback = Join-Path $env:WINDIR "System32\nvidia-smi.exe"
        if (Test-Path $fallback) { $smi = $fallback } else { return $false }
    }
    try {
        & $smi -L *> $null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

# =====================================================================

Write-Host ""
Write-Host "  media//play - instalacao" -ForegroundColor Cyan
Write-Host "  Isso pode levar de 10 a 30 minutos na primeira vez (downloads grandes)."

Write-Step "1/7 Python 3.11"
$python = Find-Python311
if ($python) {
    Write-Ok "Python 3.11 encontrado: $python"
} else {
    Write-Info "Python 3.11 nao encontrado. Instalando..."
    $python = Install-Python311
    if (-not $python) { Fail "Nao foi possivel instalar o Python 3.11. Instale manualmente em python.org e rode o instalador de novo." }
    Write-Ok "Python 3.11 instalado: $python"
}

Write-Step "2/7 Placa de video"
$useCuda = switch ($Modo) {
    "nvidia" { $true }
    "cpu" { $false }
    default { Test-NvidiaGpu }
}
if ($useCuda) {
    Write-Ok "Placa NVIDIA detectada - a transcricao vai usar a GPU (mais rapido)."
    $requirements = Join-Path $root "requirements.txt"
    $device = "cuda"; $computeType = "float16"
} else {
    Write-Ok "Sem placa NVIDIA - a transcricao vai usar o processador (funciona, so e mais lento)."
    $requirements = Join-Path $root "requirements-cpu.txt"
    $device = "cpu"; $computeType = "int8"
}

Write-Step "3/7 Ambiente do projeto"
if (Test-Path $venvPython) {
    $venvVersion = $null
    try { $venvVersion = & $venvPython -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null } catch { }
    if ($venvVersion -ne "3.11") {
        Write-Warn "Ambiente antigo com Python $venvVersion. Recriando com 3.11..."
        Remove-Item -Recurse -Force $venvDir
    }
}
if (-not (Test-Path $venvPython)) {
    & $python -m venv $venvDir
    if ($LASTEXITCODE -ne 0) { Fail "Falha ao criar o ambiente virtual (.venv)." }
}
Write-Info "Instalando bibliotecas (Whisper, Piper, servidor)..."
& $venvPython -m pip install --upgrade pip --disable-pip-version-check -q
& $venvPython -m pip install -r $requirements --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { Fail "Falha ao instalar as bibliotecas. Verifique a internet e rode o instalador de novo." }
Write-Ok "Bibliotecas instaladas."

@(
    "# Gerado por instalar.cmd. Pode editar a mao; rode instalar.cmd -Modo cpu|nvidia para trocar."
    "MEDIA_PLAY_WHISPER_DEVICE=$device"
    "MEDIA_PLAY_WHISPER_COMPUTE_TYPE=$computeType"
    "MEDIA_PLAY_WHISPER_MODEL=small"
    "# 0.0.0.0 = acessivel pelo celular na mesma rede; 127.0.0.1 = so neste PC"
    "MEDIA_PLAY_HOST=0.0.0.0"
) | Set-Content -Path $configFile -Encoding ascii
Write-Ok "Configuracao salva em config.env"

Write-Step "4/7 Ollama (tradutor)"
$ollama = Find-OllamaExe
if ($ollama) {
    Write-Ok "Ollama encontrado: $ollama"
} else {
    Write-Info "Ollama nao encontrado. Instalando..."
    $ollama = Install-Ollama
    if (-not $ollama) { Fail "Nao foi possivel instalar o Ollama. Instale manualmente em ollama.com e rode o instalador de novo." }
    Write-Ok "Ollama instalado."
}
if (-not (Start-OllamaIfNeeded)) { Fail "O Ollama foi instalado mas nao respondeu. Abra o Ollama pelo menu Iniciar e rode o instalador de novo." }
Write-Ok "Ollama rodando."

Write-Step "5/7 Modelo de traducao ($ollamaModel)"
$hasModel = $false
try {
    $tags = Invoke-RestMethod -Uri $OllamaApiUrl -TimeoutSec 5
    $hasModel = @($tags.models | Where-Object { $_.name -eq $ollamaModel }).Count -gt 0
} catch { }
if ($hasModel) {
    Write-Ok "Modelo ja baixado."
} else {
    Write-Info "Baixando o modelo (alguns GB, pode demorar)..."
    & $ollama pull $ollamaModel
    if ($LASTEXITCODE -ne 0) { Fail "Falha ao baixar o modelo $ollamaModel. Rode o instalador de novo para continuar de onde parou." }
    Write-Ok "Modelo baixado."
}

Write-Step "6/7 Acesso pelo celular (rede local)"
if (Test-FirewallRule) {
    Write-Ok "Firewall ja liberado para redes privadas."
} else {
    # O processo que abre a porta e o Python base (o python.exe do .venv so repassa para ele).
    $basePython = (& $venvPython -c "import sys; print(sys._base_executable)").Trim()
    Write-Info "O Windows vai pedir permissao de administrador para liberar a porta 8000 so em redes privadas (casa)."
    $netshArgs = "advfirewall firewall add rule name=`"$FirewallRuleName`" dir=in action=allow program=`"$basePython`" protocol=TCP localport=8000 profile=private"
    try {
        Start-Process -FilePath "netsh.exe" -ArgumentList $netshArgs -Verb RunAs -Wait -WindowStyle Hidden
    } catch { }
    if (Test-FirewallRule) {
        Write-Ok "Firewall liberado. Abra o link que o start.cmd mostra no celular."
    } else {
        Write-Warn "Permissao negada - o app funciona normalmente no PC, mas o celular pode ser bloqueado."
        Write-Info "Rode instalar.cmd de novo e clique em Sim quando o Windows pedir."
    }
}

Write-Step "7/7 Atalhos"
if ($SemAtalho) {
    Write-Info "Pulando atalhos (-SemAtalho)."
} else {
    $desktop = [Environment]::GetFolderPath("Desktop")
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut((Join-Path $desktop "media play.lnk"))
    $shortcut.TargetPath = Join-Path $root "start.cmd"
    $shortcut.WorkingDirectory = $root
    $shortcut.IconLocation = "$env:WINDIR\System32\imageres.dll,18"
    $shortcut.Description = "Abrir o media//play"
    $shortcut.Save()
    Write-Ok "Atalho 'media play' criado na Area de Trabalho."
}

Write-Host ""
Write-Ok "Tudo pronto! Para usar, de dois cliques em 'media play' na Area de Trabalho (ou em start.cmd)."
