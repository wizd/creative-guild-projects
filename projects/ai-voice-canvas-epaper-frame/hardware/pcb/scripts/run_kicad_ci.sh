#!/usr/bin/env bash
set -euo pipefail

# Official KiCad 8/9 ERC, DRC, and Gerber Re-Export Script
# Run locally with KiCad 8/9 installed or via CI (kicad/kicad:8.0 container).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HW_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
KICAD_DIR="${HW_DIR}/kicad"
OUT_DIR="${HW_DIR}/fabrication/kicad-cli-out"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found. Install KiCad 8/9 or run inside kicad/kicad:8.0." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}/gerbers"

echo "==> Running KiCad Schematic ERC (voicecanvas_main)..."
kicad-cli sch erc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/erc_main.json" \
  "${KICAD_DIR}/voicecanvas_main.kicad_sch"

echo "==> Running KiCad PCB DRC (voicecanvas_main)..."
kicad-cli pcb drc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/drc_main.json" \
  "${KICAD_DIR}/voicecanvas_main.kicad_pcb"

echo "==> Exporting Gerbers and Excellon Drill..."
kicad-cli pcb export gerbers \
  --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
  -o "${OUT_DIR}/gerbers/" \
  "${KICAD_DIR}/voicecanvas_main.kicad_pcb"

kicad-cli pcb export drill \
  --format excellon \
  --excellon-units mm \
  -o "${OUT_DIR}/gerbers/" \
  "${KICAD_DIR}/voicecanvas_main.kicad_pcb"

echo "==> KiCad ERC/DRC passed with 0 errors. Outputs in ${OUT_DIR}"
