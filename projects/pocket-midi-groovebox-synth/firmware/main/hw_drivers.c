#include "hw_drivers.h"
#include "board_pins.h"
#include "dsp_engine.h"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/i2s_std.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "ps_hw";
static i2s_chan_handle_t s_i2s_tx = NULL;
static i2c_master_dev_handle_t s_oled_dev = NULL;
static adc_oneshot_unit_handle_t s_adc1 = NULL;

static const gpio_num_t s_key_rows[PS_KEY_ROWS] = {
    PS_PIN_KEY_R0, PS_PIN_KEY_R1, PS_PIN_KEY_R2, PS_PIN_KEY_R3
};
static const gpio_num_t s_key_cols[PS_KEY_COLS] = {
    PS_PIN_KEY_C0, PS_PIN_KEY_C1, PS_PIN_KEY_C2, PS_PIN_KEY_C3, PS_PIN_KEY_C4
};

void ps_hw_init_all(void) {
    /* 1. MAX97220 Amp shutdown pin (start muted to prevent power-on pop) */
    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << PS_PIN_AMP_SHDN_N) | (1ULL << PS_PIN_LED_SER) |
                        (1ULL << PS_PIN_LED_SRCLK) | (1ULL << PS_PIN_LED_RCLK) |
                        (1ULL << PS_PIN_LED_OE_N),
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&out_cfg);
    gpio_set_level(PS_PIN_AMP_SHDN_N, 0);
    gpio_set_level(PS_PIN_LED_OE_N, 0);

    /* 2. Key matrix GPIOs (rows = outputs active-low, cols = pull-up inputs) */
    uint64_t row_mask = 0, col_mask = 0;
    for (int r = 0; r < PS_KEY_ROWS; ++r) row_mask |= (1ULL << s_key_rows[r]);
    for (int c = 0; c < PS_KEY_COLS; ++c) col_mask |= (1ULL << s_key_cols[c]);
    gpio_config_t r_cfg = { .pin_bit_mask = row_mask, .mode = GPIO_MODE_OUTPUT };
    gpio_config_t c_cfg = { .pin_bit_mask = col_mask, .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE };
    gpio_config(&r_cfg);
    gpio_config(&c_cfg);
    for (int r = 0; r < PS_KEY_ROWS; ++r) gpio_set_level(s_key_rows[r], 1);

    /* 3. I2S Master -> PCM5102A (44.1 kHz, 16-bit Stereo Philips I2S) */
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    chan_cfg.dma_desc_num = 6;
    chan_cfg.dma_frame_num = 128;
    ESP_ERROR_CHECK(i2s_new_channel(&chan_cfg, &s_i2s_tx, NULL));

    i2s_std_config_t std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(PS_SAMPLE_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = PS_PIN_I2S_BCK,
            .ws   = PS_PIN_I2S_WS,
            .dout = PS_PIN_I2S_DIN,
            .din  = I2S_GPIO_UNUSED,
        },
    };
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(s_i2s_tx, &std_cfg));
    ESP_ERROR_CHECK(i2s_channel_enable(s_i2s_tx));

    /* 4. I2C Master -> 1.3" SH1106 OLED @ 400 kHz */
    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PS_PIN_I2C_SDA,
        .scl_io_num = PS_PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,
    };
    i2c_master_bus_handle_t bus = NULL;
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &bus));
    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = PS_OLED_I2C_ADDR,
        .scl_speed_hz = 400000,
    };
    ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &dev_cfg, &s_oled_dev));

    /* 5. ADC1 -> Filter Cutoff (CH0), Resonance (CH1), Battery Voltage (CH2) */
    adc_oneshot_unit_init_cfg_t adc_cfg = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc_cfg, &s_adc1));
    adc_oneshot_chan_cfg_t ch_cfg = { .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12 };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_0, &ch_cfg));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_1, &ch_cfg));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_2, &ch_cfg));

    ESP_LOGI(TAG, "PocketSynth hardware drivers initialized (44.1kHz I2S + OLED + 5x4 Keys + 74HC595)");
}

void ps_hw_amp_enable(bool enable) {
    gpio_set_level(PS_PIN_AMP_SHDN_N, enable ? 1 : 0);
}

size_t ps_hw_i2s_write(const int16_t *samples, size_t num_frames) {
    size_t written = 0;
    if (s_i2s_tx) {
        i2s_channel_write(s_i2s_tx, samples, num_frames * 2 * sizeof(int16_t), &written, portMAX_DELAY);
    }
    return written / (2 * sizeof(int16_t));
}

void ps_hw_oled_flush(const ps_oled_fb_t *oled) {
    if (!s_oled_dev) return;
    uint8_t page_buf[1 + PS_OLED_W];
    page_buf[0] = 0x40;
    for (uint8_t page = 0; page < 8; ++page) {
        uint8_t cmd[4] = { 0x00, (uint8_t)(0xB0 | page), 0x02, 0x10 };
        i2c_master_transmit(s_oled_dev, cmd, sizeof(cmd), 20);
        memcpy(&page_buf[1], &oled->fb[page * PS_OLED_W], PS_OLED_W);
        i2c_master_transmit(s_oled_dev, page_buf, sizeof(page_buf), 20);
    }
}

uint32_t ps_hw_scan_keys_mask(void) {
    uint32_t mask = 0;
    for (int r = 0; r < PS_KEY_ROWS; ++r) {
        gpio_set_level(s_key_rows[r], 0);
        for (int c = 0; c < PS_KEY_COLS; ++c) {
            if (gpio_get_level(s_key_cols[c]) == 0) {
                mask |= (1u << (r * PS_KEY_COLS + c));
            }
        }
        gpio_set_level(s_key_rows[r], 1);
    }
    return mask;
}

void ps_hw_write_step_leds(uint16_t led_mask) {
    gpio_set_level(PS_PIN_LED_RCLK, 0);
    for (int b = 15; b >= 0; --b) {
        gpio_set_level(PS_PIN_LED_SRCLK, 0);
        gpio_set_level(PS_PIN_LED_SER, (led_mask >> b) & 1);
        gpio_set_level(PS_PIN_LED_SRCLK, 1);
    }
    gpio_set_level(PS_PIN_LED_RCLK, 1);
}

void ps_hw_read_adc(ps_adc_state_t *out) {
    int raw0 = 2048, raw1 = 1024, raw2 = 2400;
    if (s_adc1) {
        adc_oneshot_read(s_adc1, ADC_CHANNEL_0, &raw0);
        adc_oneshot_read(s_adc1, ADC_CHANNEL_1, &raw1);
        adc_oneshot_read(s_adc1, ADC_CHANNEL_2, &raw2);
    }
    out->cutoff_norm = (float)raw0 / 4095.0f;
    out->reso_norm   = (float)raw1 / 4095.0f;
    out->battery_volts = ((float)raw2 / 4095.0f) * 3.3f * 2.0f;
}
#else
/* Host compilation stub for non-ESP32 unit testing */
void     ps_hw_init_all(void) {}
void     ps_hw_amp_enable(bool enable) { (void)enable; }
size_t   ps_hw_i2s_write(const int16_t *samples, size_t num_frames) { (void)samples; return num_frames; }
void     ps_hw_oled_flush(const ps_oled_fb_t *oled) { (void)oled; }
uint32_t ps_hw_scan_keys_mask(void) { return 0; }
void     ps_hw_write_step_leds(uint16_t led_mask) { (void)led_mask; }
void     ps_hw_read_adc(ps_adc_state_t *out) { out->cutoff_norm = 0.72f; out->reso_norm = 0.25f; out->battery_volts = 4.05f; }
#endif
