/**
 * StudyFocus Flip — RP2040 Firmware Entrypoint (Pico SDK).
 *
 * Bridges the hardware-independent core modules (OrientationTracker, FocusTimerFsm,
 * SessionStore, Protocol) with RP2040 peripherals:
 *   - LIS3DH 3-axis accelerometer on I2C0 (25Hz low-power + INT1 6D wake)
 *   - DRV2605L LRA linear resonant actuator driver on I2C0
 *   - 1.28" Circular GC9A01 SPI0 display with 0/90/180/270-deg MADCTL rotation
 *   - MLT-5020 passive buzzer PWM + MSK12C02 hardware mute slide switch
 *   - W25Q16 4KB Flash sector persistence for 200 recent focus sessions
 *   - USB-CDC serial JSON protocol for StudyFocus Web companion app
 */

#include "core/orientation.hpp"
#include "core/protocol.hpp"
#include "core/session_store.hpp"
#include "core/timer_fsm.hpp"
#include "hal/board_pins.hpp"

#ifdef PICO_BUILD
#include <cstdio>
#include <cstring>
#include "hardware/adc.h"
#include "hardware/flash.h"
#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "hardware/pwm.h"
#include "hardware/spi.h"
#include "hardware/sync.h"
#include "pico/stdlib.h"

namespace {

using namespace studyfocus;

void lis3dhInit() {
    // CTRL_REG1 (0x20): 25Hz low-power mode, X/Y/Z enabled (0x3F)
    const uint8_t reg1[2] = {0x20, 0x3F};
    i2c_write_blocking(i2c0, pins::kLis3dhAddr, reg1, 2, false);
    // CTRL_REG3 (0x22): Route IA1 interrupt to INT1 pin
    const uint8_t reg3[2] = {0x22, 0x40};
    i2c_write_blocking(i2c0, pins::kLis3dhAddr, reg3, 2, false);
    // CTRL_REG4 (0x23): +/-2g scale, high-res disabled for ultra-low power
    const uint8_t reg4[2] = {0x23, 0x00};
    i2c_write_blocking(i2c0, pins::kLis3dhAddr, reg4, 2, false);
    // INT1_CFG (0x30): 6D position change interrupt on all 6 faces
    const uint8_t int1_cfg[2] = {0x30, 0xFF};
    i2c_write_blocking(i2c0, pins::kLis3dhAddr, int1_cfg, 2, false);
    // INT1_THS (0x32): ~0.5g threshold
    const uint8_t int1_ths[2] = {0x32, 0x20};
    i2c_write_blocking(i2c0, pins::kLis3dhAddr, int1_ths, 2, false);
}

Vec3 lis3dhReadAccelG() {
    uint8_t reg = 0x28 | 0x80;  // Auto-increment OUT_X_L..OUT_Z_H
    uint8_t raw[6]{};
    i2c_write_blocking(i2c0, pins::kLis3dhAddr, &reg, 1, true);
    i2c_read_blocking(i2c0, pins::kLis3dhAddr, raw, 6, false);
    auto to_g = [](uint8_t lo, uint8_t hi) -> float {
        int16_t v = static_cast<int16_t>((static_cast<uint16_t>(hi) << 8) | lo);
        return static_cast<float>(v) / 16384.0f;  // +/-2g full-scale
    };
    return Vec3{to_g(raw[0], raw[1]), to_g(raw[2], raw[3]), to_g(raw[4], raw[5])};
}

void drv2605Init() {
    gpio_init(pins::kDrv2605En);
    gpio_set_dir(pins::kDrv2605En, GPIO_OUT);
    gpio_put(pins::kDrv2605En, 1);
    sleep_ms(2);
    // MODE (0x01) = 0x00 (internal trigger), FEEDBACK (0x1A) = 0xB6 (LRA mode), LIB (0x03) = 0x06 (LRA library)
    const uint8_t init_seq[][2] = {{0x01, 0x00}, {0x1A, 0xB6}, {0x03, 0x06}};
    for (const auto& cmd : init_seq) {
        i2c_write_blocking(i2c0, pins::kDrv2605Addr, cmd, 2, false);
    }
}

void drv2605Trigger(uint8_t effect_id) {
    if (effect_id == 0) return;
    const uint8_t seq[3][2] = {{0x04, effect_id}, {0x05, 0x00}, {0x0C, 0x01}};
    for (const auto& cmd : seq) {
        i2c_write_blocking(i2c0, pins::kDrv2605Addr, cmd, 2, false);
    }
}

void saveSessionsToFlash(const SessionStore& store) {
    const auto image = store.serializeToFlash();
    const uint32_t irq_state = save_and_disable_interrupts();
    flash_range_erase(pins::kFlashSessionOffset, SessionStore::kFlashSectorBytes);
    flash_range_program(pins::kFlashSessionOffset, image.data(), image.size());
    restore_interrupts(irq_state);
}

void loadSessionsFromFlash(SessionStore& store) {
    const auto* flash_ptr = reinterpret_cast<const uint8_t*>(XIP_BASE + pins::kFlashSessionOffset);
    if (!store.loadFromFlash(flash_ptr, SessionStore::kFlashSectorBytes)) {
        store.clear();
    }
}

}  // namespace

int main() {
    stdio_init_all();

    i2c_init(i2c0, 400 * 1000);
    gpio_set_function(pins::kI2c0Sda, GPIO_FUNC_I2C);
    gpio_set_function(pins::kI2c0Scl, GPIO_FUNC_I2C);
    gpio_pull_up(pins::kI2c0Sda);
    gpio_pull_up(pins::kI2c0Scl);

    gpio_init(pins::kMuteSwitch);
    gpio_set_dir(pins::kMuteSwitch, GPIO_IN);
    gpio_pull_up(pins::kMuteSwitch);

    gpio_init(pins::kUserButton);
    gpio_set_dir(pins::kUserButton, GPIO_IN);
    gpio_pull_up(pins::kUserButton);

    gpio_init(pins::kOledBacklight);
    gpio_set_dir(pins::kOledBacklight, GPIO_OUT);
    gpio_put(pins::kOledBacklight, 1);

    lis3dhInit();
    drv2605Init();

    SessionStore store;
    loadSessionsFromFlash(store);

    OrientationTracker tracker;
    FocusTimerFsm fsm;
    fsm.setSessionCallback([&](const CompletedSessionEvent& ev) {
        SessionRecord rec{};
        rec.end_epoch_sec = ev.end_epoch_sec;
        rec.elapsed_seconds = ev.elapsed_seconds;
        rec.planned_minutes = ev.planned_minutes;
        rec.face_index = static_cast<uint8_t>(ev.face);
        rec.completed = ev.completed ? 1u : 0u;
        store.append(rec);
        saveSessionsToFlash(store);
    });

    std::string rx_line;
    uint32_t last_sample_ms = 0;

    while (true) {
        const uint32_t now_ms = to_ms_since_boot(get_absolute_time());
        const uint64_t epoch_sec = now_ms / 1000u;

        // Non-blocking USB-CDC serial command intake
        int ch = getchar_timeout_us(0);
        while (ch != PICO_ERROR_TIMEOUT) {
            if (ch == '\n' || ch == '\r') {
                if (!rx_line.empty()) {
                    const std::string reply = handleProtocolCommand(rx_line, fsm, store);
                    std::printf("%s\n", reply.c_str());
                    rx_line.clear();
                }
            } else if (rx_line.size() < 256) {
                rx_line.push_back(static_cast<char>(ch));
            }
            ch = getchar_timeout_us(0);
        }

        if (now_ms - last_sample_ms >= 40) {
            last_sample_ms = now_ms;
            fsm.setHardwareMuteSwitch(gpio_get(pins::kMuteSwitch) == 0);
            const Vec3 accel = lis3dhReadAccelG();
            const OrientationUpdate orient = tracker.update(accel, now_ms);
            AlertOutputs alert{};
            if (orient.face_changed) {
                alert = fsm.onFaceLocked(orient.locked_face, now_ms, epoch_sec);
            } else {
                alert = fsm.tick(now_ms, epoch_sec);
            }
            gpio_put(pins::kOledBacklight, alert.display_on ? 1 : 0);
            if (alert.haptic_pulse) {
                drv2605Trigger(alert.haptic_effect_id);
            }
        }
        sleep_ms(10);
    }
    return 0;
}
#endif
