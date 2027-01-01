#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace streamkey {

constexpr size_t kMainKeyCount = 6;   // 2 rows x 3 cols
constexpr size_t kPageKeyCount = 2;   // Bottom Left (Prev) + Right (Next)
constexpr size_t kTotalKeyCount = kMainKeyCount + kPageKeyCount;
constexpr uint8_t kKeyPagePrev = 6;
constexpr uint8_t kKeyPageNext = 7;

enum class KeyEventType : uint8_t {
  Press = 1,
  Release = 2,
  LongPress = 3,
};

struct KeyEvent {
  uint8_t key_index = 0; // 0..5 main keys, 6=page_prev, 7=page_next
  KeyEventType type = KeyEventType::Press;
  uint32_t timestamp_ms = 0;
  uint8_t active_folder_id = 0;
  uint8_t active_page_index = 0;
};

struct DebounceConfig {
  uint32_t debounce_ms = 15;
  uint32_t long_press_ms = 600;
};

// Infinite-depth nested folder + multi-page navigation state
struct FolderNode {
  uint8_t id = 0;
  std::string name;
  uint8_t page_count = 1;
};

class FolderNavigator {
 public:
  FolderNavigator();

  void register_folder(uint8_t folder_id, const std::string& name, uint8_t page_count);
  bool enter_folder(uint8_t folder_id);
  bool go_back();
  void go_home();
  void next_page();
  void prev_page();
  bool set_page(uint8_t page_idx);

  uint8_t current_folder_id() const;
  uint8_t current_page_index() const;
  uint8_t current_page_count() const;
  size_t depth() const { return stack_.size(); }
  std::vector<uint8_t> breadcrumb_ids() const;

 private:
  struct StackFrame {
    uint8_t folder_id = 0;
    uint8_t page_index = 0;
  };
  std::vector<FolderNode> folders_;
  std::vector<StackFrame> stack_;

  const FolderNode* find_folder(uint8_t folder_id) const;
};

// Anti-ghosting 2x3 matrix + 2 page-control debounce & event state machine
class KeyStateMachine {
 public:
  explicit KeyStateMachine(DebounceConfig cfg = {});

  // Raw bitmask: bits 0..5 = main 2x3 keys (scanned with 1N4148W anti-ghosting diodes),
  // bit 6 = bottom page-prev, bit 7 = bottom page-next.
  std::vector<KeyEvent> update(uint8_t raw_mask, uint32_t now_ms, FolderNavigator& nav);

  bool is_pressed(uint8_t key_index) const;
  uint8_t pressed_mask() const;

 private:
  struct KeyTrack {
    bool raw_state = false;
    bool stable_state = false;
    bool long_press_fired = false;
    uint32_t last_raw_change_ms = 0;
    uint32_t pressed_since_ms = 0;
  };

  DebounceConfig cfg_;
  std::array<KeyTrack, kTotalKeyCount> keys_{};
};

} // namespace streamkey
