#include "streamkey/hid_mapper.hpp"

#include <cctype>

namespace streamkey {

DispatchOutput HidMapper::dispatch(const KeyAction& action, bool pressed) const {
  DispatchOutput out;
  switch (action.type) {
    case ActionType::None:
      break;

    case ActionType::Hotkey: {
      HidKeyboardReport rep{};
      if (pressed) {
        rep.modifiers = action.modifiers;
        rep.keycodes = action.keycodes;
      }
      out.kbd_reports.push_back(rep);
      break;
    }

    case ActionType::Media: {
      HidConsumerReport rep{};
      rep.usage = pressed ? action.consumer_usage : 0;
      out.consumer_reports.push_back(rep);
      break;
    }

    case ActionType::Macro: {
      if (pressed) {
        for (const auto& step : action.macro_steps) {
          HidKeyboardReport down{};
          down.modifiers = step.modifiers;
          down.keycodes[0] = step.keycode;
          out.kbd_reports.push_back(down);
          // Key-up between steps
          out.kbd_reports.push_back(HidKeyboardReport{});
        }
      }
      break;
    }

    case ActionType::FolderEnter: {
      if (pressed) {
        out.nav_enter_folder = true;
        out.nav_target_folder = action.target_folder_id;
      }
      break;
    }

    case ActionType::FolderBack: {
      if (pressed) {
        out.nav_go_back = true;
      }
      break;
    }

    case ActionType::ObsScene:
    case ActionType::Webhook: {
      if (pressed) {
        out.emit_host_action = true;
        out.host_action_type = action.type;
        out.host_payload = action.host_payload;
      }
      break;
    }
  }
  return out;
}

uint8_t HidMapper::key_name_to_usage(const std::string& name) {
  if (name.size() == 1) {
    const char c = static_cast<char>(std::toupper(static_cast<unsigned char>(name[0])));
    if (c >= 'A' && c <= 'Z') return static_cast<uint8_t>(0x04 + (c - 'A'));
    if (c >= '1' && c <= '9') return static_cast<uint8_t>(0x1E + (c - '1'));
    if (c == '0') return 0x27;
  }
  if (name == "Enter") return 0x28;
  if (name == "Escape" || name == "Esc") return 0x29;
  if (name == "Backspace") return 0x2A;
  if (name == "Tab") return 0x2B;
  if (name == "Space") return 0x2C;
  if (name == "F1") return 0x3A;
  if (name == "F2") return 0x3B;
  if (name == "F3") return 0x3C;
  if (name == "F4") return 0x3D;
  if (name == "F5") return 0x3E;
  if (name == "F6") return 0x3F;
  if (name == "F7") return 0x40;
  if (name == "F8") return 0x41;
  if (name == "F9") return 0x42;
  if (name == "F10") return 0x43;
  if (name == "F11") return 0x44;
  if (name == "F12") return 0x45;
  if (name == "F13") return 0x68;
  if (name == "F14") return 0x69;
  if (name == "F15") return 0x6A;
  if (name == "F16") return 0x6B;
  return 0x00;
}

} // namespace streamkey
