#!/usr/bin/env bash
# 从 scripts/parts.py 重新生成整套硬件文件。需要 KiCad 9（kicad-cli 与带 pcbnew 的 python3）和 g++。
#   ./build.sh        全流程（布线约 7 分钟）
#   ./build.sh fab    只检查现有 PCB 并重新导出生产文件（手工改过板子后用这个）
set -euo pipefail
cd "$(dirname "$0")"
: "${KICAD9_SYMBOL_DIR:=/usr/share/kicad/symbols}" "${KICAD9_FOOTPRINT_DIR:=/usr/share/kicad/footprints}"
export KICAD9_SYMBOL_DIR KICAD9_FOOTPRINT_DIR
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if [ "${1:-}" != fab ]; then
  python3 scripts/gen_sch.py .
  kicad-cli sch export netlist -o "$tmp/netlist" kicad/led-badge.kicad_sch
  g++ -O3 -std=c++17 scripts/router.cpp -o "$tmp/router"
  python3 scripts/gen_pcb.py place . "$tmp/netlist" "$tmp/in"
  "$tmp/router" "$tmp/in" "$tmp/out"
  python3 scripts/gen_pcb.py finish . "$tmp/out"
fi
kicad-cli sch erc --severity-all --exit-code-violations -o "$tmp/erc.rpt" kicad/led-badge.kicad_sch
kicad-cli pcb drc --severity-error --exit-code-violations --schematic-parity -o "$tmp/drc.rpt" kicad/led-badge.kicad_pcb || { cat "$tmp/drc.rpt"; exit 1; }
python3 scripts/export_fab.py .
