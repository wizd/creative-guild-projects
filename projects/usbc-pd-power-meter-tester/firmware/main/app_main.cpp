#include "hw_pins.hpp"
#include "ina228_math.hpp"
#include "pd_protocol.hpp"
#include "telemetry_proto.hpp"
#include "drivers/fusb302_driver.hpp"
#include "drivers/imu_orient.hpp"
#include "drivers/ina228_driver.hpp"
#include "drivers/st7789_ui.hpp"

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/usb_serial_jtag.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include <array>

static const char* kTag = "wattmeter_pd";

extern "C" void app_main(void) {
    using namespace wattmeter;

    // 1. Initialize native USB-Serial-JTAG for 100Hz binary WebSerial telemetry
    usb_serial_jtag_driver_config_t usb_cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_cfg.tx_buffer_size = 2048;
    usb_cfg.rx_buffer_size = 512;
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb_cfg));

    // 2. Initialize 400kHz I2C master bus (INA228 @ 0x40, FUSB302B @ 0x22, QMA7981 @ 0x12 / LIS3DH @ 0x18)
    i2c_master_bus_config_t i2c_cfg{};
    i2c_cfg.i2c_port = I2C_NUM_0;
    i2c_cfg.sda_io_num = static_cast<gpio_num_t>(pins::kI2cSda);
    i2c_cfg.scl_io_num = static_cast<gpio_num_t>(pins::kI2cScl);
    i2c_cfg.clk_source = I2C_CLK_SRC_DEFAULT;
    i2c_cfg.glitch_ignore_cnt = 7;
    i2c_cfg.flags.enable_internal_pullup = true;

    i2c_master_bus_handle_t i2c_bus = nullptr;
    ESP_ERROR_CHECK(i2c_new_master_bus(&i2c_cfg, &i2c_bus));

    // 3. Configure 3-way navigation jog wheel inputs (active-low with pull-ups)
    gpio_config_t jog_cfg{};
    jog_cfg.pin_bit_mask = (1ULL << pins::kJogLeft) | (1ULL << pins::kJogRight) | (1ULL << pins::kJogPress);
    jog_cfg.mode = GPIO_MODE_INPUT;
    jog_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    ESP_ERROR_CHECK(gpio_config(&jog_cfg));

    // 4. Bring up INA228, FUSB302B, IMU, and 1.14" ST7789 IPS
    drivers::Ina228Driver ina;
    drivers::Fusb302Driver fusb;
    drivers::ImuOrientationDriver imu;
    drivers::St7789Ui lcd;

    ESP_ERROR_CHECK(ina.init(i2c_bus, pins::kIna228Addr));
    ESP_ERROR_CHECK(fusb.init_passive_sniffer(i2c_bus, pins::kFusb302Addr));
    (void)imu.init(i2c_bus, pins::kQma7981Addr, pins::kLis3dhAddr);
    ESP_ERROR_CHECK(lcd.init());

    PowerAccumulator accumulator;
    accumulator.reset();

    CableEMarkerInfo cable_info{};
    std::array<DecodedPdo, 13> source_pdos{};
    size_t pdo_count = 0;
    uint8_t active_pdo_idx = 1;
    uint32_t vbus_noload_uv = 0;
    uint16_t seq = 0;
    drivers::HudPage active_page = drivers::HudPage::MAIN_DIGITS;

    ESP_LOGI(kTag, "WattMeter PD v1.0 online (100Hz WebSerial telemetry + PD 3.1 EPR sniffer)");

    TickType_t last_wake = xTaskGetTickCount();
    while (true) {
        const uint32_t now_ms = static_cast<uint32_t>(esp_timer_get_time() / 1000ULL);

        // Read 20-bit INA228 sample
        Ina228Sample sample{};
        if (ina.read_sample(sample, pins::kShuntMicroOhms) == ESP_OK) {
            accumulator.push_sample(now_ms, sample);
            if (sample.direction == FlowDirection::IDLE && sample.vbus_uv > 4500000u) {
                vbus_noload_uv = sample.vbus_uv;
            }
        }

        // Poll FUSB302B passive PD 3.0/3.1 sniffer FIFO
        PdMessageHeader pd_hdr{};
        std::array<uint32_t, 7> pd_objs{};
        size_t obj_cnt = 0;
        if (fusb.poll_rx_packet(pd_hdr, pd_objs, obj_cnt)) {
            if (pd_hdr.msg_type == 1 && obj_cnt > 0) {  // Source_Capabilities
                pdo_count = decode_source_capabilities(pd_objs.data(), obj_cnt, source_pdos.data(), source_pdos.size(), 1);
            } else if (pd_hdr.msg_type == 2 && obj_cnt > 0) {  // Request
                active_pdo_idx = static_cast<uint8_t>((pd_objs[0] >> 28) & 0x0Fu);
            } else if (pd_hdr.msg_type == 15 && obj_cnt >= 5) {  // Vendor_Defined (SOP' E-Marker ACK)
                const auto decoded_em = decode_emarker_vdos(pd_objs.data(), obj_cnt);
                if (decoded_em.present) {
                    cable_info = decoded_em;
                }
            }
        }

        // Check gravity auto-flip every 200ms (20 ticks)
        bool flipped = imu.is_flipped();
        if (seq % 20 == 0) {
            const bool prev_flip = flipped;
            flipped = imu.update_flipped_state();
            if (flipped != prev_flip) {
                lcd.set_rotation(flipped);
            }
        }

        // Build and stream 48-byte binary telemetry packet at 100Hz
        const auto stats = accumulator.stats();
        TelemetrySampleFrame frame{};
        frame.timestamp_ms = now_ms;
        frame.vbus_uv = sample.vbus_uv;
        frame.current_ua = sample.current_ua;
        frame.power_mw = sample.power_mw;
        frame.ripple_mvpp_x10 = static_cast<uint16_t>(stats.ripple_mvpp_x10 > 65535u ? 65535u : stats.ripple_mvpp_x10);
        frame.die_temp_c_x10 = sample.die_temp_c_x10;
        frame.energy_mwh = stats.energy_mwh;
        frame.charge_mah_x10 = stats.charge_mah_x10;
        frame.pd_contract_idx = active_pdo_idx;
        frame.flags = 0;
        if (sample.direction == FlowDirection::REVERSE) frame.flags |= FLAG_REVERSE_FLOW;
        if (sample.vbus_uv > 22000000u) frame.flags |= FLAG_EPR_ACTIVE;
        if (cable_info.present) frame.flags |= FLAG_EMARKER_PRESENT;
        if (cable_info.max_current_a >= 5) frame.flags |= FLAG_CABLE_5A;
        if (flipped) frame.flags |= FLAG_SCREEN_FLIPPED;
        frame.cable_mohm = estimate_cable_resistance_mohm(vbus_noload_uv, sample.vbus_uv, sample.current_ua);
        frame.seq = seq++;

        const auto encoded = encode_telemetry_frame(frame);
        (void)usb_serial_jtag_write_bytes(encoded.data(), encoded.size(), 0);

        // Refresh 1.14" IPS HUD at ~25Hz (every 4th sample)
        if ((seq & 3u) == 0) {
            (void)pdo_count;
            lcd.render_frame(active_page, sample, stats, cable_info);
        }

        vTaskDelayUntil(&last_wake, pdMS_TO_TICKS(1000 / pins::kTelemetryHz));
    }
}
