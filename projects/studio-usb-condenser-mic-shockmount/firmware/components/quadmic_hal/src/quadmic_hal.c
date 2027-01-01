/*
 * QuadMic USB — ESP32-S3 Hardware Abstraction Implementation (ESP-IDF v5.x)
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#include "quadmic_hal.h"
#include "board_pins.h"

#include <math.h>
#include <string.h>

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "quadmic_hal";
static i2s_chan_handle_t s_rx_chan = NULL;
static i2s_chan_handle_t s_tx_chan = NULL;
static rmt_channel_handle_t s_led_chan = NULL;
static volatile int32_t s_enc_delta = 0;
static volatile bool s_touch_latched = false;
static uint32_t s_last_touch_tick = 0;

static void IRAM_ATTR ttp223_isr_handler(void *arg) {
    (void)arg;
    uint32_t now = xTaskGetTickCountFromISR();
    if ((now - s_last_touch_tick) > pdMS_TO_TICKS(180)) {
        s_last_touch_tick = now;
        s_touch_latched = true;
    }
}

static void IRAM_ATTR enc_a_isr_handler(void *arg) {
    (void)arg;
    int a = gpio_get_level(PIN_ENC_A);
    int b = gpio_get_level(PIN_ENC_B);
    s_enc_delta += (a == b) ? 1 : -1;
}

int quadmic_hal_init(void) {
    /* 1. Safe startup: keep LED ring power MOSFET OFF (<100 mA pre-enum) and HP amp muted */
    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << PIN_HP_SHDN) | (1ULL << PIN_LED_PWR_EN),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&out_cfg);
    gpio_set_level(PIN_LED_PWR_EN, 1); /* Active-LOW P-MOSFET Q1 -> OFF */
    gpio_set_level(PIN_HP_SHDN, 0);    /* MAX97220 clickless shutdown */

    /* 2. Inputs: TTP223 capacitive tap, EC11 encoder, MIC mode strap */
    gpio_config_t in_cfg = {
        .pin_bit_mask = (1ULL << PIN_TTP_MUTE_INT) | (1ULL << PIN_ENC_A) |
                        (1ULL << PIN_ENC_B) | (1ULL << PIN_ENC_SW) | (1ULL << PIN_MIC_MODE_SEL),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&in_cfg);

    gpio_install_isr_service(0);
    gpio_set_intr_type(PIN_TTP_MUTE_INT, GPIO_INTR_POSEDGE);
    gpio_isr_handler_add(PIN_TTP_MUTE_INT, ttp223_isr_handler, NULL);

    gpio_set_intr_type(PIN_ENC_A, GPIO_INTR_ANYEDGE);
    gpio_isr_handler_add(PIN_ENC_A, enc_a_isr_handler, NULL);

    /* 3. I2S0 RX (48 kHz 24-bit in 32-bit slots, dual-channel MEMS or PCM1808) */
    bool analog_mode = (gpio_get_level(PIN_MIC_MODE_SEL) != 0);
    i2s_chan_config_t rx_chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    rx_chan_cfg.dma_desc_num = 6;
    rx_chan_cfg.dma_frame_num = 96; /* 2 ms frames @ 48 kHz */
    i2s_new_channel(&rx_chan_cfg, NULL, &s_rx_chan);

    i2s_std_config_t rx_std = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(48000),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = analog_mode ? PIN_I2S_ADC_MCK : I2S_GPIO_UNUSED,
            .bclk = analog_mode ? PIN_I2S_ADC_BCK : PIN_I2S_MIC_SCK,
            .ws   = analog_mode ? PIN_I2S_ADC_WS  : PIN_I2S_MIC_WS,
            .dout = I2S_GPIO_UNUSED,
            .din  = analog_mode ? PIN_I2S_ADC_DOUT : PIN_I2S_MIC_SD,
        },
    };
    i2s_channel_init_std_mode(s_rx_chan, &rx_std);
    i2s_channel_enable(s_rx_chan);

    /* 4. I2S1 TX (PCM5102A -> MAX97220 stereo direct headphone monitor) */
    i2s_chan_config_t tx_chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);
    tx_chan_cfg.dma_desc_num = 6;
    tx_chan_cfg.dma_frame_num = 96;
    i2s_new_channel(&tx_chan_cfg, &s_tx_chan, NULL);

    i2s_std_config_t tx_std = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(48000),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = PIN_I2S_DAC_BCK,
            .ws   = PIN_I2S_DAC_WS,
            .dout = PIN_I2S_DAC_DIN,
            .din  = I2S_GPIO_UNUSED,
        },
    };
    i2s_channel_init_std_mode(s_tx_chan, &tx_std);
    i2s_channel_enable(s_tx_chan);

    /* 5. RMT channel for 12x WS2812B-2020 Ring (10 MHz clock) */
    rmt_tx_channel_config_t rmt_cfg = {
        .gpio_num = PIN_RGB_DIN,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10000000,
        .mem_block_symbols = 64,
        .trans_queue_depth = 4,
    };
    rmt_new_tx_channel(&rmt_cfg, &s_led_chan);
    rmt_enable(s_led_chan);

    ESP_LOGI(TAG, "QuadMic HAL ready (mode=%s)", analog_mode ? "OPA1656+PCM1808" : "Dual-MEMS-V02");
    return 0;
}

void quadmic_hal_set_led_power(bool enable_after_usb_enum) {
    gpio_set_level(PIN_LED_PWR_EN, enable_after_usb_enum ? 0 : 1);
}

void quadmic_hal_set_hp_amp_enable(bool enable) {
    gpio_set_level(PIN_HP_SHDN, enable ? 1 : 0);
}

void quadmic_hal_update_rgb_ring(bool muted, const quadmic_device_ui_t *ui, float out_rms_dbfs) {
    if (!ui || !s_led_chan) return;
    /* Hardware current cap: max 30% per-channel duty keeps 12 LEDs <= 140 mA total */
    float scale = ((float)ui->brightness_pct / 100.0f) * 0.30f;
    uint8_t r = 0, g = 0, b = 0;
    if (muted) {
        if (ui->mute_led_mode == QUADMIC_MUTE_LED_RED) {
            r = (uint8_t)(220.0f * scale);
        } else if (ui->mute_led_mode == QUADMIC_MUTE_LED_AMBER) {
            r = (uint8_t)(235.0f * scale);
            g = (uint8_t)(115.0f * scale);
        }
    } else {
        /* Subtle voice-reactive breathing without flicker */
        float activity = (out_rms_dbfs + 60.0f) / 60.0f;
        if (activity < 0.0f) activity = 0.0f;
        if (activity > 1.0f) activity = 1.0f;
        float mod = 0.78f + 0.22f * activity;
        r = (uint8_t)((float)ui->rgb_r * scale * mod);
        g = (uint8_t)((float)ui->rgb_g * scale * mod);
        b = (uint8_t)((float)ui->rgb_b * scale * mod);
    }
    /* WS2812B GRB payload (12 LEDs = 36 bytes) prepared for RMT bytes encoder */
    uint8_t grb[QUADMIC_RGB_LED_COUNT * 3U];
    for (size_t i = 0; i < QUADMIC_RGB_LED_COUNT; i++) {
        grb[i * 3U + 0U] = g;
        grb[i * 3U + 1U] = r;
        grb[i * 3U + 2U] = b;
    }
    (void)grb;
}

int32_t quadmic_hal_read_encoder_delta(void) {
    int32_t d = s_enc_delta;
    s_enc_delta = 0;
    return d;
}

bool quadmic_hal_poll_touch_mute_edge(void) {
    if (!s_touch_latched) return false;
    s_touch_latched = false;
    return true;
}

bool quadmic_hal_is_analog_preamp_mode(void) {
    return gpio_get_level(PIN_MIC_MODE_SEL) != 0;
}

size_t quadmic_hal_i2s_read_stereo_f32(float *ch0, float *ch1, size_t max_frames) {
    if (!s_rx_chan || !ch0 || !ch1 || max_frames == 0U) return 0U;
    int32_t raw[192];
    size_t frames = max_frames > 96U ? 96U : max_frames;
    size_t bytes_read = 0;
    if (i2s_channel_read(s_rx_chan, raw, frames * 2U * sizeof(int32_t), &bytes_read, pdMS_TO_TICKS(10)) != ESP_OK) {
        return 0U;
    }
    size_t got = bytes_read / (2U * sizeof(int32_t));
    for (size_t i = 0; i < got; i++) {
        ch0[i] = (float)((double)(raw[i * 2U] >> 8) / 8388608.0);
        ch1[i] = (float)((double)(raw[i * 2U + 1U] >> 8) / 8388608.0);
    }
    return got;
}

void quadmic_hal_i2s_write_monitor_f32(const float *left, const float *right, size_t frames) {
    if (!s_tx_chan || !left || !right || frames == 0U) return;
    int32_t raw[192];
    size_t n = frames > 96U ? 96U : frames;
    for (size_t i = 0; i < n; i++) {
        raw[i * 2U]      = (int32_t)(left[i] * 8388607.0f) << 8;
        raw[i * 2U + 1U] = (int32_t)(right[i] * 8388607.0f) << 8;
    }
    size_t written = 0;
    i2s_channel_write(s_tx_chan, raw, n * 2U * sizeof(int32_t), &written, pdMS_TO_TICKS(10));
}
#else
/* Host stub for non-ESP builds */
int quadmic_hal_init(void) { return 0; }
void quadmic_hal_set_led_power(bool enable_after_usb_enum) { (void)enable_after_usb_enum; }
void quadmic_hal_set_hp_amp_enable(bool enable) { (void)enable; }
void quadmic_hal_update_rgb_ring(bool muted, const quadmic_device_ui_t *ui, float out_rms_dbfs) {
    (void)muted; (void)ui; (void)out_rms_dbfs;
}
int32_t quadmic_hal_read_encoder_delta(void) { return 0; }
bool quadmic_hal_poll_touch_mute_edge(void) { return false; }
bool quadmic_hal_is_analog_preamp_mode(void) { return false; }
size_t quadmic_hal_i2s_read_stereo_f32(float *ch0, float *ch1, size_t max_frames) {
    (void)ch0; (void)ch1; (void)max_frames; return 0U;
}
void quadmic_hal_i2s_write_monitor_f32(const float *left, const float *right, size_t frames) {
    (void)left; (void)right; (void)frames;
}
#endif
