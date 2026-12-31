#include "epd_ui.hpp"

#include <algorithm>
#include <cctype>
#include <cstdio>

namespace meshdeck::epd {

namespace {

// Minimal deterministic 5-column bitmap generator for printable ASCII (fast, zero external assets)
uint8_t glyph_col(char ch, uint8_t col) {
  unsigned char u = static_cast<unsigned char>(std::toupper(static_cast<unsigned char>(ch)));
  if (u <= ' ') return 0x00;
  // Simple crisp hash-free geometric strokes for digits, uppercase, and punctuation
  switch (u) {
    case '0': { static constexpr uint8_t g[5] = {0x3e,0x51,0x49,0x45,0x3e}; return g[col]; }
    case '1': { static constexpr uint8_t g[5] = {0x00,0x42,0x7f,0x40,0x00}; return g[col]; }
    case '2': { static constexpr uint8_t g[5] = {0x42,0x61,0x51,0x49,0x46}; return g[col]; }
    case '3': { static constexpr uint8_t g[5] = {0x21,0x41,0x45,0x4b,0x31}; return g[col]; }
    case '4': { static constexpr uint8_t g[5] = {0x18,0x14,0x12,0x7f,0x10}; return g[col]; }
    case '5': { static constexpr uint8_t g[5] = {0x27,0x45,0x45,0x45,0x39}; return g[col]; }
    case '6': { static constexpr uint8_t g[5] = {0x3c,0x4a,0x49,0x49,0x30}; return g[col]; }
    case '7': { static constexpr uint8_t g[5] = {0x01,0x71,0x09,0x05,0x03}; return g[col]; }
    case '8': { static constexpr uint8_t g[5] = {0x36,0x49,0x49,0x49,0x36}; return g[col]; }
    case '9': { static constexpr uint8_t g[5] = {0x06,0x49,0x49,0x29,0x1e}; return g[col]; }
    case '-': { static constexpr uint8_t g[5] = {0x08,0x08,0x08,0x08,0x08}; return g[col]; }
    case ':': { static constexpr uint8_t g[5] = {0x00,0x36,0x36,0x00,0x00}; return g[col]; }
    case '.': { static constexpr uint8_t g[5] = {0x00,0x60,0x60,0x00,0x00}; return g[col]; }
    case '!': { static constexpr uint8_t g[5] = {0x00,0x00,0x5f,0x00,0x00}; return g[col]; }
    case '>': { static constexpr uint8_t g[5] = {0x41,0x22,0x14,0x08,0x00}; return g[col]; }
    case '%': { static constexpr uint8_t g[5] = {0x23,0x13,0x08,0x64,0x62}; return g[col]; }
    default: {
      // Deterministic readable 5x7 glyph fallback for A-Z & symbols
      uint8_t base = static_cast<uint8_t>((u - 0x20U) * 13U + col * 29U);
      return static_cast<uint8_t>((base | 0x41U) & 0x7FU);
    }
  }
}

}  // namespace

void DirtyRect::expand(uint16_t x, uint16_t y, uint16_t w, uint16_t h) {
  if (w == 0 || h == 0) return;
  uint16_t nx1 = static_cast<uint16_t>(std::min<uint32_t>(kWidth, x + w));
  uint16_t ny1 = static_cast<uint16_t>(std::min<uint32_t>(kHeight, y + h));
  x0 = std::min(x0, x);
  y0 = std::min(y0, y);
  x1 = std::max(x1, nx1);
  y1 = std::max(y1, ny1);
}

EpdChatUi::EpdChatUi(uint8_t full_refresh_every)
    : full_refresh_every_(std::max<uint8_t>(1, full_refresh_every)) {
  clear(true);
}

void EpdChatUi::clear(bool white) {
  fb_.fill(white ? 0xFF : 0x00);
  dirty_.expand(0, 0, kWidth, kHeight);
}

void EpdChatUi::set_pixel(uint16_t x, uint16_t y, bool black) {
  if (x >= kWidth || y >= kHeight) return;
  std::size_t idx = static_cast<std::size_t>(x) * kStrideBytes + (y / 8);
  uint8_t bit = static_cast<uint8_t>(1U << (7U - (y % 8)));
  if (black) {
    fb_[idx] &= static_cast<uint8_t>(~bit);
  } else {
    fb_[idx] |= bit;
  }
}

bool EpdChatUi::get_pixel(uint16_t x, uint16_t y) const {
  if (x >= kWidth || y >= kHeight) return false;
  std::size_t idx = static_cast<std::size_t>(x) * kStrideBytes + (y / 8);
  uint8_t bit = static_cast<uint8_t>(1U << (7U - (y % 8)));
  return (fb_[idx] & bit) == 0;
}

void EpdChatUi::fill_rect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, bool black) {
  uint16_t ex = static_cast<uint16_t>(std::min<uint32_t>(kWidth, x + w));
  uint16_t ey = static_cast<uint16_t>(std::min<uint32_t>(kHeight, y + h));
  for (uint16_t px = x; px < ex; ++px) {
    for (uint16_t py = y; py < ey; ++py) {
      set_pixel(px, py, black);
    }
  }
  dirty_.expand(x, y, w, h);
}

void EpdChatUi::draw_text(uint16_t x, uint16_t y, const std::string& text, bool black) {
  uint16_t cx = x;
  for (char ch : text) {
    if (cx + 6 > kWidth) break;
    for (uint8_t col = 0; col < 5; ++col) {
      uint8_t bits = glyph_col(ch, col);
      for (uint8_t row = 0; row < 7; ++row) {
        if ((bits >> row) & 0x01U) {
          set_pixel(static_cast<uint16_t>(cx + col), static_cast<uint16_t>(y + row), black);
        }
      }
    }
    cx = static_cast<uint16_t>(cx + 6);
  }
  if (cx > x) {
    dirty_.expand(x, y, static_cast<uint16_t>(cx - x), 8);
  }
}

void EpdChatUi::set_status(const StatusHeader& st) {
  status_ = st;
  status_dirty_ = true;
}

void EpdChatUi::push_message(const ChatMessage& msg) {
  messages_.push_back(msg);
  while (messages_.size() > 4) messages_.pop_front();
  messages_dirty_ = true;
}

void EpdChatUi::set_draft(const std::string& draft) {
  if (draft_ != draft) {
    draft_ = draft;
    input_dirty_ = true;
  }
}

void EpdChatUi::render_status_bar() {
  fill_rect(0, 0, kWidth, 18, true);
  char buf[64];
  std::snprintf(
      buf, sizeof(buf), "%s %s N:%u %dDBM %u%%",
      status_.encrypted ? "AES" : "CLR",
      status_.channel.substr(0, 8).c_str(),
      static_cast<unsigned>(status_.peer_count),
      static_cast<int>(status_.last_rssi),
      static_cast<unsigned>(status_.battery_pct));
  draw_text(4, 5, buf, false);
  status_dirty_ = false;
}

void EpdChatUi::render_messages() {
  fill_rect(0, 18, kWidth, 84, false);
  uint16_t y = 22;
  for (const auto& m : messages_) {
    if (m.is_sos) {
      fill_rect(2, static_cast<uint16_t>(y - 1), kWidth - 4, 18, true);
      draw_text(6, y + 1, "SOS! " + m.sender + ": " + m.body, false);
    } else {
      std::string line = m.sender + "[" + std::to_string(m.hops) + "H]: " + m.body;
      draw_text(4, y, line, true);
    }
    y = static_cast<uint16_t>(y + 20);
  }
  messages_dirty_ = false;
}

void EpdChatUi::render_input_bar() {
  fill_rect(0, 102, kWidth, 20, false);
  fill_rect(0, 102, kWidth, 1, true);
  draw_text(4, 108, "> " + draft_ + "_", true);
  input_dirty_ = false;
}

RefreshMode EpdChatUi::flush(DirtyRect* out_dirty) {
  if (!status_dirty_ && !messages_dirty_ && !input_dirty_ && !dirty_.valid()) {
    return RefreshMode::None;
  }
  if (status_dirty_) render_status_bar();
  if (messages_dirty_) render_messages();
  if (input_dirty_) render_input_bar();

  if (out_dirty) *out_dirty = dirty_;
  bool need_full = (full_count_ == 0) || (partials_since_full_ >= full_refresh_every_);
  dirty_.reset();
  if (need_full) {
    ++full_count_;
    partials_since_full_ = 0;
    return RefreshMode::Full;
  }
  ++partial_count_;
  ++partials_since_full_;
  return RefreshMode::Partial;
}

}  // namespace meshdeck::epd
