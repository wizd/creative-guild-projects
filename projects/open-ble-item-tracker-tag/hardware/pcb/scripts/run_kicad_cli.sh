#!/usr/bin/env bash
set -euo pipefail

# Official KiCad 8/9 CLI sign-off & manufacturing export script.
# Run this locally on any workstation with KiCad 8 or 9 installed.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HW_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
KICAD_DIR="${HW_DIR}/kicad"
OUT_DIR="${HW_DIR}/production/kicad-cli-out"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found in PATH. Install KiCad 8/9 locally to run official ERC/DRC." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}/gerbers"

echo "==> Running KiCad Schematic ERC..."
kicad-cli sch erc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/erc-official.json" \
  "${KICAD_DIR}/findtag-ble.kicad_sch"

echo "==> Running KiCad PCB DRC..."
kicad-cli pcb drc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/drc-official.json" \
  "${KICAD_DIR}/findtag-ble.kicad_pcb"

echo "==> Exporting Official Gerbers & Drill Files..."
kicad-cli pcb export gerbers \
  -o "${OUT_DIR}/gerbers/" \
  --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts" \
  "${KICAD_DIR}/findtag-ble.kicad_pcb"

kicad-cli pcb export drill \
  -o "${OUT_DIR}/gerbers/" \
  --format excellon \
  --drill-origin absolute \
  --excellon-units mm \
  "${KICAD_DIR}/findtag-ble.kicad_pcb"

echo "==> Official KiCad CLI ERC/DRC & Gerber export completed cleanly in ${OUT_DIR}"
