#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace morsedot {

constexpr int kNumDots = 7;
constexpr float kFrontLitDeg = 0.0f;    // Bright yellow/orange front face (Phase 1 MECHANICAL_INTERFACE.json)
constexpr float kBackRestDeg = 180.0f;  // Matte charcoal back face (standby/muted/DND)

enum class Mode : uint8_t {
  MORSE_CLOCK = 0,
  PROGRESS_BAR = 1,
  WEBHOOK_NOTIFIER = 2,
  NIGHT_DND = 3,
};

enum class Priority : uint8_t {
  LOW = 0,
  NORMAL = 1,
  HIGH = 2,
  CRITICAL = 3,
};

enum class PomodoroPhase : uint8_t {
  IDLE = 0,
  WORK = 1,
  SHORT_BREAK = 2,
  LONG_BREAK = 3,
};

struct ServoCal {
  uint16_t min_us = 550;   // Conservative GH-S37D safe lower bound (prevents end-stop stall)
  uint16_t max_us = 2450;  // Conservative GH-S37D safe upper bound
  bool invert = false;
};

struct DotState {
  uint8_t channel = 1;           // 1..7 (left-to-right seen from front)
  bool lit = false;              // true = 0 deg (yellow/orange), false = 180 deg (matte black)
  float current_deg = kBackRestDeg;
  float target_deg = kBackRestDeg;
  bool moving = false;
};

struct DndSchedule {
  bool enabled = true;
  uint8_t start_hour = 22;
  uint8_t start_min = 0;
  uint8_t end_hour = 8;
  uint8_t end_min = 0;
  bool allow_critical = false;
};

struct DeviceConfig {
  uint8_t wpm = 12;                   // 5..25 WPM (12 WPM -> 100ms dit)
  uint16_t stagger_ms = 140;          // Minimum gap between servo starts (inrush cap)
  uint16_t flip_duration_ms = 220;    // 0->180 deg smooth mechanical flip duration
  uint8_t max_concurrent_flips = 1;   // 1..2 concurrent servos (< 800mA peak on USB-C 5V)
  bool buzzer_enabled = true;
  bool muted = false;
  DndSchedule dnd{};
};

struct PomodoroState {
  PomodoroPhase phase = PomodoroPhase::IDLE;
  uint32_t work_sec = 25 * 60;
  uint32_t break_sec = 5 * 60;
  uint32_t elapsed_sec = 0;
  uint8_t completed_cycles = 0;
};

struct NotificationItem {
  uint32_t seq = 0;
  Priority priority = Priority::NORMAL;
  std::string source;
  std::string event_type;
  std::string text;           // Morse text to play (e.g. "UP", "OK", "SOS")
  uint8_t pattern_mask = 0;   // Optional 7-bit final latch pattern (bit 0 = CH1 .. bit 6 = CH7); 0 = derive from Morse
  bool sound = true;
};

struct WebhookRule {
  std::string id;
  std::string match_source;   // "github" | "generic" | "*"
  std::string match_event;    // e.g. "workflow_run.failure", "ci_pass", "mail_new", "stock_up"
  std::string morse_text;
  uint8_t pattern_mask = 0;   // 0 = auto from morse
  Priority priority = Priority::NORMAL;
  bool sound = true;
  bool enabled = true;
};

struct WebhookParseResult {
  bool valid = false;
  std::string error;
  NotificationItem item{};
};

struct HardwareOutputs {
  std::array<float, kNumDots> dot_angles_deg{};
  bool servo_power_en = false;   // GPIO4 -> Q3/Q1 high-side +5V_SERVO switch
  bool pca_oe_disable = true;    // GPIO5 -> PCA9685 OE# (active-low; true = Hi-Z disabled)
  uint16_t buzzer_freq_hz = 0;   // 0 = silent, 690 = Morse sidetone, 1200 = soft click cue
  bool dnd_active = false;
  uint16_t est_current_ma = 45;  // MCU idle ~45mA + moving servos ~280mA each
};

const char* mode_to_string(Mode m);
bool string_to_mode(const std::string& s, Mode& out);
const char* priority_to_string(Priority p);

}  // namespace morsedot
