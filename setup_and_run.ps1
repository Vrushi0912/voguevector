# ============================================================
#  ANTIGRAVITY MASTER SETUP - Full Auto-Install & Launch
#  Handles: Python, Node.js, Docker Desktop, MongoDB, Redis,
#           FastAPI Backend, Next.js Frontend, Celery Worker
# ============================================================
#  Run as Administrator for best results.
#  Right-click this file -> "Run with PowerShell"
# ============================================================

param(
    [switch]$SkipInstalls,
    [switch]$ResetDB
)

$ErrorActionPreference = "Continue"
$Host.UI.RawUI.WindowTitle = "ANTIGRAVITY Master Setup"

# -- Colours --------------------------------------------------
function Write-Header  { param($m) Write-Host "`n$('='*60)`n  $m`n$('='*60)" -ForegroundColor Cyan }
function Write-Step    { param($m) Write-Host "  >> $m" -ForegroundColor Yellow }
function Write-Success { param($m) Write-Host "  OK  $m" -ForegroundColor Green }
function Write-Warn    { param($m) Write-Host "  !!  $m" -ForegroundColor Magenta }
function Write-Fail    { param($m) Write-Host "  XX  $m" -ForegroundColor Red }

# -- Admin check -----------------------------------------------
function Test-Admin {
    $id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    $p  = New-Object System.Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-Admin)) {
    Write-Warn "Not running as Administrator. Some installs may fail."
    Write-Warn "For best results: right-click -> Run with PowerShell as Administrator"
    Start-Sleep 3
}

# -- Winget helper ---------------------------------------------
function Install-WithWinget {
    param($id, $name)
    Write-Step "Installing $name via winget..."
    winget install --id $id --silent --accept-source-agreements --accept-package-agreements 2>&1
    if ($LASTEXITCODE -eq 0) { Write-Success "$name installed." }
    else { Write-Warn "$name winget install returned code $LASTEXITCODE (may already be installed or need reboot)." }
}

# -- Refresh PATH inside this session -------------------------
function Refresh-Path {
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" +
                [System.Environment]::GetEnvironmentVariable("Path","User")
}

# ==============================================================
Write-Header "STEP 1 - Winget (Windows Package Manager)"
# ==============================================================
if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Step "Winget not found. Installing App Installer from Microsoft Store..."
    Start-Process "ms-windows-store://pdp/?productid=9NBLGGH4NNS1" -Wait
    Write-Warn "Please install 'App Installer' from the Store window that opened, then re-run this script."
    exit 1
} else {
    Write-Success "Winget is available."
}

# ==============================================================
Write-Header "STEP 2 - Python"
# ==============================================================
$python = Get-Command py -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command python -ErrorAction SilentlyContinue
}

if (-not $python) {
    Install-WithWinget "Python.Python.3.11" "Python 3.11"
    Refresh-Path
} else {
    $pyVer = & python --version 2>&1
    Write-Success "Python already installed: $pyVer"
}

# ==============================================================
Write-Header "STEP 3 - Node.js"
# ==============================================================
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Install-WithWinget "OpenJS.NodeJS.LTS" "Node.js LTS"
    Refresh-Path
} else {
    $nodeVer = & node --version 2>&1
    Write-Success "Node.js already installed: $nodeVer"
}

# ==============================================================
Write-Header "STEP 4 - Docker Desktop"
# ==============================================================
$dockerInstalled = Get-Command docker -ErrorAction SilentlyContinue

if (-not $dockerInstalled) {
    Write-Step "Docker Desktop not found. Downloading installer (~600 MB)..."
    $dockerUrl      = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
    $dockerInstaller = "$env:TEMP\DockerDesktopInstaller.exe"

    try {
        $wc = New-Object System.Net.WebClient
        $wc.DownloadFile($dockerUrl, $dockerInstaller)
        Write-Success "Download complete."
    } catch {
        Write-Fail "Download failed: $_"
        Write-Warn "Please download Docker Desktop manually from https://www.docker.com/products/docker-desktop/"
        Write-Warn "Then re-run this script."
        exit 1
    }

    Write-Step "Running Docker Desktop installer (this may take several minutes)..."
    Start-Process -FilePath $dockerInstaller -ArgumentList "install --quiet" -Wait
    Write-Success "Docker Desktop installed."
    Refresh-Path

    Write-Warn "Docker Desktop needs to START before containers can run."
    Write-Warn "Launching Docker Desktop now..."
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe" -ErrorAction SilentlyContinue
    Write-Step "Waiting 45 seconds for Docker engine to initialise..."
    Start-Sleep 45
} else {
    Write-Success "Docker is already installed."
}

# -- Wait for Docker daemon ------------------------------------
Write-Step "Checking Docker daemon is responsive..."
$dockerReady = $false
for ($i = 1; $i -le 12; $i++) {
    $result = & docker info 2>&1
    if ($LASTEXITCODE -eq 0) { $dockerReady = $true; break }
    Write-Warn "Docker not ready yet (attempt $i/12). Waiting 10s..."
    # Try to launch Docker Desktop if it isn't running
    if ($i -eq 2) {
        Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe" -ErrorAction SilentlyContinue
    }
    Start-Sleep 10
}

if (-not $dockerReady) {
    Write-Fail "Docker daemon did not respond after ~2 minutes."
    Write-Warn "Please open Docker Desktop manually, wait for it to say 'Engine running', then re-run this script."
    exit 1
}
Write-Success "Docker daemon is running."

# ==============================================================
Write-Header "STEP 5 - MongoDB and Redis containers"
# ==============================================================
# Use Docker Compose natively as configured in VogueVector
Write-Step "Starting infrastructure via docker compose..."
docker compose up -d mongo redis
Start-Sleep 5

# ==============================================================
Write-Header "STEP 6 - Python backend dependencies"
# ==============================================================
$backendDir = Join-Path $PSScriptRoot "backend"
if (Test-Path $backendDir) {
    Set-Location $backendDir
    
    Write-Step "Creating virtual environment..."
    python -m venv venv
    
    # Extract path for activation inside the new powershell window
    $venvScript = ".\venv\Scripts\Activate.ps1"
    
    # We install directly into the venv here
    Write-Step "Installing Python packages into venv..."
    & .\venv\Scripts\python.exe -m pip install --upgrade pip --quiet
    & .\venv\Scripts\python.exe -m pip install -r requirements.txt --quiet
    
    Write-Step "Installing Playwright browsers..."
    & .\venv\Scripts\playwright.exe install chromium

    Write-Success "Backend dependencies fully installed."
    Set-Location $PSScriptRoot
}

# ==============================================================
Write-Header "STEP 7 - Node / Next.js frontend dependencies"
# ==============================================================
$frontendDir = Join-Path $PSScriptRoot "frontend"

if (Test-Path (Join-Path $frontendDir "package.json")) {
    Set-Location $frontendDir
    Write-Step "Running npm install..."
    npm install --legacy-peer-deps 2>&1 | Select-Object -Last 10
    Write-Success "Node packages installed."
    Set-Location $PSScriptRoot
}

# ==============================================================
Write-Header "STEP 8 - Environment files"
# ==============================================================

# Backend .env
$backendEnv = Join-Path $backendDir ".env"
if (-not (Test-Path $backendEnv)) {
    Write-Step "Creating backend/.env ..."
    @"
PROJECT_NAME="VogueVector"
MONGODB_URL="mongodb://localhost:27017"
DATABASE_NAME="voguevector_db"
REDIS_URL="redis://localhost:6379/0"
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
JWT_SECRET_KEY="super_secret_dev_key_here_override_in_prod"
DEBUG=true
"@ | Set-Content $backendEnv
    Write-Success "backend/.env created."
} else {
    Write-Success "backend/.env already exists."
}

# Frontend .env.local
$frontendEnvLocal = Join-Path $frontendDir ".env.local"
if (-not (Test-Path $frontendEnvLocal)) {
    Write-Step "Creating frontend/.env.local ..."
    @"
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
"@ | Set-Content $frontendEnvLocal
    Write-Success ".env.local created."
} else {
    Write-Success ".env.local already exists."
}

# ==============================================================
Write-Header "STEP 9 - Launching all services"
# ==============================================================

# -- FastAPI backend -------------------------------------------
Write-Step "Launching FastAPI backend on http://localhost:8000 ..."
$backendCmd = "cd `"$backendDir`"; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCmd `
    -WindowStyle Normal

Start-Sleep 3

# -- Celery worker ---------------------------------------------
Write-Step "Launching Celery worker ..."
$celeryCmd = "cd `"$backendDir`"; .\venv\Scripts\Activate.ps1; celery -A app.workers.celery_worker worker --loglevel=info --pool=solo"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $celeryCmd `
    -WindowStyle Normal

Start-Sleep 2

# -- Next.js frontend ------------------------------------------
Write-Step "Launching Next.js frontend on http://localhost:3000 ..."
$frontendCmd = "cd `"$frontendDir`"; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendCmd `
    -WindowStyle Normal

# ==============================================================
Write-Header "ALL SERVICES LAUNCHED"
# ==============================================================
Write-Host ""
Write-Host "   Service       URL" -ForegroundColor White
Write-Host "   ---------------------------------------------" -ForegroundColor DarkGray
Write-Host "   Frontend    -> http://localhost:3000" -ForegroundColor Green
Write-Host "   Backend     -> http://localhost:8000" -ForegroundColor Green
Write-Host "   API Docs    -> http://localhost:8000/docs" -ForegroundColor Green
Write-Host "   MongoDB     -> localhost:27017" -ForegroundColor Green
Write-Host "   Redis       -> localhost:6379" -ForegroundColor Green
Write-Host ""
Write-Host "   Three PowerShell windows have opened for the backend, celery, and frontend." -ForegroundColor Cyan
Write-Host "   Watch them for errors. This window can be closed." -ForegroundColor Cyan
Write-Host ""

# Open browser after short delay
Start-Sleep 5
Start-Process "http://localhost:3000"
