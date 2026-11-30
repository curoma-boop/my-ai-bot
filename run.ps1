$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPath = Join-Path $projectRoot ".venv"
$pythonPath = Join-Path $venvPath "Scripts\python.exe"
$ollamaPath = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"

if (-not (Test-Path $pythonPath)) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    python -m venv $venvPath
}

if (-not (Test-Path $ollamaPath)) {
    $ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
    if ($ollamaCommand) {
        $ollamaPath = $ollamaCommand.Source
    } else {
        Write-Host "Ollama is not installed. Install it from https://ollama.com/download/windows" -ForegroundColor Red
        exit 1
    }
}

Write-Host "Checking Ollama..." -ForegroundColor Cyan
$models = & $ollamaPath list 2>$null
if ($models -notmatch "qwen2.5:3b") {
    Write-Host "Downloading local model qwen2.5:3b..." -ForegroundColor Cyan
    & $ollamaPath pull qwen2.5:3b
    if ($LASTEXITCODE -ne 0) {
        throw "Ollama model download failed."
    }
}

Write-Host "Waiting for Ollama API..." -ForegroundColor Cyan
$ready = $false
for ($attempt = 1; $attempt -le 15; $attempt++) {
    try {
        Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -UseBasicParsing -TimeoutSec 2 | Out-Null
        $ready = $true
        break
    } catch {
        Start-Sleep -Seconds 1
    }
}

if (-not $ready) {
    Write-Host "Starting Ollama server..." -ForegroundColor Cyan
    Start-Process -FilePath $ollamaPath -ArgumentList "serve" -WindowStyle Hidden
    for ($attempt = 1; $attempt -le 30; $attempt++) {
        try {
            Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -UseBasicParsing -TimeoutSec 2 | Out-Null
            $ready = $true
            break
        } catch {
            Start-Sleep -Seconds 1
        }
    }
}

if (-not $ready) {
    throw "Ollama API is not responding on http://localhost:11434."
}

Write-Host "Installing dependencies..." -ForegroundColor Cyan
& $pythonPath -m pip install --disable-pip-version-check -r (Join-Path $projectRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Dependency installation failed."
}

if (-not (Test-Path (Join-Path $projectRoot ".env"))) {
    Copy-Item (Join-Path $projectRoot ".env.example") (Join-Path $projectRoot ".env")
    Write-Host "Created .env. Fill in BOT_TOKEN, then run this script again." -ForegroundColor Yellow
    exit 0
}

Write-Host "Starting bot..." -ForegroundColor Green
& $pythonPath (Join-Path $projectRoot "main.py")
