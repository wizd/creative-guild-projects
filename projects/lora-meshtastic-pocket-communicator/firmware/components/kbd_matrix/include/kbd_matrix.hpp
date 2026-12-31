#pragma once

#include <array>
#include <cstdint>
#include <vector>

namespace meshdeck::kbd {

constexpr std::size_t kRows = 4;
constexpr std::size_t kCols = 10;
constexpr std::size_t kKeyCount = 35;

enum class KeyAction : uint8_t {
  Char,
  Backspace,
  Enter,
  ShiftToggle,
  NumToggle,
  FnToggle,
  AltToggle,
};

struct KeyEvent {
  uint8_t row = 0;
  uint8_t col = 0;
  KeyAction action = KeyAction::Char;
  char ch = 0;
};

using MatrixBitmap = std::array<uint16_t, kRows>;

class MatrixKeyboard {
 public:
  explicit MatrixKeyboard(uint8_t debounce_ticks = 3);

  // Feed one scan snapshot (bit c set in row r means key (r,c) electrically pressed)
  std::vector<KeyEvent> scan(const MatrixBitmap& raw_state);

  bool shift_active() const { return shift_; }
  bool num_active() const { return num_; }
  bool fn_active() const { return fn_; }

 private:
  uint8_t debounce_ticks_;
  std::array<std::array<uint8_t, kCols>, kRows> counters_{};
  MatrixBitmap stable_{};
  bool shift_ = false;
  bool num_ = false;
  bool fn_ = false;
  bool alt_ = false;
};

}  // namespace meshdeck::kbd
