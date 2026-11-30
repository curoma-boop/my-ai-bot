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
}

if (-not (Get-Process -Name "ollama" -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath $ollamaPath
    Start-Sleep -Seconds 2
}

Write-Host "Installing dependencies..." -ForegroundColor Cyan
& $pythonPath -m pip install --disable-pip-version-check -r (Join-Path $projectRoot "requirements.txt")

if (-not (Test-Path (Join-Path $projectRoot ".env"))) {
    Copy-Item (Join-Path $projectRoot ".env.example") (Join-Path $projectRoot ".env")
    Write-Host "Created .env. Fill in BOT_TOKEN and OPENAI_API_KEY, then run this script again." -ForegroundColor Yellow
    exit 0
}

Write-Host "Starting bot..." -ForegroundColor Green
& $pythonPath (Join-Path $projectRoot "main.py")
