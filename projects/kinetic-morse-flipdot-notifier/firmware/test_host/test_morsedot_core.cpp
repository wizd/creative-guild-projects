#include <cmath>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#include "morsedot/morse_encoder.hpp"
#include "morsedot/pca9685_math.hpp"
#include "morsedot/scheduler.hpp"
#include "morsedot/webhook_parser.hpp"

using namespace morsedot;

namespace {

int g_passed = 0;
int g_failed = 0;

void expect(bool cond, const std::string& msg) {
  if (!cond) {
    throw std::runtime_error(msg);
  }
}

template <typename Fn>
void run_test(const std::string& name, Fn fn) {
  try {
    fn();
    ++g_passed;
    std::cout << "[PASS] " << name << "\n";
  } catch (const std::exception& ex) {
    ++g_failed;
    std::cerr << "[FAIL] " << name << ": " << ex.what() << "\n";
  }
}

void test_morse_encoder_phase1_up() {
  expect(encode_morse_string("UP") == "..- .--.", "UP should encode to '..- .--.'");
  expect(encode_morse_string("up") == "..- .--.", "lowercase normalization failed");
  expect(encode_morse_string("SOS") == "... --- ...", "SOS mismatch");
  expect(encode_morse_string("HI 42") == ".... .. / ....- ..---", "word gap + digits mismatch");
  expect(encode_morse_string("A#B") == ".- -...", "unknown punctuation should be skipped cleanly");

  auto steps = encode_morse_steps("UP");
  int marks = 0;
  int dits = 0;
  int dahs = 0;
  int char_gaps = 0;
  for (const auto& s : steps) {
    if (s.is_mark) ++marks;
    if (s.symbol == MorseSymbol::DIT) ++dits;
    if (s.symbol == MorseSymbol::DAH) ++dahs;
    if (s.symbol == MorseSymbol::CHAR_GAP) ++char_gaps;
  }
  expect(marks == 7, "UP must produce exactly 7 physical marks matching 7 flip-dots");
  expect(dits == 4 && dahs == 3, "UP must have 4 dits (yellow) and 3 dahs (orange)");
  expect(char_gaps == 1, "UP must have 1 inter-character gap");
  expect(morse_to_dot_mask("UP") == 0b01111111, "UP dot mask must light all 7 cells");
  expect(format_clock_text(9, 5) == "09:05", "clock format mismatch");
  expect(morse_unit_ms(12) == 100, "12 WPM should be 100ms unit");
  expect(morse_unit_ms(1) == 240, "WPM lower clamp to 5 failed");
  expect(morse_unit_ms(99) == 48, "WPM upper clamp to 25 failed");
}

void test_pca9685_pwm_math() {
  expect(pca9685_prescale(25000000U, 50) == 121, "50Hz prescale should be 121");
  ServoCal cal{550, 2450, false};
  expect(angle_to_pulse_us(0.0f, cal) == 550, "0 deg pulse mismatch");
  expect(angle_to_pulse_us(90.0f, cal) == 1500, "90 deg pulse mismatch");
  expect(angle_to_pulse_us(180.0f, cal) == 2450, "180 deg pulse mismatch");
  expect(angle_to_pulse_us(-20.0f, cal) == 550, "negative angle clamp failed");
  expect(angle_to_pulse_us(220.0f, cal) == 2450, "over-180 angle clamp failed");

  ServoCal inv{550, 2450, true};
  expect(angle_to_pulse_us(0.0f, inv) == 2450, "inverted 0 deg mismatch");
  expect(angle_to_pulse_us(180.0f, inv) == 550, "inverted 180 deg mismatch");

  uint16_t ticks_90 = angle_to_pca_ticks(90.0f, cal, 50);
  expect(ticks_90 == 307, "1500us at 50Hz should be 307 ticks (got " + std::to_string(ticks_90) + ")");

  expect(std::fabs(ease_servo_angle(180.0f, 0.0f, 0.0f) - 180.0f) < 1e-4f, "ease start mismatch");
  expect(std::fabs(ease_servo_angle(180.0f, 0.0f, 0.5f) - 90.0f) < 1e-3f, "ease midpoint mismatch");
  expect(std::fabs(ease_servo_angle(180.0f, 0.0f, 1.0f) - 0.0f) < 1e-4f, "ease end mismatch");
}

void test_dnd_window_wraparound() {
  DndSchedule overnight{true, 22, 0, 8, 0, false};
  expect(is_in_dnd_window(overnight, 22, 0), "22:00 should be inside overnight DND");
  expect(is_in_dnd_window(overnight, 23, 59), "23:59 should be inside overnight DND");
  expect(is_in_dnd_window(overnight, 0, 0), "00:00 should be inside overnight DND");
  expect(is_in_dnd_window(overnight, 7, 59), "07:59 should be inside overnight DND");
  expect(!is_in_dnd_window(overnight, 8, 0), "08:00 should be outside overnight DND");
  expect(!is_in_dnd_window(overnight, 14, 30), "14:30 should be outside overnight DND");

  DndSchedule daytime{true, 13, 0, 14, 30, false};
  expect(is_in_dnd_window(daytime, 13, 15), "13:15 should be inside daytime DND");
  expect(!is_in_dnd_window(daytime, 14, 30), "14:30 should be outside daytime DND");

  DndSchedule disabled{false, 22, 0, 8, 0, false};
  expect(!is_in_dnd_window(disabled, 23, 0), "disabled DND must never trigger");
}

void test_priority_queue_and_stagger_inrush_limit() {
  DeviceConfig cfg{};
  cfg.max_concurrent_flips = 1;
  cfg.stagger_ms = 140;
  cfg.flip_duration_ms = 200;
  cfg.dnd.enabled = false;

  MorseDotScheduler sched(cfg);
  sched.set_mode(Mode::WEBHOOK_NOTIFIER);

  NotificationItem low;
  low.text = "E";
  low.priority = Priority::LOW;
  NotificationItem crit;
  crit.text = "SOS";
  crit.priority = Priority::CRITICAL;
  NotificationItem norm;
  norm.text = "OK";
  norm.priority = Priority::NORMAL;

  expect(sched.enqueue(low), "enqueue low failed");
  expect(sched.enqueue(norm), "enqueue norm failed");
  expect(sched.enqueue(crit), "enqueue crit failed");
  expect(sched.queue_size() == 3, "queue size should be 3");

  // First tick pops CRITICAL ("SOS") first
  sched.tick(20);
  expect(sched.active_text() == "SOS", "CRITICAL item must dequeue ahead of LOW/NORMAL");

  // Verify stagger: set all 7 dots manually and ensure at most 1 servo moves simultaneously
  sched.set_manual_dots(0b01111111);
  uint16_t max_current = 0;
  for (int step = 0; step < 120; ++step) {
    auto out = sched.tick(20);
    int moving = 0;
    for (const auto& d : sched.dots()) {
      if (d.moving) ++moving;
    }
    expect(moving <= 1, "inrush limiter violated: more than 1 servo moving concurrently");
    if (out.est_current_ma > max_current) max_current = out.est_current_ma;
  }
  expect(max_current <= 400, "peak current with 1 concurrent servo should stay <= 400mA");

  int lit_count = 0;
  for (const auto& d : sched.dots()) {
    if (d.lit) ++lit_count;
  }
  expect(lit_count == 7, "all 7 dots should reach lit state after staggered settle");

  // After idle > 600ms, servo 5V rail should automatically power down to save energy & eliminate hum
  HardwareOutputs idle_out{};
  for (int step = 0; step < 40; ++step) {
    idle_out = sched.tick(20);
  }
  expect(!idle_out.servo_power_en && idle_out.pca_oe_disable, "servo rail should auto-sleep when idle");
}

void test_four_operating_modes() {
  DeviceConfig cfg{};
  cfg.dnd.enabled = true;
  cfg.dnd.start_hour = 22;
  cfg.dnd.end_hour = 8;
  cfg.flip_duration_ms = 100;
  cfg.stagger_ms = 40;
  cfg.max_concurrent_flips = 2;

  MorseDotScheduler sched(cfg);
  sched.set_wall_time(10, 30);

  // Mode 1: MORSE_CLOCK
  sched.set_mode(Mode::MORSE_CLOCK);
  sched.tick(20);
  expect(sched.active_text() == "10:30", "MORSE_CLOCK should broadcast current HH:MM");

  // Mode 2: PROGRESS_BAR + Pomodoro
  sched.set_mode(Mode::PROGRESS_BAR);
  sched.set_progress_percent(72, "Build #42");
  for (int i = 0; i < 60; ++i) sched.tick(20);
  int lit = 0;
  for (const auto& d : sched.dots()) if (d.lit) ++lit;
  expect(lit == 5, "72% progress on 7 dots should light 5 dots (got " + std::to_string(lit) + ")");

  sched.start_pomodoro(10, 5);  // 10s work, 5s break
  for (int i = 0; i < 500; ++i) sched.tick(20);  // 10s elapsed
  expect(sched.pomodoro().phase == PomodoroPhase::SHORT_BREAK, "Pomodoro should transition to SHORT_BREAK");
  expect(sched.pomodoro().completed_cycles == 1, "Pomodoro completed_cycles should be 1");

  // Mode 4: NIGHT_DND automatic trigger at 23:15 parks all dots to matte black (180 deg)
  sched.set_mode(Mode::PROGRESS_BAR);
  sched.set_progress_percent(100);
  for (int i = 0; i < 60; ++i) sched.tick(20);
  sched.set_wall_time(23, 15);
  HardwareOutputs dnd_out{};
  for (int i = 0; i < 120; ++i) dnd_out = sched.tick(20);
  expect(dnd_out.dnd_active, "DND should be active at 23:15");
  expect(dnd_out.buzzer_freq_hz == 0, "Buzzer must be silent during DND");
  expect(!dnd_out.servo_power_en, "Servo 5V rail must power down once parked in DND");
  for (const auto& d : sched.dots()) {
    expect(!d.lit && std::fabs(d.current_deg - 180.0f) < 1.0f, "All dots must park to matte black (180 deg) in DND");
  }
}

void test_webhook_parser_github_and_generic() {
  auto rules = default_webhook_rules();

  // GitHub workflow_run failure
  auto gh_fail = parse_github_webhook(
      R"({"action":"completed","workflow_run":{"name":"CI","conclusion":"failure"}})", rules);
  expect(gh_fail.valid, "GitHub failure payload should parse");
  expect(gh_fail.item.event_type == "workflow_run.failure", "event_type mismatch");
  expect(gh_fail.item.text == "SOS", "CI failure should map to SOS");
  expect(gh_fail.item.priority == Priority::CRITICAL, "CI failure should be CRITICAL");

  // GitHub workflow_run success
  auto gh_ok = parse_github_webhook(
      R"({"action":"completed","workflow_run":{"name":"CI","conclusion":"success"}})", rules);
  expect(gh_ok.valid && gh_ok.item.text == "OK", "CI success should map to OK");

  // Generic mail & stock alerts
  auto mail = parse_generic_webhook(R"({"event":"mail_new","sound":true})", rules);
  expect(mail.valid && mail.item.text == "MAIL" && mail.item.pattern_mask == 0b00010101, "mail_new rule mismatch");

  auto stock_up = parse_generic_webhook(R"({"event":"stock_up","priority":"high"})", rules);
  expect(stock_up.valid && stock_up.item.text == "UP" && stock_up.item.priority == Priority::HIGH, "stock_up rule mismatch");

  auto stock_dn = parse_generic_webhook(R"({"event":"stock_down"})", rules);
  expect(stock_dn.valid && stock_dn.item.text == "DN" && stock_dn.item.pattern_mask == 0b00000111, "stock_down rule mismatch");

  // Malformed & oversized safety checks
  auto bad_json = parse_generic_webhook("not json at all", rules);
  expect(!bad_json.valid, "malformed JSON must be rejected");

  std::string huge(kMaxWebhookPayloadBytes + 64, 'a');
  auto too_big = parse_github_webhook("{" + huge + "}", rules);
  expect(!too_big.valid, "oversized payload must be rejected");
}

void test_queue_overflow_and_test_button_mute() {
  DeviceConfig cfg{};
  cfg.dnd.enabled = false;
  MorseDotScheduler sched(cfg);

  for (size_t i = 0; i < kMaxQueueDepth + 4; ++i) {
    NotificationItem it;
    it.text = "T";
    it.priority = Priority::LOW;
    sched.enqueue(it);
  }
  expect(sched.queue_size() == kMaxQueueDepth, "queue must cap at kMaxQueueDepth");

  // Critical item should still preempt when queue is full of LOW items
  NotificationItem crit;
  crit.text = "SOS";
  crit.priority = Priority::CRITICAL;
  expect(sched.enqueue(crit), "CRITICAL must preempt full LOW queue");
  expect(sched.queue_size() == kMaxQueueDepth, "queue size remains capped");

  // MUTE suppresses TEST button
  sched.set_muted(true);
  expect(!sched.trigger_test_up(), "TEST button should be suppressed while muted");
  sched.toggle_mute();
  expect(!sched.is_muted(), "toggle_mute should unmute");
  expect(sched.trigger_test_up(), "TEST button should enqueue UP when unmuted");
}

}  // namespace

int main() {
  run_test("morse_encoder_phase1_up", test_morse_encoder_phase1_up);
  run_test("pca9685_pwm_math", test_pca9685_pwm_math);
  run_test("dnd_window_wraparound", test_dnd_window_wraparound);
  run_test("priority_queue_and_stagger_inrush_limit", test_priority_queue_and_stagger_inrush_limit);
  run_test("four_operating_modes", test_four_operating_modes);
  run_test("webhook_parser_github_and_generic", test_webhook_parser_github_and_generic);
  run_test("queue_overflow_and_test_button_mute", test_queue_overflow_and_test_button_mute);

  std::cout << "\nSummary: " << g_passed << " passed, " << g_failed << " failed.\n";
  return g_failed == 0 ? 0 : 1;
}
