#!/usr/bin/env bash
set -euo pipefail

TARGET="esp32"
FLASH_PORT=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:-esp32}"
      shift 2
      ;;
    --port)
      FLASH_PORT="${2:-}"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $0 [--target esp32|esp32s3] [--port /dev/ttyUSB0]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
  esac
done

if ! command -v idf.py >/dev/null 2>&1; then
  echo "Error: idf.py not found. Please source ESP-IDF 5.x export.sh first." >&2
  exit 1
fi

if [[ "$TARGET" != "esp32" && "$TARGET" != "esp32s3" ]]; then
  echo "Error: unsupported target '$TARGET' (expected esp32 or esp32s3)" >&2
  exit 1
fi

if [[ "$TARGET" == "esp32s3" ]]; then
  export SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.defaults.esp32s3"
fi

idf.py set-target "$TARGET"
idf.py build

if [[ -n "$FLASH_PORT" ]]; then
  idf.py -p "$FLASH_PORT" flash monitor
fi
