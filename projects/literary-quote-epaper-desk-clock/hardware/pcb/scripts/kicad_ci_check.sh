#!/usr/bin/env bash
set -euo pipefail

# QuoteClock Phase 2 — Local KiCad 8/9 CLI ERC, DRC & Gerber Export Check
# Run this on a workstation with KiCad 8 or 9 installed before ordering PCBs.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
KICAD_DIR="${REPO_ROOT}/hardware/kicad"
OUT_DIR="${REPO_ROOT}/hardware/production/kicad_cli_out"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found. Install KiCad 8/9 (https://www.kicad.org/) to run official CLI checks." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}/gerber"

echo "==> Running KiCad Schematic ERC..."
kicad-cli sch erc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/erc.json" \
  "${KICAD_DIR}/quoteclock.kicad_sch"

echo "==> Running KiCad PCB DRC..."
kicad-cli pcb drc \
  --severity-error \
  --exit-code-violations \
  --format json \
  -o "${OUT_DIR}/drc.json" \
  "${KICAD_DIR}/quoteclock.kicad_pcb"

echo "==> Exporting Official KiCad Gerbers & Drills..."
kicad-cli pcb export gerbers \
  --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts" \
  --output "${OUT_DIR}/gerber/" \
  "${KICAD_DIR}/quoteclock.kicad_pcb"

kicad-cli pcb export drill \
  --format excellon \
  --drill-origin absolute \
  --excellon-units mm \
  --output "${OUT_DIR}/gerber/" \
  "${KICAD_DIR}/quoteclock.kicad_pcb"

echo "ALL KICAD CLI CHECKS PASSED (0 ERC, 0 DRC)."
