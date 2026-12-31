#!/usr/bin/env bash
set -euo pipefail

# Build & flash SleepHalo firmware using ESP-IDF v5.2+ for ESP32-C3.
# Usage: ./scripts/build_esp_idf.sh [PORT]

if ! command -v idf.py >/dev/null 2>&1; then
  echo "ERROR: idf.py not found. Source your ESP-IDF export.sh (v5.2+) first." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FW_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${FW_DIR}"
idf.py set-target esp32c3
idf.py build

if [[ $# -ge 1 ]]; then
  idf.py -p "$1" flash monitor
fi
