#pragma once

#include <array>
#include <cstdint>
#include <string>
#include <vector>

#include "morsedot/morse_encoder.hpp"
#include "morsedot/types.hpp"

namespace morsedot {

constexpr size_t kMaxQueueDepth = 16;

// Evaluates whether (hour:minute) lies within DND window (supports midnight wrap-around e.g. 22:00..08:00).
bool is_in_dnd_window(const DndSchedule& sched, uint8_t hour, uint8_t minute);

class MorseDotScheduler {
 public:
  explicit MorseDotScheduler(DeviceConfig cfg = DeviceConfig{});

  void set_config(const DeviceConfig& cfg);
  const DeviceConfig& config() const { return cfg_; }

  void set_mode(Mode mode);
  Mode mode() const { return mode_; }

  void set_muted(bool muted);
  void toggle_mute();
  bool is_muted() const { return cfg_.muted; }

  // Update local wall clock (from SNTP or host test harness).
  void set_wall_time(uint8_t hour, uint8_t minute);

  // Enqueue a Morse / pattern notification with priority ordering.
  bool enqueue(NotificationItem item);
  size_t queue_size() const { return queue_.size(); }

  // Directly set 7-dot pattern (bit 0 = CH1 .. bit 6 = CH7).
  void set_manual_dots(uint8_t mask);

  // Update 7-dot progress bar (0..100%).
  void set_progress_percent(uint8_t percent, const std::string& label = "");
  uint8_t progress_percent() const { return progress_pct_; }

  // Pomodoro controls (operates in PROGRESS_BAR mode).
  void start_pomodoro(uint32_t work_sec = 25 * 60, uint32_t break_sec = 5 * 60);
  void stop_pomodoro();
  const PomodoroState& pomodoro() const { return pomodoro_; }

  // Trigger Phase 1 signature UP ("..- .--.") 7-dot demo sequence (hardware TEST button).
  bool trigger_test_up();

  // Advance scheduler by dt_ms (typically 20ms @ 50Hz). Returns hardware outputs for this tick.
  HardwareOutputs tick(uint32_t dt_ms);

  const std::array<DotState, kNumDots>& dots() const { return dots_; }
  bool is_dnd_active() const { return dnd_active_; }
  const std::string& active_text() const { return active_text_; }
  const std::string& active_morse() const { return active_morse_; }
  uint32_t total_flips() const { return total_flips_; }

 private:
  struct ActivePlayback {
    bool running = false;
    NotificationItem item{};
    std::vector<MorseStep> steps;
    size_t step_idx = 0;
    uint32_t step_elapsed_ms = 0;
    uint8_t mark_cursor = 0;  // 0..6 flip-dot index
  };

  struct ServoAnim {
    bool active = false;
    float start_deg = kBackRestDeg;
    float target_deg = kBackRestDeg;
    uint32_t elapsed_ms = 0;
  };

  void request_dot_lit(int idx, bool lit);
  void park_all_dots_black();
  void start_next_queued();
  void apply_progress_dots(uint8_t pct);
  void update_servo_stagger(uint32_t dt_ms);

  DeviceConfig cfg_;
  Mode mode_ = Mode::WEBHOOK_NOTIFIER;
  uint8_t wall_hour_ = 12;
  uint8_t wall_minute_ = 0;
  int last_clock_broadcast_min_ = -1;
  bool dnd_active_ = false;

  std::array<DotState, kNumDots> dots_{};
  std::array<bool, kNumDots> desired_lit_{};
  std::array<ServoAnim, kNumDots> anims_{};

  std::vector<NotificationItem> queue_;
  uint32_t next_seq_ = 1;
  ActivePlayback playback_{};

  uint8_t progress_pct_ = 0;
  std::string progress_label_;
  PomodoroState pomodoro_{};
  uint32_t pomodoro_ms_accum_ = 0;

  uint32_t since_last_servo_start_ms_ = 1000;
  uint32_t servo_idle_ms_ = 0;
  uint32_t buzzer_remain_ms_ = 0;
  uint16_t buzzer_freq_hz_ = 0;
  std::string active_text_;
  std::string active_morse_;
  uint32_t total_flips_ = 0;
};

}  // namespace morsedot
