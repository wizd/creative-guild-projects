#pragma once

#include <array>
#include <cstdint>
#include <deque>
#include <string>

namespace meshdeck::epd {

// 2.13" bare monochrome E-Ink panel (SSD1680): 250 x 122 landscape pixels
constexpr uint16_t kWidth = 250;
constexpr uint16_t kHeight = 122;
constexpr uint16_t kStrideBytes = (kHeight + 7) / 8;  // 16 bytes per column
constexpr std::size_t kBufferBytes = kWidth * kStrideBytes;

struct DirtyRect {
  uint16_t x0 = kWidth;
  uint16_t y0 = kHeight;
  uint16_t x1 = 0;
  uint16_t y1 = 0;
  bool valid() const { return x0 < x1 && y0 < y1; }
  void expand(uint16_t x, uint16_t y, uint16_t w, uint16_t h);
  void reset() { x0 = kWidth; y0 = kHeight; x1 = 0; y1 = 0; }
};

enum class RefreshMode {
  None,
  Partial,
  Full,
};

struct ChatMessage {
  std::string sender;
  std::string body;
  uint8_t hops = 0;
  bool is_sos = false;
};

struct StatusHeader {
  std::string channel = "PRIMARY";
  uint8_t peer_count = 0;
  uint8_t battery_pct = 100;
  int16_t last_rssi = -95;
  bool encrypted = true;
};

class EpdChatUi {
 public:
  explicit EpdChatUi(uint8_t full_refresh_every = 8);

  void clear(bool white = true);
  void set_pixel(uint16_t x, uint16_t y, bool black);
  bool get_pixel(uint16_t x, uint16_t y) const;
  void fill_rect(uint16_t x, uint16_t y, uint16_t w, uint16_t h, bool black);
  void draw_text(uint16_t x, uint16_t y, const std::string& text, bool black = true);

  void set_status(const StatusHeader& st);
  void push_message(const ChatMessage& msg);
  void set_draft(const std::string& draft);

  // Render updated regions and compute whether Partial or Full refresh is required
  RefreshMode flush(DirtyRect* out_dirty = nullptr);

  uint32_t partial_refresh_count() const { return partial_count_; }
  uint32_t full_refresh_count() const { return full_count_; }
  const std::array<uint8_t, kBufferBytes>& framebuffer() const { return fb_; }

 private:
  void render_status_bar();
  void render_messages();
  void render_input_bar();

  uint8_t full_refresh_every_;
  uint8_t partials_since_full_ = 0;
  uint32_t partial_count_ = 0;
  uint32_t full_count_ = 0;
  bool status_dirty_ = true;
  bool messages_dirty_ = true;
  bool input_dirty_ = true;

  StatusHeader status_{};
  std::deque<ChatMessage> messages_;
  std::string draft_;
  DirtyRect dirty_{};
  std::array<uint8_t, kBufferBytes> fb_{};
};

}  // namespace meshdeck::epd
