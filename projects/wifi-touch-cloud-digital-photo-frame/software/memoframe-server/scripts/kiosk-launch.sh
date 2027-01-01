#!/usr/bin/env bash
set -euo pipefail

# Launch MemoFrame WiFi fullscreen Kiosk UI on a 7-inch 1024x600 Raspberry Pi display.
KIOSK_URL="${KIOSK_URL:-http://127.0.0.1:3000/kiosk}"
CHROMIUM_BIN="${CHROMIUM_BIN:-chromium-browser}"

if ! command -v "${CHROMIUM_BIN}" >/dev/null 2>&1; then
  CHROMIUM_BIN="chromium"
fi

exec "${CHROMIUM_BIN}" \
  --kiosk \
  --noerrdialogs \
  --disable-infobars \
  --disable-session-crashed-bubble \
  --autoplay-policy=no-user-gesture-required \
  --check-for-update-interval=31536000 \
  --overscroll-history-navigation=0 \
  "${KIOSK_URL}"
