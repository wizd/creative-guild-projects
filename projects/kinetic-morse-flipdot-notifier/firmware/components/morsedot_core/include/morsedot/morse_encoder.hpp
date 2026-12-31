#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace morsedot {

enum class MorseSymbol : uint8_t {
  DIT = 0,       // 1 unit ON
  DAH = 1,       // 3 units ON
  SYM_GAP = 2,   // 1 unit OFF (intra-character)
  CHAR_GAP = 3,  // 3 units OFF (inter-character)
  WORD_GAP = 4,  // 7 units OFF (inter-word)
};

struct MorseStep {
  MorseSymbol symbol;
  uint8_t units;      // 1, 3, or 7
  bool is_mark;       // true for DIT/DAH
};

// ITU International Morse Code lookup for a single ASCII character.
// Returns nullptr if character is unsupported or whitespace.
const char* char_to_morse(char c);

// Converts arbitrary text to canonical Morse string (e.g. "UP" -> "..- .--.", words separated by " / ").
std::string encode_morse_string(const std::string& text);

// Converts text to an ordered sequence of timed steps (marks + gaps).
std::vector<MorseStep> encode_morse_steps(const std::string& text);

// Converts a Morse mark sequence into a 7-bit latch mask for the 7 physical flip-dots.
// Marks beyond 7 wrap into chunks; returns the first 7 marks' mask (bit i = 1 if mark exists).
uint8_t morse_to_dot_mask(const std::string& text);

// Formats hour/minute into compact clock text ("HH:MM") for Morse Clock mode.
std::string format_clock_text(uint8_t hour, uint8_t minute);

// ITU unit duration in milliseconds for given WPM (clamped 5..25).
uint16_t morse_unit_ms(uint8_t wpm);

}  // namespace morsedot
