#!/usr/bin/env bash
set -euo pipefail

# Native KiCad 8/9 CLI verification & Gerber re-export helper.
# Run this on any workstation or EDA container with kicad-cli >= 8.0 installed.

if ! command -v kicad-cli >/dev/null 2>&1; then
  echo "ERROR: kicad-cli not found in PATH. Install KiCad 8/9 to run native ERC/DRC." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HW_DIR="$(cd "${SCRIPT_DIR}/../kicad" && pwd)"

for board in "mainboard:sleephalo_main:F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
             "led_ring:sleephalo_led_ring:F.Cu,F.Paste,F.Silkscreen,F.Mask,Edge.Cuts"; do
  IFS=":" read -r dir name layers <<< "${board}"
  bdir="${HW_DIR}/${dir}"
  echo "=== Running native kicad-cli checks for ${name} ==="
  kicad-cli sch erc \
    --severity-all \
    --exit-code-violations \
    --format json \
    -o "${bdir}/reports/kicad_cli_erc.json" \
    "${bdir}/${name}.kicad_sch"

  kicad-cli pcb drc \
    --severity-all \
    --exit-code-violations \
    --format json \
    -o "${bdir}/reports/kicad_cli_drc.json" \
    "${bdir}/${name}.kicad_pcb"

  kicad-cli pcb export gerbers \
    --layers "${layers}" \
    -o "${bdir}/gerbers/" \
    "${bdir}/${name}.kicad_pcb"

  kicad-cli pcb export drill \
    --format excellon \
    -o "${bdir}/gerbers/" \
    "${bdir}/${name}.kicad_pcb"
done

echo "All native KiCad CLI ERC/DRC checks passed with 0 errors."
