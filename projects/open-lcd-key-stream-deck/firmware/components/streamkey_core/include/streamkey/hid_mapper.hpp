#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace streamkey {

// Standard USB HID Keyboard Modifier Bits (Usage Page 0x07)
constexpr uint8_t kModLCtrl  = 0x01;
constexpr uint8_t kModLShift = 0x02;
constexpr uint8_t kModLAlt   = 0x04;
constexpr uint8_t kModLGui   = 0x08;
constexpr uint8_t kModRCtrl  = 0x10;
constexpr uint8_t kModRShift = 0x20;
constexpr uint8_t kModRAlt   = 0x40;
constexpr uint8_t kModRGui   = 0x80;

// Common USB HID Consumer Control Usages (Usage Page 0x0C)
constexpr uint16_t kConsumerPlayPause = 0x00CD;
constexpr uint16_t kConsumerNextTrack = 0x00B5;
constexpr uint16_t kConsumerPrevTrack = 0x00B6;
constexpr uint16_t kConsumerStop      = 0x00B7;
constexpr uint16_t kConsumerMute      = 0x00E2;
constexpr uint16_t kConsumerVolUp     = 0x00E9;
constexpr uint16_t kConsumerVolDown   = 0x00EA;

enum class ActionType : uint8_t {
  None = 0,
  Hotkey = 1,
  Media = 2,
  Macro = 3,
  FolderEnter = 4,
  FolderBack = 5,
  ObsScene = 6,
  Webhook = 7,
};

struct HidKeyboardReport {
  uint8_t modifiers = 0;
  uint8_t reserved = 0;
  std::array<uint8_t, 6> keycodes{};
};

struct HidConsumerReport {
  uint16_t usage = 0;
};

struct MacroStep {
  uint8_t modifiers = 0;
  uint8_t keycode = 0;
  uint16_t delay_ms = 20;
};

struct KeyAction {
  ActionType type = ActionType::None;
  uint8_t modifiers = 0;
  std::array<uint8_t, 6> keycodes{};
  uint16_t consumer_usage = 0;
  uint8_t target_folder_id = 0;
  std::vector<MacroStep> macro_steps;
  std::string host_payload; // e.g., OBS scene name or webhook ID
};

struct DispatchOutput {
  std::vector<HidKeyboardReport> kbd_reports;
  std::vector<HidConsumerReport> consumer_reports;
  bool emit_host_action = false;
  ActionType host_action_type = ActionType::None;
  std::string host_payload;
  bool nav_enter_folder = false;
  bool nav_go_back = false;
  uint8_t nav_target_folder = 0;
};

class HidMapper {
 public:
  // Generate deterministic USB-HID press reports (and release reports when pressed == false)
  DispatchOutput dispatch(const KeyAction& action, bool pressed) const;

  // Map ASCII / named key string (e.g. "M", "F13", "Space", "Enter") to USB HID Usage ID
  static uint8_t key_name_to_usage(const std::string& name);
};

} // namespace streamkey
