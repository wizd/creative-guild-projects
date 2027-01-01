#include "streamkey/key_state_machine.hpp"

#include <algorithm>

namespace streamkey {

FolderNavigator::FolderNavigator() {
  folders_.push_back(FolderNode{0, "Home", 1});
  stack_.push_back(StackFrame{0, 0});
}

const FolderNode* FolderNavigator::find_folder(uint8_t folder_id) const {
  for (const auto& f : folders_) {
    if (f.id == folder_id) return &f;
  }
  return nullptr;
}

void FolderNavigator::register_folder(uint8_t folder_id, const std::string& name, uint8_t page_count) {
  const uint8_t clamped_pages = std::max<uint8_t>(1, page_count);
  for (auto& f : folders_) {
    if (f.id == folder_id) {
      f.name = name;
      f.page_count = clamped_pages;
      return;
    }
  }
  folders_.push_back(FolderNode{folder_id, name, clamped_pages});
}

bool FolderNavigator::enter_folder(uint8_t folder_id) {
  if (!find_folder(folder_id)) return false;
  // Prevent self-loop at top while allowing arbitrary depth across distinct folders
  if (!stack_.empty() && stack_.back().folder_id == folder_id) return false;
  stack_.push_back(StackFrame{folder_id, 0});
  return true;
}

bool FolderNavigator::go_back() {
  if (stack_.size() <= 1) return false;
  stack_.pop_back();
  return true;
}

void FolderNavigator::go_home() {
  stack_.clear();
  stack_.push_back(StackFrame{0, 0});
}

void FolderNavigator::next_page() {
  auto& top = stack_.back();
  const uint8_t count = current_page_count();
  top.page_index = static_cast<uint8_t>((top.page_index + 1) % count);
}

void FolderNavigator::prev_page() {
  auto& top = stack_.back();
  const uint8_t count = current_page_count();
  top.page_index = static_cast<uint8_t>((top.page_index + count - 1) % count);
}

bool FolderNavigator::set_page(uint8_t page_idx) {
  if (page_idx >= current_page_count()) return false;
  stack_.back().page_index = page_idx;
  return true;
}

uint8_t FolderNavigator::current_folder_id() const {
  return stack_.back().folder_id;
}

uint8_t FolderNavigator::current_page_index() const {
  return stack_.back().page_index;
}

uint8_t FolderNavigator::current_page_count() const {
  const auto* f = find_folder(stack_.back().folder_id);
  return f ? f->page_count : 1;
}

std::vector<uint8_t> FolderNavigator::breadcrumb_ids() const {
  std::vector<uint8_t> out;
  out.reserve(stack_.size());
  for (const auto& s : stack_) out.push_back(s.folder_id);
  return out;
}

KeyStateMachine::KeyStateMachine(DebounceConfig cfg) : cfg_(cfg) {}

std::vector<KeyEvent> KeyStateMachine::update(uint8_t raw_mask, uint32_t now_ms, FolderNavigator& nav) {
  std::vector<KeyEvent> events;

  for (uint8_t i = 0; i < kTotalKeyCount; ++i) {
    const bool raw = ((raw_mask >> i) & 0x01u) != 0;
    auto& k = keys_[i];

    if (raw != k.raw_state) {
      k.raw_state = raw;
      k.last_raw_change_ms = now_ms;
    }

    if (k.raw_state != k.stable_state && (now_ms - k.last_raw_change_ms) >= cfg_.debounce_ms) {
      k.stable_state = k.raw_state;
      if (k.stable_state) {
        k.pressed_since_ms = now_ms;
        k.long_press_fired = false;

        // Bottom page keys immediately navigate pages
        if (i == kKeyPagePrev) {
          nav.prev_page();
        } else if (i == kKeyPageNext) {
          nav.next_page();
        }

        events.push_back(KeyEvent{
            i, KeyEventType::Press, now_ms, nav.current_folder_id(), nav.current_page_index()});
      } else {
        events.push_back(KeyEvent{
            i, KeyEventType::Release, now_ms, nav.current_folder_id(), nav.current_page_index()});
      }
    } else if (k.stable_state && !k.long_press_fired && (now_ms - k.pressed_since_ms) >= cfg_.long_press_ms) {
      k.long_press_fired = true;
      // Long-pressing page-prev jumps directly back to Home root folder
      if (i == kKeyPagePrev) {
        nav.go_home();
      }
      events.push_back(KeyEvent{
          i, KeyEventType::LongPress, now_ms, nav.current_folder_id(), nav.current_page_index()});
    }
  }
  return events;
}

bool KeyStateMachine::is_pressed(uint8_t key_index) const {
  if (key_index >= kTotalKeyCount) return false;
  return keys_[key_index].stable_state;
}

uint8_t KeyStateMachine::pressed_mask() const {
  uint8_t mask = 0;
  for (uint8_t i = 0; i < kTotalKeyCount; ++i) {
    if (keys_[i].stable_state) mask |= static_cast<uint8_t>(1u << i);
  }
  return mask;
}

} // namespace streamkey
