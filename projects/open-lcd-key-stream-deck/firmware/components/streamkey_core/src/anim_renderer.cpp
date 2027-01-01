#include "streamkey/anim_renderer.hpp"

#include <algorithm>
#include <cmath>

namespace streamkey {

namespace {
uint16_t blend_rgb565(uint16_t a, uint16_t b, float t) {
  const float inv = 1.0f - t;
  const int ar = (a >> 11) & 0x1F;
  const int ag = (a >> 5) & 0x3F;
  const int ab = a & 0x1F;
  const int br = (b >> 11) & 0x1F;
  const int bg = (b >> 5) & 0x3F;
  const int bb = b & 0x1F;
  const int rr = std::clamp(static_cast<int>(std::lround(ar * inv + br * t)), 0, 31);
  const int rg = std::clamp(static_cast<int>(std::lround(ag * inv + bg * t)), 0, 63);
  const int rb = std::clamp(static_cast<int>(std::lround(ab * inv + bb * t)), 0, 31);
  return static_cast<uint16_t>((rr << 11) | (rg << 5) | rb);
}
} // namespace

AnimRenderer::AnimRenderer() {
  // 480x320 active panel mapped to 2x3 optical windows (22x22mm @ pitch 25.0 x 24.8mm)
  // Scale ~ 6.13 px/mm -> 132x132 px tile, col pitch 152 px, row pitch 152 px, centered
  constexpr uint16_t tile = 132;
  constexpr uint16_t x0 = 22;
  constexpr uint16_t y0 = 18;
  constexpr uint16_t dx = 152;
  constexpr uint16_t dy = 152;
  for (uint8_t row = 0; row < 2; ++row) {
    for (uint8_t col = 0; col < 3; ++col) {
      const uint8_t idx = static_cast<uint8_t>(row * 3 + col);
      rects_[idx] = TileRect{
          static_cast<uint16_t>(x0 + col * dx),
          static_cast<uint16_t>(y0 + row * dy),
          tile,
          tile,
      };
    }
  }
}

void AnimRenderer::set_key_pressed(uint8_t key_idx, bool pressed) {
  if (key_idx >= 6) return;
  if (states_[key_idx].pressed != pressed) {
    states_[key_idx].pressed = pressed;
    states_[key_idx].dirty = true;
  }
}

uint8_t AnimRenderer::tick(uint32_t dt_ms) {
  uint8_t dirty_mask = 0;
  // ~75 ms full shrink/rebound transition
  const float step = static_cast<float>(dt_ms) / 75.0f;
  for (uint8_t i = 0; i < 6; ++i) {
    auto& st = states_[i];
    const float target_scale = st.pressed ? kPressedScaleMin : 1.0f;
    const float target_glow = st.pressed ? 1.0f : 0.0f;

    const float prev_scale = st.scale;
    const float prev_glow = st.glow_alpha;

    if (st.scale < target_scale) {
      st.scale = std::min(target_scale, st.scale + step * (1.0f - kPressedScaleMin));
    } else if (st.scale > target_scale) {
      st.scale = std::max(target_scale, st.scale - step * (1.0f - kPressedScaleMin));
    }

    if (st.glow_alpha < target_glow) {
      st.glow_alpha = std::min(target_glow, st.glow_alpha + step);
    } else if (st.glow_alpha > target_glow) {
      st.glow_alpha = std::max(target_glow, st.glow_alpha - step);
    }

    if (std::fabs(st.scale - prev_scale) > 1e-4f || std::fabs(st.glow_alpha - prev_glow) > 1e-4f || st.dirty) {
      st.dirty = false;
      dirty_mask |= static_cast<uint8_t>(1u << i);
    }
  }
  return dirty_mask;
}

void AnimRenderer::render_tile(
    uint8_t key_idx,
    const std::vector<uint16_t>& src_icon_72x72,
    uint16_t border_rgb565,
    std::vector<uint16_t>& dst_tile_buf) const {
  if (key_idx >= 6) return;
  const auto& rect = rects_[key_idx];
  const auto& st = states_[key_idx];
  const size_t total = static_cast<size_t>(rect.w) * static_cast<size_t>(rect.h);
  dst_tile_buf.assign(total, 0x0000); // Pure black bezel surround

  if (src_icon_72x72.size() != static_cast<size_t>(kIconSize) * kIconSize) {
    return;
  }

  const int scaled_w = std::max(1, static_cast<int>(std::lround(rect.w * st.scale)));
  const int scaled_h = std::max(1, static_cast<int>(std::lround(rect.h * st.scale)));
  const int off_x = (static_cast<int>(rect.w) - scaled_w) / 2;
  const int off_y = (static_cast<int>(rect.h) - scaled_h) / 2;
  const int border_px = 3;

  for (int y = 0; y < scaled_h; ++y) {
    const int sy = std::clamp((y * static_cast<int>(kIconSize)) / scaled_h, 0, static_cast<int>(kIconSize) - 1);
    for (int x = 0; x < scaled_w; ++x) {
      const int sx = std::clamp((x * static_cast<int>(kIconSize)) / scaled_w, 0, static_cast<int>(kIconSize) - 1);
      uint16_t px = src_icon_72x72[static_cast<size_t>(sy) * kIconSize + static_cast<size_t>(sx)];
      const bool on_border =
          (x < border_px || x >= scaled_w - border_px || y < border_px || y >= scaled_h - border_px);
      if (on_border && st.glow_alpha > 0.01f) {
        px = blend_rgb565(px, border_rgb565, st.glow_alpha);
      }
      dst_tile_buf[static_cast<size_t>(off_y + y) * rect.w + static_cast<size_t>(off_x + x)] = px;
    }
  }
}

} // namespace streamkey
