#include "protocol.h"

namespace badge {

uint8_t apply(State &s, const uint8_t *d, size_t n) {
  if (n < 2) return REJECTED;
  const uint8_t *a = d + 1;
  size_t len = n - 1;
  switch (d[0]) {
    case CMD_MODE:
      if (len != 1 || a[0] >= MODE_COUNT) return REJECTED;
      s.mode = (Mode)a[0];
      return OK | CHANGED;
    case CMD_BRIGHTNESS:
      if (len != 1 || a[0] < 1 || a[0] > BRIGHTNESS_LEVELS) return REJECTED;
      s.brightness = a[0];
      return OK | CHANGED;
    case CMD_PIXELS: {
      size_t count = (len - 1) / 3;
      if (count == 0 || (len - 1) % 3 || a[0] + count > PIXELS) return REJECTED;
      for (size_t i = 0; i < count; i++) s.staging.px[a[0] + i] = {a[1 + i * 3], a[2 + i * 3], a[3 + i * 3]};
      return OK;
    }
    case CMD_SHOW:
      if (len != 1 || a[0] > 1) return REJECTED;
      s.picture = s.staging;
      s.mode = PICTURE;
      return OK | CHANGED | (a[0] ? SAVE_PICTURE : 0);
    case CMD_TEXT:
      if (len < 4 || len > 3 + TEXT_MAX) return REJECTED;
      s.text.set((const char *)a + 3, len - 3, {a[0], a[1], a[2]});
      s.mode = TEXT;
      return OK | CHANGED;
  }
  return REJECTED;
}

void encodeStatus(const State &s, const Telemetry &t, uint8_t out[STATUS_LEN]) {
  out[0] = PROTOCOL_VERSION;
  out[1] = s.mode;
  out[2] = s.brightness;
  out[3] = t.batteryPct;
  out[4] = t.batteryMv & 0xFF;
  out[5] = t.batteryMv >> 8;
  out[6] = (t.dimmed ? 1 : 0) | (t.imuOk ? 2 : 0);
}

uint8_t lipoPercent(uint16_t mv) {
  static const struct { uint16_t mv; uint8_t pct; } t[] = {
      {3300, 0}, {3600, 8}, {3700, 25}, {3780, 45}, {3870, 60}, {4000, 80}, {4150, 100}};
  if (mv <= t[0].mv) return 0;
  for (size_t i = 1; i < sizeof t / sizeof *t; i++)
    if (mv < t[i].mv)
      return t[i - 1].pct + (mv - t[i - 1].mv) * (t[i].pct - t[i - 1].pct) / (t[i].mv - t[i - 1].mv);
  return 100;
}

}  // namespace badge
