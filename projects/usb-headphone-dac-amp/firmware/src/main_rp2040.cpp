/**
 * HiFiDesk DAC — RP2040 Hardware Firmware Target (Pico SDK + TinyUSB + PIO I2S)
 *
 * Pin Mapping (matches hardware/kicad/hifidesk-dac.kicad_sch):
 *   GPIO 2..4   : I2S In from SA9123L (BCK, LRCK, DATA)
 *   GPIO 6..8   : I2S Out to PCM5102A (BCK, LRCK, DATA via 33R damping R3..R5)
 *   GPIO 9      : DAC_XSMT (PCM5102A soft-mute active-high)
 *   GPIO 10     : RELAY_EN (OMRON G6K-2F-Y-DC5 anti-pop relay via Q1 MMBT3904)
 *   GPIO 12..15 : LED1..LED4 (48k Blue, 96k Cyan, 192k Amber, 384k/EQ Magenta)
 *   GPIO 16..17 : SA9123L I2C Control (SDA, SCL)
 *   GPIO 18..19 : Sample-rate sense bits (SR_BIT0, SR_BIT1)
 */

#ifdef PICO_BUILD

#include <cstdint>
#include "device_state.hpp"
#include "hardware/gpio.h"
#include "pico/stdlib.h"
#include "protocol.hpp"

namespace {
constexpr uint kPinDacXsmt = 9;
constexpr uint kPinRelayEn = 10;
constexpr uint kPinLed48k = 12;
constexpr uint kPinLed96k = 13;
constexpr uint kPinLed192k = 14;
constexpr uint kPinLed384k = 15;

void updateHardwareOutputs(const hifidesk::DeviceStatus& st) {
  gpio_put(kPinDacXsmt, !st.dac_soft_mute);
  gpio_put(kPinRelayEn, st.relay == hifidesk::RelayState::Active);
  gpio_put(kPinLed48k, st.sr_led == hifidesk::SampleRateLed::Rate48kBlue);
  gpio_put(kPinLed96k, st.sr_led == hifidesk::SampleRateLed::Rate96kCyan);
  gpio_put(kPinLed192k, st.sr_led == hifidesk::SampleRateLed::Rate192kAmber);
  gpio_put(kPinLed384k, st.sr_led == hifidesk::SampleRateLed::Rate384kMagenta);
}
}  // namespace

int main() {
  stdio_init_all();
  for (uint pin : {kPinDacXsmt, kPinRelayEn, kPinLed48k, kPinLed96k, kPinLed192k, kPinLed384k}) {
    gpio_init(pin);
    gpio_set_dir(pin, GPIO_OUT);
    gpio_put(pin, 0);
  }

  hifidesk::DeviceController controller(48000);
  controller.loadPreset(hifidesk::PresetSlot::Flat);

  while (true) {
    controller.tickMs(10);
    updateHardwareOutputs(controller.status());
    sleep_ms(10);
  }
}

#endif  // PICO_BUILD
