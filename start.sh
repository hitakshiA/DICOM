#!/usr/bin/env bash
set -e

# ─────────────────────────────────────────────────────────────────────────────
# RadFlow — One-command startup
# Requirements: OrbStack (or Docker Desktop) running on macOS
# Usage: ./start.sh
# ─────────────────────────────────────────────────────────────────────────────

BLUE='\033[0;34m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'
BOLD='\033[1m'

info()  { echo -e "${BLUE}[RadFlow]${NC} $1"; }
ok()    { echo -e "${GREEN}[RadFlow]${NC} $1"; }
warn()  { echo -e "${YELLOW}[RadFlow]${NC} $1"; }
fail()  { echo -e "${RED}[RadFlow]${NC} $1"; exit 1; }

cd "$(dirname "$0")"

echo ""
echo -e "${BOLD}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BOLD}║          RadFlow — DICOM Inference            ║${NC}"
echo -e "${BOLD}║   Chest X-ray Pathology Detection Pipeline    ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════════════╝${NC}"
echo ""

# ── Step 1: Check Docker ────────────────────────────────────────────────────
info "Checking Docker..."
if ! command -v docker &>/dev/null; then
    fail "Docker not found. Install OrbStack: https://orbstack.dev/download"
fi

if ! docker info &>/dev/null 2>&1; then
    warn "Docker daemon not running. Trying to start OrbStack..."
    if command -v orbctl &>/dev/null; then
        orbctl start 2>/dev/null || true
        sleep 3
    fi
    if ! docker info &>/dev/null 2>&1; then
        fail "Docker daemon not running. Please start OrbStack and try again."
    fi
fi
ok "Docker is running ✓"

# ── Step 2: Download real chest X-ray images ────────────────────────────────
RAW_DIR="sample_data/raw"
mkdir -p "$RAW_DIR"

download_needed=false
for f in normal_1.png shenzhen_1.png shenzhen_abnormal.png; do
    if [ ! -f "$RAW_DIR/$f" ] || [ "$(wc -c < "$RAW_DIR/$f" 2>/dev/null)" -lt 100000 ]; then
        download_needed=true
        break
    fi
done

if [ "$download_needed" = true ]; then
    info "Downloading real chest X-ray images from NIH/NLM public datasets..."
    echo "  (de-identified clinical images — Montgomery County, MD & Shenzhen Hospital)"
    echo ""

    curl -sL --retry 3 -o "$RAW_DIR/normal_1.png" \
        "https://data.lhncbc.nlm.nih.gov/public/Tuberculosis-Chest-X-ray-Datasets/Montgomery-County-CXR-Set/MontgomerySet/CXR_png/MCUCXR_0001_0.png" &
    PID1=$!

    curl -sL --retry 3 -o "$RAW_DIR/shenzhen_1.png" \
        "https://data.lhncbc.nlm.nih.gov/public/Tuberculosis-Chest-X-ray-Datasets/Shenzhen-Hospital-CXR-Set/CXR_png/CHNCXR_0003_0.png" &
    PID2=$!

    curl -sL --retry 3 -o "$RAW_DIR/shenzhen_abnormal.png" \
        "https://data.lhncbc.nlm.nih.gov/public/Tuberculosis-Chest-X-ray-Datasets/Shenzhen-Hospital-CXR-Set/CXR_png/CHNCXR_0002_0.png" &
    PID3=$!

    wait $PID1 $PID2 $PID3

    # Verify downloads
    for f in normal_1.png shenzhen_1.png shenzhen_abnormal.png; do
        if [ ! -f "$RAW_DIR/$f" ] || [ "$(wc -c < "$RAW_DIR/$f")" -lt 100000 ]; then
            fail "Failed to download $f — check your internet connection"
        fi
    done
    ok "Downloaded 3 chest X-ray images ✓"
else
    ok "Sample images already present ✓"
fi

# ── Step 3: Build and start ─────────────────────────────────────────────────
info "Building containers (first run takes ~3-5 min for PyTorch + model weights)..."
echo ""
docker compose build --progress=plain 2>&1 | while IFS= read -r line; do
    # Show only meaningful progress lines
    if echo "$line" | grep -qE "(DONE|Built|ERROR|Step|Installing|Downloading.*torch|generate_sample)"; then
        echo "  $line"
    fi
done

info "Starting services..."
docker compose up -d

# ── Step 4: Wait for healthy backend ────────────────────────────────────────
info "Waiting for model to load..."
for i in $(seq 1 60); do
    if curl -sf http://localhost:8000/health | grep -q '"model_loaded":true' 2>/dev/null; then
        break
    fi
    sleep 2
    printf "."
done
echo ""

if ! curl -sf http://localhost:8000/health | grep -q '"model_loaded":true' 2>/dev/null; then
    warn "Backend taking longer than expected. Check: docker compose logs backend"
    exit 1
fi

# ── Step 5: Verify frontend ────────────────────────────────────────────────
sleep 2
if curl -sf http://localhost:8501 &>/dev/null; then
    FRONTEND_OK=true
else
    FRONTEND_OK=false
fi

# ── Done ────────────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}${BOLD}══════════════════════════════════════════════${NC}"
echo -e "${GREEN}${BOLD}  RadFlow is running!${NC}"
echo -e "${GREEN}${BOLD}══════════════════════════════════════════════${NC}"
echo ""
echo -e "  ${BOLD}Streamlit UI:${NC}   http://localhost:8501"
echo -e "  ${BOLD}API Docs:${NC}       http://localhost:8000/docs"
echo -e "  ${BOLD}Health Check:${NC}   http://localhost:8000/health"
echo ""
echo -e "  Click any ${BOLD}sample scan button${NC} to run real inference"
echo -e "  on clinical chest X-rays from NIH/NLM datasets."
echo ""
echo -e "  To stop:  ${YELLOW}docker compose down${NC}"
echo ""

# Auto-open browser
if [ "$FRONTEND_OK" = true ]; then
    open http://localhost:8501 2>/dev/null || true
fi
