#!/usr/bin/env bash
set -euo pipefail

# Native KiCad 8/9 ERC, DRC & Gerber verification script
# Run this on any workstation with KiCad 8+ (`kicad-cli`) installed.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_DIR="${SCRIPT_DIR}/fabrication/kicad-cli-verify"
mkdir -p "${OUT_DIR}"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found on PATH. Install KiCad 8 or KiCad 9 first." >&2
  exit 2
fi

echo "[1/4] Running KiCad Schematic ERC..."
kicad-cli sch erc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/erc.json" \
  "${SCRIPT_DIR}/quadmic-usb.kicad_sch"

echo "[2/4] Running KiCad PCB DRC..."
kicad-cli pcb drc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/drc.json" \
  "${SCRIPT_DIR}/quadmic-usb.kicad_pcb"

echo "[3/4] Exporting Gerbers & Excellon Drills..."
kicad-cli pcb export gerbers \
  --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \
  --output "${OUT_DIR}/gerbers/" \
  "${SCRIPT_DIR}/quadmic-usb.kicad_pcb"

kicad-cli pcb export drill \
  --format excellon \
  --excellon-units mm \
  --generate-map \
  --output "${OUT_DIR}/gerbers/" \
  "${SCRIPT_DIR}/quadmic-usb.kicad_pcb"

echo "[4/4] Done — reports and native Gerbers written to ${OUT_DIR}"
