#include "morsedot/morse_encoder.hpp"
#include "morsedot/types.hpp"

#include <algorithm>
#include <cctype>
#include <cstdio>

namespace morsedot {

const char* mode_to_string(Mode m) {
  switch (m) {
    case Mode::MORSE_CLOCK: return "morse_clock";
    case Mode::PROGRESS_BAR: return "progress_bar";
    case Mode::WEBHOOK_NOTIFIER: return "webhook";
    case Mode::NIGHT_DND: return "night_dnd";
  }
  return "webhook";
}

bool string_to_mode(const std::string& s, Mode& out) {
  if (s == "morse_clock") { out = Mode::MORSE_CLOCK; return true; }
  if (s == "progress_bar") { out = Mode::PROGRESS_BAR; return true; }
  if (s == "webhook" || s == "webhook_notifier") { out = Mode::WEBHOOK_NOTIFIER; return true; }
  if (s == "night_dnd" || s == "dnd") { out = Mode::NIGHT_DND; return true; }
  return false;
}

const char* priority_to_string(Priority p) {
  switch (p) {
    case Priority::LOW: return "low";
    case Priority::NORMAL: return "normal";
    case Priority::HIGH: return "high";
    case Priority::CRITICAL: return "critical";
  }
  return "normal";
}

const char* char_to_morse(char c) {
  unsigned char uc = static_cast<unsigned char>(c);
  char u = static_cast<char>(std::toupper(uc));
  switch (u) {
    case 'A': return ".-";
    case 'B': return "-...";
    case 'C': return "-.-.";
    case 'D': return "-..";
    case 'E': return ".";
    case 'F': return "..-.";
    case 'G': return "--.";
    case 'H': return "....";
    case 'I': return "..";
    case 'J': return ".---";
    case 'K': return "-.-";
    case 'L': return ".-..";
    case 'M': return "--";
    case 'N': return "-.";
    case 'O': return "---";
    case 'P': return ".--.";
    case 'Q': return "--.-";
    case 'R': return ".-.";
    case 'S': return "...";
    case 'T': return "-";
    case 'U': return "..-";
    case 'V': return "...-";
    case 'W': return ".--";
    case 'X': return "-..-";
    case 'Y': return "-.--";
    case 'Z': return "--..";
    case '0': return "-----";
    case '1': return ".----";
    case '2': return "..---";
    case '3': return "...--";
    case '4': return "....-";
    case '5': return ".....";
    case '6': return "-....";
    case '7': return "--...";
    case '8': return "---..";
    case '9': return "----.";
    case '.': return ".-.-.-";
    case ',': return "--..--";
    case '?': return "..--..";
    case '/': return "-..-.";
    case '-': return "-....-";
    case ':': return "---...";
    case '@': return ".--.-.";
    case '!': return "-.-.--";
    case '+': return ".-.-.";
    case '=': return "-...-";
    default: return nullptr;
  }
}

std::string encode_morse_string(const std::string& text) {
  std::string out;
  bool need_word_sep = false;
  bool need_char_sep = false;

  for (char c : text) {
    if (std::isspace(static_cast<unsigned char>(c))) {
      if (!out.empty()) {
        need_word_sep = true;
      }
      continue;
    }
    const char* code = char_to_morse(c);
    if (!code) {
      continue;
    }
    if (need_word_sep) {
      out += " / ";
      need_word_sep = false;
      need_char_sep = false;
    } else if (need_char_sep) {
      out += ' ';
    }
    out += code;
    need_char_sep = true;
  }
  return out;
}

std::vector<MorseStep> encode_morse_steps(const std::string& text) {
  std::vector<MorseStep> steps;
  bool pending_word_gap = false;
  bool has_prev_char = false;

  for (char c : text) {
    if (std::isspace(static_cast<unsigned char>(c))) {
      if (has_prev_char) {
        pending_word_gap = true;
      }
      continue;
    }
    const char* code = char_to_morse(c);
    if (!code) {
      continue;
    }
    if (pending_word_gap) {
      steps.push_back({MorseSymbol::WORD_GAP, 7, false});
      pending_word_gap = false;
    } else if (has_prev_char) {
      steps.push_back({MorseSymbol::CHAR_GAP, 3, false});
    }
    for (size_t i = 0; code[i] != '\0'; ++i) {
      if (i > 0) {
        steps.push_back({MorseSymbol::SYM_GAP, 1, false});
      }
      if (code[i] == '.') {
        steps.push_back({MorseSymbol::DIT, 1, true});
      } else {
        steps.push_back({MorseSymbol::DAH, 3, true});
      }
    }
    has_prev_char = true;
  }
  return steps;
}

uint8_t morse_to_dot_mask(const std::string& text) {
  auto steps = encode_morse_steps(text);
  uint8_t mask = 0;
  int count = 0;
  for (const auto& s : steps) {
    if (s.is_mark) {
      mask |= static_cast<uint8_t>(1U << (count % kNumDots));
      ++count;
      if (count >= kNumDots) {
        break;
      }
    }
  }
  return mask;
}

std::string format_clock_text(uint8_t hour, uint8_t minute) {
  char buf[8];
  std::snprintf(buf, sizeof(buf), "%02u:%02u",
                static_cast<unsigned>(hour % 24),
                static_cast<unsigned>(minute % 60));
  return std::string(buf);
}

uint16_t morse_unit_ms(uint8_t wpm) {
  uint8_t clamped = std::clamp<uint8_t>(wpm, 5, 25);
  return static_cast<uint16_t>(1200U / clamped);
}

}  // namespace morsedot
