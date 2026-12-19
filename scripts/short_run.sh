#!/usr/bin/env bash
# Usage: scripts/short_run.sh <game> [minutes]   (kit unzipped at ../ds or $GGA_KIT)
set -euo pipefail
GAME=${1:?game}; MIN=${2:-0.5}; KIT=${GGA_KIT:-../ds}
export GGA_HEADLESS=1 PLAYWRIGHT_BROWSERS_PATH="$KIT/kit/browsers" OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$KIT:$PWD${GGA_SHIM:+:$PWD/tools/offline_shim}"
OUT=runs/$(date +%Y%m%d-%H%M%S)-$GAME
python3 qa/local_soak.py --agent "$PWD/agent.py" --out "$OUT" --minutes "$MIN" --games "$GAME"
echo "final frame: $OUT/$GAME/final.jpg"
