#include "power_mgr.hpp"

#include <algorithm>

namespace meshdeck::power {

namespace {

struct VoltPoint {
  uint16_t mv;
  uint8_t pct;
};

// Typical flat-top 18650 Li-Ion discharge curve under light load
constexpr VoltPoint kCurve[] = {
    {4200, 100}, {4120, 95}, {4040, 88}, {3950, 78}, {3860, 66},
    {3780, 52},  {3720, 38}, {3650, 24}, {3560, 12}, {3450, 5}, {3250, 0},
};

}  // namespace

uint8_t battery_mv_to_soc(uint16_t mv) {
  if (mv >= kCurve[0].mv) return 100;
  constexpr std::size_t n = sizeof(kCurve) / sizeof(kCurve[0]);
  if (mv <= kCurve[n - 1].mv) return 0;
  for (std::size_t i = 0; i + 1 < n; ++i) {
    if (mv <= kCurve[i].mv && mv >= kCurve[i + 1].mv) {
      uint32_t span_v = kCurve[i].mv - kCurve[i + 1].mv;
      uint32_t span_p = kCurve[i].pct - kCurve[i + 1].pct;
      uint32_t pos = mv - kCurve[i + 1].mv;
      return static_cast<uint8_t>(kCurve[i + 1].pct + (pos * span_p) / span_v);
    }
  }
  return 0;
}

SleepDecision evaluate_power_state(
    uint32_t idle_ms,
    uint32_t sleep_timeout_s,
    uint32_t next_beacon_s,
    uint16_t battery_mv,
    bool usb_connected) {
  SleepDecision d{};
  if (!usb_connected && battery_mv <= 3250) {
    d.target_state = PowerState::CriticalShutdown;
    d.keep_lora_rx_duty = false;
    d.wake_on_dio1 = false;
    d.wake_on_kbd = false;
    d.wake_on_sos = false;
    return d;
  }
  if (usb_connected || idle_ms < sleep_timeout_s * 1000U / 2U) {
    d.target_state = PowerState::Active;
    d.keep_lora_rx_duty = true;
    return d;
  }
  if (idle_ms < sleep_timeout_s * 1000U) {
    d.target_state = PowerState::LightSleepRx;
    d.keep_lora_rx_duty = true;
    d.wake_timer_s = next_beacon_s;
    return d;
  }
  d.target_state = PowerState::DeepSleep;
  d.keep_lora_rx_duty = true;  // SX1262 RX duty-cycle mode + DIO1 ext1 wakeup
  d.wake_timer_s = std::max<uint32_t>(10U, next_beacon_s);
  return d;
}

double estimate_runtime_hours(
    double capacity_mah,
    double active_fraction,
    double tx_fraction) {
  // Average current budget (mA):
  // Deep sleep ESP32-S3 (0.04mA) + SX1262 RX duty-cycle avg (0.85mA) + SY8089 Iq (0.06mA) ≈ 0.95 mA
  // Active typing / E-Ink partial refresh ≈ 42 mA; SX1262 +22dBm TX ≈ 125 mA
  double af = std::clamp(active_fraction, 0.0, 1.0);
  double tf = std::clamp(tx_fraction, 0.0, 1.0 - af);
  double sf = std::max(0.0, 1.0 - af - tf);
  double avg_ma = sf * 0.95 + af * 42.0 + tf * 125.0;
  return capacity_mah / avg_ma;
}

}  // namespace meshdeck::power
