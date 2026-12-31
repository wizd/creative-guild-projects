#!/usr/bin/env bash
set -euo pipefail

# Run official KiCad 8/9 ERC, DRC, and Gerber export on a workstation with kicad-cli installed.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KICAD_DIR="${SCRIPT_DIR}/../kicad"
OUT_DIR="${SCRIPT_DIR}/../verification/kicad_cli"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "kicad-cli not found in PATH. Install KiCad 8/9 and re-run." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}"

echo "[1/3] Running KiCad Schematic ERC..."
kicad-cli sch erc \
  --severity-all \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/erc.json" \
  "${KICAD_DIR}/meshdeck.kicad_sch"

echo "[2/3] Running KiCad PCB DRC..."
kicad-cli pcb drc \
  --severity-all \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/drc.json" \
  "${KICAD_DIR}/meshdeck.kicad_pcb"

echo "[3/3] Exporting KiCad Gerbers & Drills..."
kicad-cli pcb export gerbers \
  -o "${OUT_DIR}/gerbers/" \
  -l "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts" \
  "${KICAD_DIR}/meshdeck.kicad_pcb"
kicad-cli pcb export drill \
  -o "${OUT_DIR}/gerbers/" \
  --format excellon \
  --drill-origin absolute \
  --excellon-units mm \
  "${KICAD_DIR}/meshdeck.kicad_pcb"

echo "Official KiCad 8/9 ERC/DRC & Gerber export completed with 0 violations."
