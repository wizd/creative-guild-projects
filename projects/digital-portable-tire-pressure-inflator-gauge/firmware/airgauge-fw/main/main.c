#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "nvs_flash.h"

#include "board_pins.h"
#include "airgauge_units.h"
#include "airgauge_presets.h"
#include "airgauge_filter.h"
#include "airgauge_fsm.h"
#include "airgauge_protocol.h"

static const char *TAG = "AIRGAUGE";

typedef enum {
    LED_MODE_OFF = 0,
    LED_MODE_STEADY = 1,
    LED_MODE_STROBE = 2,
    LED_MODE_SOS = 3
} emergency_led_mode_t;

static airgauge_fsm_t g_fsm;
static airgauge_preset_store_t g_presets;
static airgauge_unit_t g_unit = AIRGAUGE_UNIT_PSI;
static emergency_led_mode_t g_led_mode = LED_MODE_OFF;
static adc_oneshot_unit_handle_t g_adc1 = NULL;
static i2c_master_bus_handle_t g_i2c_bus = NULL;
static i2c_master_dev_handle_t g_ads1115_dev = NULL;
static i2c_master_dev_handle_t g_pcf8574_dev = NULL;

static void hardware_init(void) {
    /* Fail-safe: force pump MOSFET OFF immediately on boot */
    gpio_config_t out_cfg = {
        .pin_bit_mask = (1ULL << PIN_PUMP_CTRL) | (1ULL << PIN_LCD_RST) | (1ULL << PIN_LCD_DC) | (1ULL << PIN_LCD_CS),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    gpio_config(&out_cfg);
    gpio_set_level(PIN_PUMP_CTRL, 0);

    gpio_config_t key_cfg = {
        .pin_bit_mask = (1ULL << PIN_KEY_MODE) | (1ULL << PIN_KEY_POWER),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    gpio_config(&key_cfg);

    /* Emergency LED PWM (LEDC 2kHz) */
    ledc_timer_config_t led_timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_10_BIT,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = 2000,
        .clk_cfg = LEDC_AUTO_CLK
    };
    ledc_timer_config(&led_timer);
    ledc_channel_config_t led_ch = {
        .gpio_num = PIN_LED_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0,
        .timer_sel = LEDC_TIMER_0,
        .duty = 0,
        .hpoint = 0
    };
    ledc_channel_config(&led_ch);

    /* ADC1 for redundant pressure & 3S battery voltage */
    adc_oneshot_unit_init_cfg_t adc_cfg = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc_cfg, &g_adc1));
    adc_oneshot_chan_cfg_t ch_cfg = {
        .bitwidth = ADC_BITWIDTH_12,
        .atten = ADC_ATTEN_DB_12
    };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_1, &ch_cfg));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_2, &ch_cfg));

    /* I2C0 Master for ADS1115 (0x48) & PCF8574T (0x20) */
    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &g_i2c_bus));

    i2c_device_config_t ads_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = I2C_ADDR_ADS1115,
        .scl_speed_hz = 400000
    };
    i2c_master_bus_add_device(g_i2c_bus, &ads_cfg, &g_ads1115_dev);

    i2c_device_config_t pcf_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = I2C_ADDR_PCF8574,
        .scl_speed_hz = 400000
    };
    i2c_master_bus_add_device(g_i2c_bus, &pcf_cfg, &g_pcf8574_dev);
}

static bool read_sensors(double *out_raw_kpa, double *out_vbat_v) {
    int raw_press_adc = 0;
    int raw_vbat_adc = 0;
    if (adc_oneshot_read(g_adc1, ADC_CHANNEL_1, &raw_press_adc) != ESP_OK ||
        adc_oneshot_read(g_adc1, ADC_CHANNEL_2, &raw_vbat_adc) != ESP_OK) {
        return false;
    }
    /* Convert 12-bit ADC (3.1V nominal full scale @ 12dB atten) via schematic divider ratios */
    double v_press_adc = (raw_press_adc / 4095.0) * 3.10;
    double v_sens = v_press_adc * PRESS_DIVIDER_RATIO;
    double v_bat_adc = (raw_vbat_adc / 4095.0) * 3.10;
    *out_vbat_v = v_bat_adc * VBAT_DIVIDER_RATIO;
    return airgauge_xgzp6847a_volts_to_kpa(v_sens, out_raw_kpa);
}

static void update_emergency_led(uint32_t now_ms) {
    uint32_t duty = 0;
    switch (g_led_mode) {
        case LED_MODE_STEADY:
            duty = 900;
            break;
        case LED_MODE_STROBE:
            duty = ((now_ms / 150U) % 2U == 0U) ? 1023 : 0;
            break;
        case LED_MODE_SOS: {
            /* Standard SOS rhythm over 4.8s cycle */
            uint32_t phase = (now_ms / 200U) % 24U;
            bool on = (phase == 0 || phase == 2 || phase == 4 ||
                       phase == 7 || phase == 8 || phase == 10 || phase == 11 || phase == 13 || phase == 14 ||
                       phase == 17 || phase == 19 || phase == 21);
            duty = on ? 1023 : 0;
            break;
        }
        case LED_MODE_OFF:
        default:
            duty = 0;
            break;
    }
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

static void control_task(void *arg) {
    (void)arg;
    const uint32_t tick_ms = 20; /* 50 Hz closed-loop pressure sampling & FSM */
    uint32_t telemetry_div = 0;
    char line[256];

    while (1) {
        double raw_kpa = 0.0;
        double vbat_v = 0.0;
        bool sensor_ok = read_sensors(&raw_kpa, &vbat_v);
        airgauge_fsm_tick(&g_fsm, tick_ms, raw_kpa, sensor_ok, vbat_v);

        /* Drive IRL3803S motor stage via EL817S optocoupler + TC4427A driver */
        gpio_set_level(PIN_PUMP_CTRL, g_fsm.pump_on ? 1 : 0);

        uint32_t now_ms = (uint32_t)(esp_timer_get_time() / 1000ULL);
        update_emergency_led(now_ms);

        /* Emit JSON telemetry at 5 Hz over USB-C Web Serial / BLE bridge */
        if (++telemetry_div >= 10U) {
            telemetry_div = 0;
            size_t len = airgauge_proto_format_telemetry(&g_fsm, g_unit, now_ms, line, sizeof(line));
            if (len > 0) {
                fwrite(line, 1, len, stdout);
                fflush(stdout);
            }
        }
        vTaskDelay(pdMS_TO_TICKS(tick_ms));
    }
}

void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ESP_ERROR_CHECK(nvs_flash_init());
    }

    airgauge_presets_init_factory(&g_presets);
    airgauge_fsm_init(&g_fsm, NULL);
    hardware_init();

    const airgauge_preset_t *active = airgauge_presets_active(&g_presets);
    ESP_LOGI(TAG, "AirGauge Tire Rev2.0 booted | Default preset: %s (%.1f PSI)",
             active ? active->name : "N/A",
             active ? airgauge_from_kpa(active->target_kpa, AIRGAUGE_UNIT_PSI) : 0.0);

    xTaskCreate(control_task, "airgauge_ctrl", 4096, NULL, 10, NULL);
}
