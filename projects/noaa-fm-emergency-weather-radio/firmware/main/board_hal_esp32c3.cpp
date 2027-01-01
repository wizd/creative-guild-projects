#include "board_hal_esp32c3.hpp"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#endif

namespace solaralert {

#ifdef ESP_PLATFORM
static const char *TAG = "solaralert_hal";
static adc_oneshot_unit_handle_t s_adc1 = nullptr;

static esp_err_t i2c_write_cmd(uint8_t addr, const uint8_t *cmd, size_t len) {
    return i2c_master_write_to_device(I2C_NUM_0, addr, cmd, len, pdMS_TO_TICKS(50));
}

static esp_err_t i2c_read_resp(uint8_t addr, uint8_t *buf, size_t len) {
    return i2c_master_read_from_device(I2C_NUM_0, addr, buf, len, pdMS_TO_TICKS(50));
}
#endif

void BoardHal::init() {
#ifdef ESP_PLATFORM
    /* Configure output GPIOs */
    const uint64_t out_mask =
        (1ULL << PIN_AMP_SHDN_N) | (1ULL << PIN_RADIO_RST_N) |
        (1ULL << PIN_LED_SOS_RED) | (1ULL << PIN_LED_SOS_WHT);
    gpio_config_t out_cfg{};
    out_cfg.pin_bit_mask = out_mask;
    out_cfg.mode = GPIO_MODE_OUTPUT;
    gpio_config(&out_cfg);

    /* Configure input GPIOs with internal pull-ups */
    const uint64_t in_mask =
        (1ULL << PIN_BTN_SOS_BOOT) | (1ULL << PIN_ENC_A) | (1ULL << PIN_ENC_B);
    gpio_config_t in_cfg{};
    in_cfg.pin_bit_mask = in_mask;
    in_cfg.mode = GPIO_MODE_INPUT;
    in_cfg.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&in_cfg);

    /* Shared I2C master @ 400 kHz for Si4735 + Si4707 + SSD1306 */
    i2c_config_t i2c_cfg{};
    i2c_cfg.mode = I2C_MODE_MASTER;
    i2c_cfg.sda_io_num = PIN_I2C_SDA;
    i2c_cfg.scl_io_num = PIN_I2C_SCL;
    i2c_cfg.sda_pullup_en = GPIO_PULLUP_ENABLE;
    i2c_cfg.scl_pullup_en = GPIO_PULLUP_ENABLE;
    i2c_cfg.master.clk_speed = 400000;
    i2c_param_config(I2C_NUM_0, &i2c_cfg);
    i2c_driver_install(I2C_NUM_0, i2c_cfg.mode, 0, 0, 0);

    /* Hardware reset pulse for Si4735 & Si4707 */
    gpio_set_level((gpio_num_t)PIN_RADIO_RST_N, 0);
    vTaskDelay(pdMS_TO_TICKS(10));
    gpio_set_level((gpio_num_t)PIN_RADIO_RST_N, 1);
    vTaskDelay(pdMS_TO_TICKS(20));

    /* Spotlight LEDC PWM on GPIO7 */
    ledc_timer_config_t tcfg{};
    tcfg.speed_mode = LEDC_LOW_SPEED_MODE;
    tcfg.duty_resolution = LEDC_TIMER_8_BIT;
    tcfg.timer_num = LEDC_TIMER_0;
    tcfg.freq_hz = 5000;
    tcfg.clk_cfg = LEDC_AUTO_CLK;
    ledc_timer_config(&tcfg);

    ledc_channel_config_t ccfg{};
    ccfg.gpio_num = PIN_LED_SPOT_PWM;
    ccfg.speed_mode = LEDC_LOW_SPEED_MODE;
    ccfg.channel = LEDC_CHANNEL_0;
    ccfg.timer_sel = LEDC_TIMER_0;
    ccfg.duty = 0;
    ledc_channel_config(&ccfg);

    /* ADC1 for NTC, VBAT, and 1050Hz Audio Alert tap */
    adc_oneshot_unit_init_cfg_t adc_init{ADC_UNIT_1, ADC_ULP_MODE_DISABLE};
    adc_oneshot_new_unit(&adc_init, &s_adc1);
    adc_oneshot_chan_cfg_t ch_cfg{ADC_ATTEN_DB_12, ADC_BITWIDTH_12};
    adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_0, &ch_cfg);
    adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_1, &ch_cfg);
    adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_2, &ch_cfg);

    ESP_LOGI(TAG, "SolarAlert ESP32-C3 HAL initialized");
#endif
}

bool BoardHal::tune_hardware(sa_band_t band, uint32_t freq_khz) {
#ifdef ESP_PLATFORM
    if (band == SA_BAND_NOAA_WB) {
        /* Si4707 WB_TUNE_FREQ (0x50): freq in 2.5 kHz units */
        uint16_t wb_val = (uint16_t)(freq_khz * 10U / 25U);
        uint8_t cmd[4] = {0x50, 0x00, (uint8_t)(wb_val >> 8), (uint8_t)(wb_val & 0xFF)};
        return i2c_write_cmd(I2C_ADDR_SI4707, cmd, sizeof(cmd)) == ESP_OK;
    }
    if (band == SA_BAND_FM) {
        /* Si4735 FM_TUNE_FREQ (0x20): freq in 10 kHz units */
        uint16_t fm_val = (uint16_t)(freq_khz / 10U);
        uint8_t cmd[5] = {0x20, 0x00, (uint8_t)(fm_val >> 8), (uint8_t)(fm_val & 0xFF), 0x00};
        return i2c_write_cmd(I2C_ADDR_SI4735, cmd, sizeof(cmd)) == ESP_OK;
    }
    /* Si4735 AM_TUNE_FREQ (0x40): freq in 1 kHz units */
    uint16_t am_val = (uint16_t)freq_khz;
    uint8_t cmd[6] = {0x40, 0x00, (uint8_t)(am_val >> 8), (uint8_t)(am_val & 0xFF), 0x00, 0x00};
    return i2c_write_cmd(I2C_ADDR_SI4735, cmd, sizeof(cmd)) == ESP_OK;
#else
    (void)band;
    (void)freq_khz;
    return true;
#endif
}

bool BoardHal::probe_signal(sa_band_t band, uint32_t freq_khz, sa_signal_metrics_t *out) {
    if (!out) return false;
#ifdef ESP_PLATFORM
    if (!tune_hardware(band, freq_khz)) return false;
    vTaskDelay(pdMS_TO_TICKS(35));
    uint8_t addr = (band == SA_BAND_NOAA_WB) ? I2C_ADDR_SI4707 : I2C_ADDR_SI4735;
    uint8_t cmd[2] = {(uint8_t)(band == SA_BAND_NOAA_WB ? 0x53 : (band == SA_BAND_FM ? 0x23 : 0x43)), 0x00};
    uint8_t resp[8] = {0};
    if (i2c_write_cmd(addr, cmd, sizeof(cmd)) != ESP_OK) return false;
    if (i2c_read_resp(addr, resp, sizeof(resp)) != ESP_OK) return false;
    out->valid_carrier = (resp[2] & 0x01) != 0;
    out->rssi_dbuv = (int8_t)resp[4];
    out->snr_db = (int8_t)resp[5];
    return true;
#else
    (void)band;
    (void)freq_khz;
    out->valid_carrier = false;
    out->rssi_dbuv = 0;
    out->snr_db = 0;
    return true;
#endif
}

void BoardHal::set_speaker_enabled(bool enabled) {
#ifdef ESP_PLATFORM
    gpio_set_level((gpio_num_t)PIN_AMP_SHDN_N, enabled ? 1 : 0);
#else
    (void)enabled;
#endif
}

void BoardHal::set_oled_enabled(bool enabled) {
#ifdef ESP_PLATFORM
    uint8_t cmd[2] = {0x00, (uint8_t)(enabled ? 0xAF : 0xAE)};
    i2c_write_cmd(I2C_ADDR_OLED, cmd, sizeof(cmd));
#else
    (void)enabled;
#endif
}

void BoardHal::set_sos_outputs(bool audio_on, bool red_led, bool white_led, uint8_t spotlight_pct) {
#ifdef ESP_PLATFORM
    if (audio_on) set_speaker_enabled(true);
    gpio_set_level((gpio_num_t)PIN_LED_SOS_RED, red_led ? 1 : 0);
    gpio_set_level((gpio_num_t)PIN_LED_SOS_WHT, white_led ? 1 : 0);
    uint32_t duty = (uint32_t)spotlight_pct * 255U / 100U;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
#else
    (void)audio_on;
    (void)red_led;
    (void)white_led;
    (void)spotlight_pct;
#endif
}

uint16_t BoardHal::read_vbat_mv() {
#ifdef ESP_PLATFORM
    int raw = 0;
    adc_oneshot_read(s_adc1, ADC_CHANNEL_1, &raw);
    /* 100k/100k divider -> multiply measured mV by 2 */
    return (uint16_t)((raw * 3300 * 2) / 4095);
#else
    return 3850U;
#endif
}

int16_t BoardHal::read_ntc_temp_c() {
#ifdef ESP_PLATFORM
    int raw = 2048;
    adc_oneshot_read(s_adc1, ADC_CHANNEL_0, &raw);
    /* Approximate linear NTC 10k B3950 around 25C */
    return (int16_t)(25 + ((2048 - raw) / 45));
#else
    return 25;
#endif
}

void BoardHal::read_audio_alert_frame(int16_t *pcm_out, size_t count) {
#ifdef ESP_PLATFORM
    for (size_t i = 0; i < count; ++i) {
        int raw = 2048;
        adc_oneshot_read(s_adc1, ADC_CHANNEL_2, &raw);
        pcm_out[i] = (int16_t)((raw - 2048) << 4);
        esp_rom_delay_us(125); /* 8 kHz sample interval */
    }
#else
    for (size_t i = 0; i < count; ++i) pcm_out[i] = 0;
#endif
}

bool BoardHal::is_sos_button_pressed() {
#ifdef ESP_PLATFORM
    return gpio_get_level((gpio_num_t)PIN_BTN_SOS_BOOT) == 0;
#else
    return false;
#endif
}

} // namespace solaralert
