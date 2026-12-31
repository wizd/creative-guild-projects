#include "power.h"

#include <math.h>

namespace badge {

void IdleDimmer::accel(float x, float y, float z, uint32_t ms) {
  if (!primed) {
    bx = x, by = y, bz = z;
    primed = true;
    last = ms;
    return;
  }
  float dx = x - bx, dy = y - by, dz = z - bz;
  if (sqrtf(dx * dx + dy * dy + dz * dz) > THRESHOLD_G) last = ms;
  constexpr float K = 0.1f;
  bx += K * dx, by += K * dy, bz += K * dz;
}

Button::Event Button::update(bool pressed, uint32_t ms) {
  if (!primed) {
    primed = true;
    raw = stable = fired = pressed;
    changed = ms;
  }
  if (pressed != raw) {
    raw = pressed;
    changed = ms;
  }
  if (raw != stable && ms - changed >= DEBOUNCE_MS) {
    stable = raw;
    if (stable) {
      since = ms;
      fired = false;
    } else if (!fired) {
      return SHORT;
    }
  }
  if (stable && !fired && ms - since >= LONG_MS) {
    fired = true;
    return LONG;
  }
  return NONE;
}

}  // namespace badge
