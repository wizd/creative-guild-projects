#pragma once

#include <array>
#include <cstdint>
#include <vector>

namespace streamkey {

constexpr uint16_t kDisplayWidth = 480;
constexpr uint16_t kDisplayHeight = 320;
constexpr uint16_t kIconSize = 72;
constexpr float kPressedScaleMin = 0.88f;

struct TileRect {
  uint16_t x = 0;
  uint16_t y = 0;
  uint16_t w = 132;
  uint16_t h = 132;
};

struct KeyAnimState {
  float scale = 1.0f;       // 1.00 idle -> 0.88 pressed
  float glow_alpha = 0.0f;  // 0.00 idle -> 1.00 pressed highlight
  bool pressed = false;
  bool dirty = true;
};

// Maps the 6 keys (2 rows x 3 cols) onto a 3.5" 480x320 IPS viewport matching
// Phase 1 MECHANICAL_INTERFACE.json 25.0 x 24.8 mm optical window pitch
class AnimRenderer {
 public:
  AnimRenderer();

  void set_key_pressed(uint8_t key_idx, bool pressed);
  // Advance animation interpolation by dt_ms; returns bitmask of dirty keys
  uint8_t tick(uint32_t dt_ms);

  const KeyAnimState& state(uint8_t key_idx) const { return states_[key_idx]; }
  const TileRect& tile_rect(uint8_t key_idx) const { return rects_[key_idx]; }

  // Render a 72x72 RGB565 icon into a destination tile buffer with current shrink scale & glow border
  void render_tile(
      uint8_t key_idx,
      const std::vector<uint16_t>& src_icon_72x72,
      uint16_t border_rgb565,
      std::vector<uint16_t>& dst_tile_buf) const;

 private:
  std::array<KeyAnimState, 6> states_{};
  std::array<TileRect, 6> rects_{};
};

} // namespace streamkey
