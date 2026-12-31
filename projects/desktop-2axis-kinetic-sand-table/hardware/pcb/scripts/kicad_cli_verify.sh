#!/usr/bin/env bash
# Run official KiCad 8/9 CLI ERC, DRC, and Gerber/Drill export on a host with KiCad installed.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HW_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
KICAD_DIR="${HW_DIR}/kicad"
OUT_DIR="${HW_DIR}/fab/kicad_cli_out"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found. Install KiCad 8 or KiCad 9 to run official CLI sign-off." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}/gerbers"
echo "==> Running KiCad Schematic ERC..."
kicad-cli sch erc --exit-code-violations --format json -o "${OUT_DIR}/erc.json" "${KICAD_DIR}/zensand_mini.kicad_sch"

echo "==> Running KiCad PCB DRC..."
kicad-cli pcb drc --exit-code-violations --format json -o "${OUT_DIR}/drc.json" "${KICAD_DIR}/zensand_mini.kicad_pcb"

echo "==> Exporting Gerbers & Excellon Drill via kicad-cli..."
kicad-cli pcb export gerbers -o "${OUT_DIR}/gerbers/" \
  --layers "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts" \
  "${KICAD_DIR}/zensand_mini.kicad_pcb"

kicad-cli pcb export drill -o "${OUT_DIR}/gerbers/" \
  --format excellon --drill-origin absolute --excellon-units mm \
  "${KICAD_DIR}/zensand_mini.kicad_pcb"

echo "==> Done. Artifacts written to ${OUT_DIR}"
