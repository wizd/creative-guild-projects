#!/usr/bin/env bash
set -euo pipefail

# Official KiCad 8/9 CLI verification & Gerber re-export script
# Run on any workstation or CI runner with kicad-cli >= 8.0 installed.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PCB_DIR="${SCRIPT_DIR}/../airgauge_pcb"
OUT_DIR="${PCB_DIR}/kicad_cli_reports"

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found in PATH. Install KiCad 8 or 9 to run official CLI ERC/DRC." >&2
  echo "Fallback: running automated Python geometry/connectivity/clearance verifier..." >&2
  python3 "${SCRIPT_DIR}/verify_hardware.py"
  exit 1
fi

mkdir -p "${OUT_DIR}"
echo "Running KiCad CLI ERC..."
kicad-cli sch erc --severity-all --exit-code-violations \
  -o "${OUT_DIR}/erc_report.rpt" \
  "${PCB_DIR}/airgauge_tire.kicad_sch"

echo "Running KiCad CLI DRC..."
kicad-cli pcb drc --severity-all --exit-code-violations \
  -o "${OUT_DIR}/drc_report.rpt" \
  "${PCB_DIR}/airgauge_tire.kicad_pcb"

echo "Exporting Gerbers & Excellon Drills via KiCad CLI..."
kicad-cli pcb export gerbers \
  --output "${OUT_DIR}/gerbers/" \
  --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts" \
  --use-drill-file-origin \
  "${PCB_DIR}/airgauge_tire.kicad_pcb"

kicad-cli pcb export drill \
  --output "${OUT_DIR}/gerbers/" \
  --format excellon --drill-origin plot --excellon-units mm \
  "${PCB_DIR}/airgauge_tire.kicad_pcb"

echo "KiCad CLI ERC/DRC & Gerber export completed with 0 violations."
