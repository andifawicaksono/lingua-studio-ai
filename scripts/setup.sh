#!/usr/bin/env bash
# setup.sh — Bootstrap Lingua Studio AI development environment (macOS / Linux)
# Usage: bash scripts/setup.sh
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

info()    { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*" >&2; }
section() { echo -e "\n${BLUE}══ $* ══${NC}"; }

require() {
    command -v "$1" &>/dev/null || {
        error "Required tool not found: $1"
        echo "       Install guide: $2"
        exit 1
    }
}

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

section "Prerequisites"
require python3  "https://www.python.org/downloads/"
require node     "https://nodejs.org/"
require npm      "https://nodejs.org/"
require cargo    "https://rustup.rs/"
require rustc    "https://rustup.rs/"

PYTHON_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
NODE_VER=$(node --version | tr -d 'v')
info "Python $PYTHON_VER detected"
info "Node.js $NODE_VER detected"

# Minimum version checks
if python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    info "Python 3.10+ requirement met"
else
    error "Python 3.10 or higher is required (found $PYTHON_VER)"
    exit 1
fi

section "Optional Tools"

# FFmpeg
if command -v ffmpeg &>/dev/null; then
    info "FFmpeg found: $(ffmpeg -version 2>&1 | head -1 | cut -d' ' -f1-3)"
else
    warn "FFmpeg not found — video processing will be unavailable"
    warn "  macOS:  brew install ffmpeg"
    warn "  Ubuntu: sudo apt install ffmpeg"
    warn "  Arch:   sudo pacman -S ffmpeg"
fi

# yt-dlp
if command -v yt-dlp &>/dev/null; then
    info "yt-dlp found: $(yt-dlp --version)"
else
    warn "yt-dlp not found — YouTube downloads will be unavailable"
    warn "  Install: pip3 install yt-dlp"
    warn "     or:   brew install yt-dlp"
fi

section "Python Backend"
cd "$BACKEND_DIR"

if [ ! -d ".venv" ]; then
    info "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install --upgrade pip --quiet
info "Installing Python dependencies..."
pip install -r requirements.txt --quiet
info "Python dependencies installed"

section "Frontend"
cd "$FRONTEND_DIR"
info "Installing Node dependencies..."
npm install --silent
info "Frontend dependencies installed"

section "Tauri CLI"
if cargo tauri --version &>/dev/null 2>&1; then
    info "Tauri CLI found: $(cargo tauri --version 2>&1)"
else
    info "Installing Tauri CLI..."
    cargo install tauri-cli --version "^2.0" --quiet
    info "Tauri CLI installed"
fi

section "Done"
echo ""
info "Setup complete! To start development:"
echo ""
echo "  Terminal 1 (backend):"
echo "    cd backend && source .venv/bin/activate && python run.py"
echo ""
echo "  Terminal 2 (frontend):"
echo "    cd frontend && npm run dev"
echo ""
echo "  Terminal 3 (Tauri desktop):"
echo "    cargo tauri dev"
echo ""
echo "  Or all at once with concurrently (npm i -g concurrently):"
echo "    concurrently \"cd backend && .venv/bin/python run.py\" \"cd frontend && npm run dev\" \"cargo tauri dev\""
echo ""
warn "Configure an AI provider in Settings → AI Provider after first launch."
