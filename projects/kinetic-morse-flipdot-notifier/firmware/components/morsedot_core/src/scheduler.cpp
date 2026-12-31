#include "morsedot/scheduler.hpp"

#include <algorithm>
#include <cmath>

#include "morsedot/pca9685_math.hpp"

namespace morsedot {

bool is_in_dnd_window(const DndSchedule& sched, uint8_t hour, uint8_t minute) {
  if (!sched.enabled) {
    return false;
  }
  uint16_t now = static_cast<uint16_t>((hour % 24) * 60 + (minute % 60));
  uint16_t start = static_cast<uint16_t>((sched.start_hour % 24) * 60 + (sched.start_min % 60));
  uint16_t end = static_cast<uint16_t>((sched.end_hour % 24) * 60 + (sched.end_min % 60));

  if (start == end) {
    return false;
  }
  if (start < end) {
    return now >= start && now < end;
  }
  // Overnight wrap-around (e.g. 22:00 -> 08:00)
  return now >= start || now < end;
}

MorseDotScheduler::MorseDotScheduler(DeviceConfig cfg) : cfg_(cfg) {
  for (int i = 0; i < kNumDots; ++i) {
    dots_[i].channel = static_cast<uint8_t>(i + 1);
    dots_[i].lit = false;
    dots_[i].current_deg = kBackRestDeg;
    dots_[i].target_deg = kBackRestDeg;
    dots_[i].moving = false;
    desired_lit_[i] = false;
  }
}

void MorseDotScheduler::set_config(const DeviceConfig& cfg) {
  cfg_ = cfg;
  cfg_.wpm = std::clamp<uint8_t>(cfg_.wpm, 5, 25);
  cfg_.max_concurrent_flips = std::clamp<uint8_t>(cfg_.max_concurrent_flips, 1, 3);
  if (cfg_.stagger_ms < 40) cfg_.stagger_ms = 40;
  if (cfg_.flip_duration_ms < 80) cfg_.flip_duration_ms = 80;
}

void MorseDotScheduler::set_mode(Mode mode) {
  mode_ = mode;
  if (mode_ == Mode::NIGHT_DND) {
    playback_.running = false;
    park_all_dots_black();
  } else if (mode_ == Mode::PROGRESS_BAR) {
    playback_.running = false;
    apply_progress_dots(progress_pct_);
  } else if (mode_ == Mode::MORSE_CLOCK) {
    last_clock_broadcast_min_ = -1;  // Trigger immediate clock readout on next tick
  }
}

void MorseDotScheduler::set_muted(bool muted) {
  cfg_.muted = muted;
  if (muted) {
    buzzer_remain_ms_ = 0;
    buzzer_freq_hz_ = 0;
  }
}

void MorseDotScheduler::toggle_mute() {
  set_muted(!cfg_.muted);
}

void MorseDotScheduler::set_wall_time(uint8_t hour, uint8_t minute) {
  wall_hour_ = hour % 24;
  wall_minute_ = minute % 60;
}

bool MorseDotScheduler::enqueue(NotificationItem item) {
  if (item.text.empty() && item.pattern_mask == 0) {
    return false;
  }
  item.seq = next_seq_++;
  if (queue_.size() >= kMaxQueueDepth) {
    // Drop lowest-priority oldest item if incoming has >= priority
    auto worst = std::min_element(queue_.begin(), queue_.end(),
                                  [](const NotificationItem& a, const NotificationItem& b) {
                                    if (a.priority != b.priority) return a.priority < b.priority;
                                    return a.seq > b.seq;  // prefer dropping older if tied? Keep newer!
                                  });
    if (worst == queue_.end() || item.priority < worst->priority) {
      return false;
    }
    queue_.erase(worst);
  }
  queue_.push_back(std::move(item));
  // Sort descending by priority, ascending by seq (FIFO within same priority)
  std::stable_sort(queue_.begin(), queue_.end(),
                   [](const NotificationItem& a, const NotificationItem& b) {
                     if (a.priority != b.priority) {
                       return static_cast<uint8_t>(a.priority) > static_cast<uint8_t>(b.priority);
                     }
                     return a.seq < b.seq;
                   });
  return true;
}

void MorseDotScheduler::set_manual_dots(uint8_t mask) {
  playback_.running = false;
  queue_.clear();
  for (int i = 0; i < kNumDots; ++i) {
    request_dot_lit(i, ((mask >> i) & 1U) != 0);
  }
}

void MorseDotScheduler::set_progress_percent(uint8_t percent, const std::string& label) {
  progress_pct_ = std::min<uint8_t>(percent, 100);
  if (!label.empty()) {
    progress_label_ = label;
  }
  if (mode_ == Mode::PROGRESS_BAR) {
    apply_progress_dots(progress_pct_);
  }
}

void MorseDotScheduler::start_pomodoro(uint32_t work_sec, uint32_t break_sec) {
  pomodoro_.phase = PomodoroPhase::WORK;
  pomodoro_.work_sec = std::max<uint32_t>(work_sec, 10);
  pomodoro_.break_sec = std::max<uint32_t>(break_sec, 5);
  pomodoro_.elapsed_sec = 0;
  pomodoro_ms_accum_ = 0;
  mode_ = Mode::PROGRESS_BAR;
  set_progress_percent(0, "Pomodoro Work");
}

void MorseDotScheduler::stop_pomodoro() {
  pomodoro_.phase = PomodoroPhase::IDLE;
  pomodoro_.elapsed_sec = 0;
  pomodoro_ms_accum_ = 0;
}

bool MorseDotScheduler::trigger_test_up() {
  if (cfg_.muted) {
    return false;
  }
  NotificationItem item;
  item.source = "hardware_test";
  item.event_type = "test_up";
  item.text = "UP";
  item.pattern_mask = 0b01111111;  // All 7 cells latch bright (Phase 1 UP demo: ..- .--.)
  item.priority = Priority::HIGH;
  item.sound = true;
  return enqueue(std::move(item));
}

void MorseDotScheduler::request_dot_lit(int idx, bool lit) {
  if (idx < 0 || idx >= kNumDots) return;
  desired_lit_[idx] = lit;
}

void MorseDotScheduler::park_all_dots_black() {
  for (int i = 0; i < kNumDots; ++i) {
    desired_lit_[i] = false;
  }
}

void MorseDotScheduler::apply_progress_dots(uint8_t pct) {
  int lit_count = static_cast<int>(std::lround((static_cast<double>(pct) / 100.0) * kNumDots));
  lit_count = std::clamp(lit_count, 0, kNumDots);
  for (int i = 0; i < kNumDots; ++i) {
    request_dot_lit(i, i < lit_count);
  }
}

void MorseDotScheduler::start_next_queued() {
  if (queue_.empty()) {
    return;
  }
  NotificationItem next = std::move(queue_.front());
  queue_.erase(queue_.begin());

  playback_.item = next;
  playback_.steps = encode_morse_steps(next.text);
  playback_.step_idx = 0;
  playback_.step_elapsed_ms = 0;
  playback_.mark_cursor = 0;
  playback_.running = !playback_.steps.empty();
  active_text_ = next.text;
  active_morse_ = encode_morse_string(next.text);

  // Clear flip-dots before rolling out new Morse message
  park_all_dots_black();
  if (!playback_.running && next.pattern_mask != 0) {
    set_manual_dots(next.pattern_mask);
  }
}

void MorseDotScheduler::update_servo_stagger(uint32_t dt_ms) {
  since_last_servo_start_ms_ += dt_ms;

  // 1. Advance active animations
  int active_count = 0;
  for (int i = 0; i < kNumDots; ++i) {
    if (!anims_[i].active) continue;
    anims_[i].elapsed_ms += dt_ms;
    float t = static_cast<float>(anims_[i].elapsed_ms) / static_cast<float>(cfg_.flip_duration_ms);
    if (t >= 1.0f) {
      dots_[i].current_deg = anims_[i].target_deg;
      dots_[i].target_deg = anims_[i].target_deg;
      dots_[i].lit = (anims_[i].target_deg < 90.0f);
      dots_[i].moving = false;
      anims_[i].active = false;
    } else {
      dots_[i].current_deg = ease_servo_angle(anims_[i].start_deg, anims_[i].target_deg, t);
      dots_[i].moving = true;
      ++active_count;
    }
  }

  // 2. Start pending servo flips respecting max_concurrent_flips & stagger_ms
  for (int i = 0; i < kNumDots; ++i) {
    if (active_count >= cfg_.max_concurrent_flips) break;
    if (since_last_servo_start_ms_ < cfg_.stagger_ms) break;
    if (anims_[i].active) continue;

    float want_deg = desired_lit_[i] ? kFrontLitDeg : kBackRestDeg;
    if (std::fabs(dots_[i].current_deg - want_deg) > 1.0f) {
      anims_[i].active = true;
      anims_[i].start_deg = dots_[i].current_deg;
      anims_[i].target_deg = want_deg;
      anims_[i].elapsed_ms = 0;
      dots_[i].target_deg = want_deg;
      dots_[i].moving = true;
      since_last_servo_start_ms_ = 0;
      ++active_count;
      ++total_flips_;
    }
  }

  if (active_count > 0) {
    servo_idle_ms_ = 0;
  } else {
    servo_idle_ms_ += dt_ms;
  }
}

HardwareOutputs MorseDotScheduler::tick(uint32_t dt_ms) {
  HardwareOutputs out{};

  // Determine Night DND status (explicit mode OR automatic schedule window)
  bool auto_dnd = is_in_dnd_window(cfg_.dnd, wall_hour_, wall_minute_);
  dnd_active_ = (mode_ == Mode::NIGHT_DND) || auto_dnd;

  // Check if critical override is permitted during DND
  bool critical_override = dnd_active_ && cfg_.dnd.allow_critical && !cfg_.muted &&
                           ((playback_.running && playback_.item.priority == Priority::CRITICAL) ||
                            (!queue_.empty() && queue_.front().priority == Priority::CRITICAL));

  if ((dnd_active_ && !critical_override) || cfg_.muted) {
    if (dnd_active_ && !critical_override) {
      // Park dots to matte black during Night DND
      park_all_dots_black();
      playback_.running = false;
    }
    buzzer_remain_ms_ = 0;
    buzzer_freq_hz_ = 0;
  } else {
    // Active operation by mode
    if (mode_ == Mode::MORSE_CLOCK) {
      int cur_min = wall_hour_ * 60 + wall_minute_;
      if (cur_min != last_clock_broadcast_min_ && !playback_.running && queue_.empty()) {
        last_clock_broadcast_min_ = cur_min;
        NotificationItem clk;
        clk.source = "morse_clock";
        clk.event_type = "time_tick";
        clk.text = format_clock_text(wall_hour_, wall_minute_);
        clk.priority = Priority::LOW;
        clk.sound = cfg_.buzzer_enabled;
        enqueue(std::move(clk));
      }
    } else if (mode_ == Mode::PROGRESS_BAR && pomodoro_.phase != PomodoroPhase::IDLE) {
      pomodoro_ms_accum_ += dt_ms;
      while (pomodoro_ms_accum_ >= 1000) {
        pomodoro_ms_accum_ -= 1000;
        ++pomodoro_.elapsed_sec;
        uint32_t dur = (pomodoro_.phase == PomodoroPhase::WORK) ? pomodoro_.work_sec : pomodoro_.break_sec;
        uint8_t pct = static_cast<uint8_t>(std::min<uint32_t>(100, (pomodoro_.elapsed_sec * 100U) / dur));
        set_progress_percent(pct);
        if (pomodoro_.elapsed_sec >= dur) {
          pomodoro_.elapsed_sec = 0;
          if (pomodoro_.phase == PomodoroPhase::WORK) {
            ++pomodoro_.completed_cycles;
            pomodoro_.phase = PomodoroPhase::SHORT_BREAK;
            set_progress_percent(0, "Pomodoro Break");
          } else {
            pomodoro_.phase = PomodoroPhase::WORK;
            set_progress_percent(0, "Pomodoro Work");
          }
        }
      }
    }

    // Advance Morse playback queue
    if (!playback_.running && !queue_.empty()) {
      start_next_queued();
    }

    if (playback_.running) {
      uint16_t unit = morse_unit_ms(cfg_.wpm);
      const auto& step = playback_.steps[playback_.step_idx];
      uint32_t step_dur = static_cast<uint32_t>(step.units) * unit;

      if (playback_.step_elapsed_ms == 0 && step.is_mark) {
        if (playback_.mark_cursor >= kNumDots) {
          // Rolling 7-dot page wrap for long messages
          park_all_dots_black();
          playback_.mark_cursor = 0;
        }
        request_dot_lit(playback_.mark_cursor, true);
        ++playback_.mark_cursor;
        if (playback_.item.sound && cfg_.buzzer_enabled) {
          buzzer_freq_hz_ = (step.symbol == MorseSymbol::DIT) ? 690 : 620;
          buzzer_remain_ms_ = step_dur;
        }
      }

      playback_.step_elapsed_ms += dt_ms;
      if (playback_.step_elapsed_ms >= step_dur) {
        playback_.step_elapsed_ms = 0;
        ++playback_.step_idx;
        if (playback_.step_idx >= playback_.steps.size()) {
          playback_.running = false;
          if (playback_.item.pattern_mask != 0) {
            for (int i = 0; i < kNumDots; ++i) {
              request_dot_lit(i, ((playback_.item.pattern_mask >> i) & 1U) != 0);
            }
          }
        }
      }
    }
  }

  // Advance physical servo transitions (even when entering DND so dots actually finish parking before rail cut)
  if (!cfg_.muted) {
    update_servo_stagger(dt_ms);
  }

  // Decay buzzer timer
  if (buzzer_remain_ms_ > dt_ms) {
    buzzer_remain_ms_ -= dt_ms;
  } else {
    buzzer_remain_ms_ = 0;
    buzzer_freq_hz_ = 0;
  }

  // Populate hardware outputs
  int moving_now = 0;
  bool any_pending = false;
  for (int i = 0; i < kNumDots; ++i) {
    out.dot_angles_deg[i] = dots_[i].current_deg;
    if (dots_[i].moving) ++moving_now;
    float want_deg = desired_lit_[i] ? kFrontLitDeg : kBackRestDeg;
    if (std::fabs(dots_[i].current_deg - want_deg) > 1.0f) any_pending = true;
  }

  // Cut +5V_SERVO rail & disable PCA9685 OE# when muted or idle > 600ms (zero servo buzz & low standby power)
  bool need_servo_rail = (!cfg_.muted) && (moving_now > 0 || any_pending || servo_idle_ms_ < 600);
  out.servo_power_en = need_servo_rail;
  out.pca_oe_disable = !need_servo_rail;
  out.buzzer_freq_hz = (cfg_.muted || (dnd_active_ && !critical_override)) ? 0 : buzzer_freq_hz_;
  out.dnd_active = dnd_active_;
  out.est_current_ma = static_cast<uint16_t>(
      45 + (need_servo_rail ? 35 : 0) + moving_now * 280 + (out.buzzer_freq_hz > 0 ? 15 : 0));

  return out;
}

}  // namespace morsedot
