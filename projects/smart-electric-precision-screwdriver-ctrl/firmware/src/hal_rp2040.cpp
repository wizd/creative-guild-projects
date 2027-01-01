// RP2040 Pico SDK Hardware Abstraction Layer for SpinDrive Mini
// Compiled when targeting RP2040 with Pico SDK (-DSPINDIVE_TARGET_RP2040=ON).
#ifdef PICO_BUILD

#include "hal.hpp"
#include "spindrive_config.hpp"

#include <cstdio>
#include <cstring>

#include "hardware/adc.h"
#include "hardware/flash.h"
#include "hardware/gpio.h"
#include "hardware/pwm.h"
#include "hardware/sync.h"
#include "pico/stdlib.h"

namespace spindrive {

// Store NvmRecord in the last 4 KB flash sector of the 2 MB W25Q16 flash
inline constexpr uint32_t kFlashTargetOffset = (2U * 1024U * 1024U) - FLASH_SECTOR_SIZE;

class Rp2040FlashNvm : public NvmBackend {
 public:
  bool read(uint8_t* dst, size_t len) override {
    const uint8_t* flash_ptr = reinterpret_cast<const uint8_t*>(XIP_BASE + kFlashTargetOffset);
    std::memcpy(dst, flash_ptr, len);
    return true;
  }

  bool write(const uint8_t* src, size_t len) override {
    uint8_t page[FLASH_PAGE_SIZE];
    std::memset(page, 0xFF, sizeof(page));
    std::memcpy(page, src, len);
    uint32_t ints = save_and_disable_interrupts();
    flash_range_erase(kFlashTargetOffset, FLASH_SECTOR_SIZE);
    flash_range_program(kFlashTargetOffset, page, FLASH_PAGE_SIZE);
    restore_interrupts(ints);
    return true;
  }
};

class Rp2040Hal : public HalInterface {
 public:
  void init() override {
    stdio_init_all();

    // Configure 25 kHz PWM on DRV_IN1 (GPIO2), DRV_IN2 (GPIO3), LED_RING (GPIO15)
    auto setup_pwm = [](uint8_t gpio) {
      gpio_set_function(gpio, GPIO_FUNC_PWM);
      uint slice = pwm_gpio_to_slice_num(gpio);
      pwm_config cfg = pwm_get_default_config();
      pwm_config_set_clkdiv(&cfg, 50.0f);  // 125MHz / (50 * 100) = 25 kHz
      pwm_config_set_wrap(&cfg, 99U);
      pwm_init(slice, &cfg, true);
      pwm_set_gpio_level(gpio, 0U);
    };
    setup_pwm(pins::kDrvIn1);
    setup_pwm(pins::kDrvIn2);
    setup_pwm(pins::kLedRingPwm);

    gpio_init(pins::kDrvNSleep);
    gpio_set_dir(pins::kDrvNSleep, GPIO_OUT);
    gpio_put(pins::kDrvNSleep, 0);

    for (uint8_t p : {pins::kLedT1, pins::kLedT2, pins::kLedT3}) {
      gpio_init(p);
      gpio_set_dir(p, GPIO_OUT);
      gpio_put(p, 0);
    }

    for (uint8_t p : {pins::kSwFwd, pins::kSwRev, pins::kSwMode, pins::kChgStatN}) {
      gpio_init(p);
      gpio_set_dir(p, GPIO_IN);
      gpio_pull_up(p);
    }

    adc_init();
    adc_gpio_init(pins::kAdcISense);
    adc_gpio_init(pins::kAdcVbat);
    next_tick_ = make_timeout_time_ms(1U);
  }

  ControlInputs readInputs() override {
    ControlInputs in{};
    in.sw_fwd = !gpio_get(pins::kSwFwd);
    in.sw_rev = !gpio_get(pins::kSwRev);
    in.sw_mode = !gpio_get(pins::kSwMode);
    in.charging = !gpio_get(pins::kChgStatN);

    adc_select_input(0U);
    uint16_t raw_i = adc_read();
    in.motor_current_ma = CurrentFilter::adcToMilliamps(raw_i);

    adc_select_input(1U);
    uint16_t raw_v = adc_read();
    // 1:2 voltage divider -> multiply ADC mV by 2
    in.vbat_mv = static_cast<uint16_t>((static_cast<uint32_t>(raw_v) * kAdcVrefMv * 2U) /
                                       kAdcMaxCount);
    return in;
  }

  void applyMotorOutput(const MotorOutput& out) override {
    gpio_put(pins::kDrvNSleep, out.nsleep_high ? 1 : 0);
    pwm_set_gpio_level(pins::kDrvIn1, out.in1_pwm_pct);
    pwm_set_gpio_level(pins::kDrvIn2, out.in2_pwm_pct);
  }

  void applyLedOutput(const LedOutput& out) override {
    pwm_set_gpio_level(pins::kLedRingPwm, out.ring_pwm_pct);
    gpio_put(pins::kLedT1, out.tier_led[0] ? 1 : 0);
    gpio_put(pins::kLedT2, out.tier_led[1] ? 1 : 0);
    gpio_put(pins::kLedT3, out.tier_led[2] ? 1 : 0);
  }

  bool pollUsbLine(char* buf, uint32_t max_len) override {
    int ch = getchar_timeout_us(0);
    while (ch != PICO_ERROR_TIMEOUT) {
      if (ch == '\n' || ch == '\r') {
        if (rx_len_ > 0U) {
          rx_buf_[rx_len_] = '\0';
          std::strncpy(buf, rx_buf_, max_len - 1U);
          buf[max_len - 1U] = '\0';
          rx_len_ = 0U;
          return true;
        }
      } else if (rx_len_ + 1U < sizeof(rx_buf_)) {
        rx_buf_[rx_len_++] = static_cast<char>(ch);
      }
      ch = getchar_timeout_us(0);
    }
    return false;
  }

  void writeUsbLine(const char* line) override { std::printf("%s\n", line); }

  void sleepUntilNextMs() override {
    sleep_until(next_tick_);
    next_tick_ = delayed_by_ms(next_tick_, 1U);
  }

 private:
  absolute_time_t next_tick_{};
  char rx_buf_[128]{};
  uint32_t rx_len_ = 0U;
};

}  // namespace spindrive

int main() {
  using namespace spindrive;
  Rp2040Hal hal;
  Rp2040FlashNvm flash_nvm;
  NvmStore store(flash_nvm);
  TorqueController ctrl(store);
  CdcProtocol cdc(ctrl);

  hal.init();
  ctrl.init();

  char cmd[128];
  char rsp[256];
  uint32_t tick_div = 0U;

  while (true) {
    ControlInputs in = hal.readInputs();
    ctrl.tick1ms(in);
    hal.applyMotorOutput(ctrl.motorOutput());
    hal.applyLedOutput(ctrl.ledOutput());

    if (hal.pollUsbLine(cmd, sizeof(cmd))) {
      if (cdc.handleCommand(cmd, rsp, sizeof(rsp)) > 0U) {
        hal.writeUsbLine(rsp);
      }
    }

    if (cdc.streamingEnabled() && (++tick_div >= 10U)) {
      tick_div = 0U;
      if (cdc.formatTelemetry(ctrl.telemetry(), rsp, sizeof(rsp)) > 0U) {
        hal.writeUsbLine(rsp);
      }
    }

    hal.sleepUntilNextMs();
  }
}

#endif  // PICO_BUILD
