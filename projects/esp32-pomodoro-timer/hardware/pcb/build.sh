#!/usr/bin/env bash
# Regenerate every hardware artefact from scripts/. Needs KiCad 7 (kicad-cli + its python).
# ERC/DRC use KiCad 8's kicad-cli when KICAD8_CLI is set, because KiCad 7 has no CLI checks.
set -euo pipefail
cd "$(dirname "$0")"
KICAD_CLI=${KICAD_CLI:-kicad-cli}
KICAD_PYTHON=${KICAD_PYTHON:-python3}
KICAD_SHARE=${KICAD_SHARE:-/usr/share/kicad}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

python3 scripts/gen_sch.py "$KICAD_SHARE/symbols"
$KICAD_CLI sch export netlist -o "$TMP/pomodoro.net" pomodoro.kicad_sch
python3 scripts/check_netlist.py "$TMP/pomodoro.net"

$KICAD_PYTHON scripts/gen_pcb.py place "$TMP/pomodoro.net" "$KICAD_SHARE/footprints"
if [ -n "${FREEROUTING:-}" ]; then # reroute; otherwise reuse the committed session
    $KICAD_PYTHON scripts/gen_pcb.py dsn
    $FREEROUTING -de pomodoro.dsn -do scripts/pomodoro.ses -mp 80
    rm pomodoro.dsn
fi
$KICAD_PYTHON scripts/gen_pcb.py finish scripts/pomodoro.ses

if [ -n "${KICAD8_CLI:-}" ]; then
    $KICAD8_CLI sch erc --severity-all --exit-code-violations -o reports/erc.rpt pomodoro.kicad_sch
    $KICAD8_CLI pcb drc --severity-all --schematic-parity -o reports/drc.rpt pomodoro.kicad_pcb
    $KICAD8_CLI pcb drc --severity-error --schematic-parity --exit-code-violations -o "$TMP/drc.rpt" pomodoro.kicad_pcb
fi

mkdir -p "$TMP/gerber"
$KICAD_CLI pcb export gerbers -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --no-x2 --use-drill-file-origin -o "$TMP/gerber/" pomodoro.kicad_pcb
$KICAD_CLI pcb export drill --format excellon --drill-origin plot --excellon-separate-th -o "$TMP/gerber/" pomodoro.kicad_pcb
rm -f "$TMP"/gerber/*.gbrjob Gerber.zip
python3 - "$TMP/gerber" <<'PY'
import sys, zipfile
from pathlib import Path
with zipfile.ZipFile("Gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(Path(sys.argv[1]).iterdir()):
        z.write(f, f.name)
        print("  ", f.name)
PY
$KICAD_PYTHON scripts/export_fab.py
$KICAD_CLI sch export pdf -o schematic.pdf pomodoro.kicad_sch
rm -f pomodoro.kicad_prl fp-info-cache
