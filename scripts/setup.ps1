# setup.ps1 — Bootstrap Lingua Studio AI development environment (Windows)
# Usage: .\scripts\setup.ps1
# Run from project root with: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
#Requires -Version 5.1

# No Set-StrictMode — native commands writing to stderr trigger false errors under Latest/3
# ErrorActionPreference is kept Continue so optional-tool probes don't abort the script
$ErrorActionPreference = "Continue"

function Write-Info    { param($msg) Write-Host "[INFO]  $msg" -ForegroundColor Green }
function Write-Warn    { param($msg) Write-Host "[WARN]  $msg" -ForegroundColor Yellow }
function Write-Err     { param($msg) Write-Host "[ERROR] $msg" -ForegroundColor Red }
function Write-Section { param($msg) Write-Host "`n══ $msg ══" -ForegroundColor Cyan }

function Require-Command {
    param([string]$Name, [string]$InstallHint)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        Write-Err "Required tool not found: $Name"
        if ($InstallHint) { Write-Host "       Install: $InstallHint" }
        exit 1
    }
}

function Get-ToolVersion {
    param([string]$Exe, [string]$Arg = "--version")
    try {
        $out = & $Exe $Arg 2>&1 | Select-Object -First 1
        return [string]$out
    } catch {
        return "found"
    }
}

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir  = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"

Write-Section "Prerequisites"
Require-Command python "https://www.python.org/downloads/"
Require-Command node   "https://nodejs.org/"
Require-Command npm    "https://nodejs.org/"

$pyVerRaw = & python --version 2>&1 | Select-Object -First 1
$pyVer    = ([string]$pyVerRaw).Trim().Split(" ") | Select-Object -Last 1
$nodeVer  = (& node --version 2>&1 | Select-Object -First 1).ToString().TrimStart("v")
Write-Info "Python $pyVer detected"
Write-Info "Node.js $nodeVer detected"

$pyParts = $pyVer.Split(".")
if ([int]$pyParts[0] -lt 3 -or ([int]$pyParts[0] -eq 3 -and [int]$pyParts[1] -lt 10)) {
    Write-Err "Python 3.10 or higher is required (found $pyVer)"
    exit 1
}
Write-Info "Python 3.10+ requirement met"

# Rust — optional, only needed for cargo tauri dev / tauri build
$rustAvailable = $false
if (Get-Command cargo -ErrorAction SilentlyContinue) {
    $rustAvailable = $true
    Write-Info "Rust/Cargo found: $(Get-ToolVersion cargo '--version')"
} else {
    Write-Warn "Rust/Cargo not found — Tauri desktop build will be unavailable"
    Write-Warn "  Install from: https://rustup.rs/"
    Write-Warn "  Backend + frontend dev work without Rust."
}

Write-Section "Optional Tools"

# FFmpeg
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) {
    Write-Info "FFmpeg found: $(Get-ToolVersion ffmpeg '-version')"
} else {
    Write-Warn "FFmpeg not found — video processing will be unavailable"
    Write-Warn "  Install via winget: winget install Gyan.FFmpeg"
    Write-Warn "  Or download from:   https://ffmpeg.org/download.html"
}

# yt-dlp
if (Get-Command yt-dlp -ErrorAction SilentlyContinue) {
    Write-Info "yt-dlp found: $(Get-ToolVersion yt-dlp '--version')"
} else {
    Write-Warn "yt-dlp not found — YouTube downloads will be unavailable"
    Write-Warn "  Install: pip install yt-dlp"
    Write-Warn "  Or:      winget install yt-dlp"
}

Write-Section "Python Backend"
Push-Location $BackendDir

if (-not (Test-Path ".venv")) {
    Write-Info "Creating virtual environment..."
    & python -m venv .venv
    if (-not $?) { Write-Err "Failed to create virtual environment"; exit 1 }
}

Write-Info "Activating virtual environment..."
& ".venv\Scripts\Activate.ps1"

Write-Info "Upgrading pip..."
& pip install --upgrade pip --quiet

Write-Info "Installing Python dependencies..."
& pip install -r requirements.txt --quiet
if (-not $?) { Write-Err "pip install failed"; Pop-Location; exit 1 }
Write-Info "Python dependencies installed"

Pop-Location

Write-Section "Frontend"
Push-Location $FrontendDir
Write-Info "Installing Node dependencies..."
& npm install --silent
if (-not $?) { Write-Err "npm install failed"; Pop-Location; exit 1 }
Write-Info "Frontend dependencies installed"
Pop-Location

Write-Section "Tauri CLI"
if ($rustAvailable) {
    $tauriVer = Get-ToolVersion "cargo" "tauri --version"
    if ($tauriVer -notmatch "error|not found") {
        Write-Info "Tauri CLI found: $tauriVer"
    } else {
        Write-Info "Installing Tauri CLI (this may take a few minutes)..."
        & cargo install tauri-cli --version "^2.0" --quiet
        Write-Info "Tauri CLI installed"
    }
} else {
    Write-Warn "Skipping Tauri CLI — Rust not installed"
}

Write-Section "Done"
Write-Host ""
Write-Info "Setup complete! To start development:"
Write-Host ""
Write-Host "  Terminal 1 (backend):"
Write-Host "    cd backend; .venv\Scripts\Activate.ps1; python run.py"
Write-Host ""
Write-Host "  Terminal 2 (frontend):"
Write-Host "    cd frontend; npm run dev"
Write-Host ""
Write-Host "  Terminal 3 (Tauri desktop — requires Rust):"
Write-Host "    cargo tauri dev"
Write-Host ""
Write-Warn "Configure an AI provider in Settings -> AI Provider after first launch."
Write-Host ""
Write-Host "  Data location: $env:APPDATA\lingua-studio\" -ForegroundColor DarkGray
