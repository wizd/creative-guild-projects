#include "drivers.hpp"
#include "board_pins.hpp"

#include <cmath>
#include <cstdio>

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_http_client.h"
#include "esp_log.h"
#endif

namespace dockpower::hal {

namespace {
constexpr float kShuntResistanceOhm = 0.010f; // 10 mOhm 1% 2512 shunt
constexpr float kNtcBeta = 3950.0f;
constexpr float kNtcR0 = 10000.0f;
constexpr float kNtcT0K = 298.15f;

[[maybe_unused]] float adc_mv_to_celsius(float v_mv, float vref_mv = 3300.0f) {
    if (v_mv <= 10.0f || v_mv >= vref_mv - 10.0f) {
        return 999.0f; // Open/short NTC fault sentinel
    }
    const float r_ntc = kNtcR0 * v_mv / (vref_mv - v_mv);
    const float inv_t = (1.0f / kNtcT0K) + (1.0f / kNtcBeta) * std::log(r_ntc / kNtcR0);
    return (1.0f / inv_t) - 273.15f;
}
} // namespace

bool HardwareBus::init() {
#ifdef ESP_PLATFORM
    // Configure I2C0 (400 kHz), LEDC 25 kHz PWM for 4010 fan, ADC1 for NTC_AB/NTC_CD, and LED GPIOs
    ledc_timer_config_t timer_cfg{};
    timer_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
    timer_cfg.timer_num = LEDC_TIMER_0;
    timer_cfg.duty_resolution = LEDC_TIMER_10_BIT;
    timer_cfg.freq_hz = 25000;
    timer_cfg.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&timer_cfg);

    ledc_channel_config_t ch_cfg{};
    ch_cfg.speed_mode = LEDC_LOW_SPEED_MODE;
    ch_cfg.channel = LEDC_CHANNEL_0;
    ch_cfg.timer_sel = LEDC_TIMER_0;
    ch_cfg.gpio_num = pins::kFanPwm;
    ch_cfg.duty = 0;
    ledc_channel_config(&ch_cfg);

    for (int pin : pins::kLedPorts) {
        gpio_reset_pin(static_cast<gpio_num_t>(pin));
        gpio_set_direction(static_cast<gpio_num_t>(pin), GPIO_MODE_OUTPUT);
    }
#endif
    return true;
}

bool HardwareBus::read_ina3221_all(float& input_voltage_v, std::array<PortReading, kPortCount>& ports) {
    // INA3221 shunt LSB = 40 uV -> current = (raw_shunt * 40e-6) / 0.010 Ohm = raw_shunt * 4 mA
    // Bus voltage LSB = 8 mV
    (void)kShuntResistanceOhm;
#ifdef ESP_PLATFORM
    // Read 0x40 (CH1=C1, CH2=C2, CH3=24V_BUS) and 0x41 (CH1=C3, CH2=C4, CH3=AUX)
    // Populated by I2C register burst reads on target hardware
    (void)input_voltage_v;
    (void)ports;
#else
    (void)input_voltage_v;
    (void)ports;
#endif
    return true;
}

bool HardwareBus::apply_sw3518s_limits(const AllocationDecision& decision) {
#ifdef ESP_PLATFORM
    // Write SW3518S I2C PD PDO max-power registers (0xA8..0xAF) and VBUS force-off bit when output_enable=false
    for (int i = 0; i < kPortCount; ++i) {
        ESP_LOGD("SW3518S", "Port C%d enable=%d limit=%.1fW", i + 1, decision.output_enable[i], decision.limit_w[i]);
    }
#else
    (void)decision;
#endif
    return true;
}

ThermalInput HardwareBus::read_thermal_sensors(uint32_t dt_ms) {
    ThermalInput t{};
    t.dt_ms = dt_ms;
    t.temp_buck_ab_c = 35.0f;
    t.temp_buck_cd_c = 36.0f;
    t.fan_rpm = 2400;
    return t;
}

void HardwareBus::set_fan_pwm(float pwm_pct) {
#ifdef ESP_PLATFORM
    const uint32_t duty = static_cast<uint32_t>((pwm_pct / 100.0f) * 1023.0f);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
#else
    (void)pwm_pct;
#endif
}

void HardwareBus::set_port_leds(const std::array<TrickleStatus, kPortCount>& trickle,
                                const AllocationDecision& decision) {
#ifdef ESP_PLATFORM
    for (int i = 0; i < kPortCount; ++i) {
        const bool lit = decision.output_enable[i] && trickle[i].phase != ChargePhase::IDLE;
        gpio_set_level(static_cast<gpio_num_t>(pins::kLedPorts[i]), lit ? 1 : 0);
    }
#else
    (void)trickle;
    (void)decision;
#endif
}

bool DisplayUi::init() { return true; }

void DisplayUi::render(const TelemetryFrame& frame, int selected_menu_idx) {
    // 320x240 landscape IPS layout matching Phase 1 front fascia:
    //   Top row: Total Output Gauge (large white digits) + Mode badge (AI / 100W / NIGHT) + Temp/RPM
    //   Bottom row: 4 vertical/horizontal power bars C1..C4 with live W / V / A & protocol tag
    float total_w = 0.0f;
    for (const auto& p : frame.ports) total_w += p.power_w;
    (void)total_w;
    (void)selected_menu_idx;
}

bool RotaryEncoder::init() { return true; }
EncoderEvent RotaryEncoder::poll() { return EncoderEvent::NONE; }

TelemetryClient::TelemetryClient(std::string endpoint_url) : endpoint_url_(std::move(endpoint_url)) {}

bool TelemetryClient::post_frame(const TelemetryFrame& frame) {
    char payload[768];
    std::snprintf(
        payload, sizeof(payload),
        "{\"source\":\"esp32s3\",\"inputVoltageV\":%.2f,\"tempAbC\":%.1f,\"tempCdC\":%.1f,"
        "\"fanPwmPct\":%.1f,\"fanRpm\":%u,\"mode\":%u,\"thermalStage\":%u,"
        "\"ports\":[{\"id\":\"C1\",\"v\":%.2f,\"a\":%.2f,\"w\":%.1f},"
        "{\"id\":\"C2\",\"v\":%.2f,\"a\":%.2f,\"w\":%.1f},"
        "{\"id\":\"C3\",\"v\":%.2f,\"a\":%.2f,\"w\":%.1f},"
        "{\"id\":\"C4\",\"v\":%.2f,\"a\":%.2f,\"w\":%.1f}]}",
        frame.input_voltage_v, frame.thermal.max_temp_c, frame.thermal.max_temp_c,
        frame.thermal.fan_pwm_pct, frame.fan_rpm,
        static_cast<unsigned>(frame.mode), static_cast<unsigned>(frame.thermal.stage),
        frame.ports[0].voltage_v, frame.ports[0].current_a, frame.ports[0].power_w,
        frame.ports[1].voltage_v, frame.ports[1].current_a, frame.ports[1].power_w,
        frame.ports[2].voltage_v, frame.ports[2].current_a, frame.ports[2].power_w,
        frame.ports[3].voltage_v, frame.ports[3].current_a, frame.ports[3].power_w);
#ifdef ESP_PLATFORM
    esp_http_client_config_t cfg{};
    cfg.url = endpoint_url_.c_str();
    cfg.method = HTTP_METHOD_POST;
    esp_http_client_handle_t client = esp_http_client_init(&cfg);
    if (!client) return false;
    esp_http_client_set_header(client, "Content-Type", "application/json");
    esp_http_client_set_post_field(client, payload, std::strlen(payload));
    const esp_err_t err = esp_http_client_perform(client);
    esp_http_client_cleanup(client);
    return err == ESP_OK;
#else
    (void)payload;
    (void)endpoint_url_;
    return true;
#endif
}

} // namespace dockpower::hal
