#include "kbd_matrix.hpp"

#include <cctype>

namespace meshdeck::kbd {

namespace {

// Exact 10+9+9+7 physical layout matching Phase 1 MECHANICAL_INTERFACE.json (K01..K35)
constexpr char kBaseMap[kRows][kCols] = {
    {'q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p'},
    {'a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', 0},
    {0,   'z', 'x', 'c', 'v', 'b', 'n', 'm', 0,   0},  // (2,0)=SH, (2,8)=DEL
    {0,   0,   ',', ' ', '.', 0,   0,   0,   0,   0},  // (3,0)=FN, (3,1)=123, (3,5)=ALT, (3,6)=OK
};

constexpr char kNumMap[kRows][kCols] = {
    {'1', '2', '3', '4', '5', '6', '7', '8', '9', '0'},
    {'@', '#', '$', '_', '&', '-', '+', '(', ')', 0},
    {0,   '*', '"', '\'', ':', ';', '!', '?', 0,   0},
    {0,   0,   ',', ' ', '.', 0,   0,   0,   0,   0},
};

}  // namespace

MatrixKeyboard::MatrixKeyboard(uint8_t debounce_ticks)
    : debounce_ticks_(debounce_ticks == 0 ? 1 : debounce_ticks) {}

std::vector<KeyEvent> MatrixKeyboard::scan(const MatrixBitmap& raw_state) {
  std::vector<KeyEvent> events;
  for (std::size_t r = 0; r < kRows; ++r) {
    for (std::size_t c = 0; c < kCols; ++c) {
      bool raw_pressed = ((raw_state[r] >> c) & 1U) != 0;
      bool stable_pressed = ((stable_[r] >> c) & 1U) != 0;
      if (raw_pressed != stable_pressed) {
        if (++counters_[r][c] >= debounce_ticks_) {
          counters_[r][c] = 0;
          if (raw_pressed) {
            stable_[r] |= static_cast<uint16_t>(1U << c);
            KeyEvent ev{};
            ev.row = static_cast<uint8_t>(r);
            ev.col = static_cast<uint8_t>(c);
            if (r == 2 && c == 0) {
              shift_ = !shift_;
              ev.action = KeyAction::ShiftToggle;
              events.push_back(ev);
            } else if (r == 2 && c == 8) {
              ev.action = KeyAction::Backspace;
              events.push_back(ev);
            } else if (r == 3 && c == 0) {
              fn_ = !fn_;
              ev.action = KeyAction::FnToggle;
              events.push_back(ev);
            } else if (r == 3 && c == 1) {
              num_ = !num_;
              ev.action = KeyAction::NumToggle;
              events.push_back(ev);
            } else if (r == 3 && c == 5) {
              alt_ = !alt_;
              ev.action = KeyAction::AltToggle;
              events.push_back(ev);
            } else if (r == 3 && c == 6) {
              ev.action = KeyAction::Enter;
              events.push_back(ev);
            } else {
              char ch = num_ ? kNumMap[r][c] : kBaseMap[r][c];
              if (ch != 0) {
                if (shift_ && !num_) {
                  ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
                  shift_ = false;  // one-shot shift
                }
                ev.action = KeyAction::Char;
                ev.ch = ch;
                events.push_back(ev);
              }
            }
          } else {
            stable_[r] &= static_cast<uint16_t>(~(1U << c));
          }
        }
      } else {
        counters_[r][c] = 0;
      }
    }
  }
  return events;
}

}  // namespace meshdeck::kbd
