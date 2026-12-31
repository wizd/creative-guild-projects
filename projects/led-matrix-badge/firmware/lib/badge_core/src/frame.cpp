#include "frame.h"

namespace badge {

RGB hue(uint8_t h, uint8_t v) {
  uint8_t seg = h / 43, f = (h - seg * 43) * 6;
  uint8_t up = v * f / 255, dn = v - up;
  switch (seg) {
    case 0: return {v, up, 0};
    case 1: return {dn, v, 0};
    case 2: return {0, v, up};
    case 3: return {0, dn, v};
    case 4: return {up, 0, v};
    default: return {v, 0, dn};
  }
}

uint8_t brightnessScale(int level) {
  static const uint8_t s[BRIGHTNESS_LEVELS] = {8, 20, 45, 90, 160};
  if (level < 1) level = 1;
  if (level > BRIGHTNESS_LEVELS) level = BRIGHTNESS_LEVELS;
  return s[level - 1];
}

static uint32_t channelSum(const Frame &f) {
  uint32_t sum = 0;
  for (const RGB &p : f.px) sum += p.r + p.g + p.b;
  return sum;
}

constexpr int IDLE_UA = PIXELS * 600;

int estimateMa(const Frame &f, uint8_t scale) {
  // sum/255 × 12 mA × scale/255
  uint64_t ua = (uint64_t)channelSum(f) * 12000 * scale / (255 * 255);
  return (ua + IDLE_UA) / 1000;
}

uint8_t limitScale(const Frame &f, uint8_t scale, int limitMa) {
  uint32_t sum = channelSum(f);
  int64_t budget = (int64_t)limitMa * 1000 - IDLE_UA;
  if (sum == 0) return scale;
  if (budget <= 0) return 0;
  uint64_t max = (uint64_t)budget * 255 * 255 / ((uint64_t)sum * 12000);
  return max < scale ? max : scale;
}

void encodeWs2812(const Frame &f, uint8_t scale, uint8_t *out) {
  for (int i = 0; i < PIXELS; i++) {
    const RGB &p = f.px[chainToPixel(i)];
    for (uint8_t c : {p.g, p.r, p.b}) {
      uint8_t v = c * scale / 255;
      for (int bit = 7; bit > 0; bit -= 2)
        *out++ = (v >> bit & 1 ? 0xC0 : 0x80) | (v >> (bit - 1) & 1 ? 0x0C : 0x08);
    }
  }
}

}  // namespace badge
