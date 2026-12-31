#pragma once

#include <cstdint>

namespace meshdeck::power {

enum class PowerState : uint8_t {
  Active,
  LightSleepRx,
  DeepSleep,
  CriticalShutdown,
};

enum class WakeReason : uint8_t {
  None,
  LoraDio1Rx,
  KeyboardPress,
  SosButton,
  RtcBeaconTimer,
  UsbVbus,
};

struct SleepDecision {
  PowerState target_state = PowerState::Active;
  uint32_t wake_timer_s = 0;
  bool keep_lora_rx_duty = false;
  bool wake_on_dio1 = true;
  bool wake_on_kbd = true;
  bool wake_on_sos = true;
};

// Estimate 18650 Li-Ion SoC (0..100%) from filtered cell voltage in mV
uint8_t battery_mv_to_soc(uint16_t mv);

// Decide power state transition given idle time, battery voltage, and config
SleepDecision evaluate_power_state(
    uint32_t idle_ms,
    uint32_t sleep_timeout_s,
    uint32_t next_beacon_s,
    uint16_t battery_mv,
    bool usb_connected);

// Estimate runtime hours on a 3200mAh 18650 cell given duty parameters
double estimate_runtime_hours(
    double capacity_mah,
    double active_fraction,
    double tx_fraction);

}  // namespace meshdeck::power
