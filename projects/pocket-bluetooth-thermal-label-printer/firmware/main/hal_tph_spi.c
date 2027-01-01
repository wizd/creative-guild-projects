#include "hal_tph_spi.h"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_rom_sys.h"
#include <string.h>

static const gpio_num_t STROBE_PINS[LABELSNP_STROBE_GROUPS] = {
    PIN_TPH_STB1, PIN_TPH_STB2, PIN_TPH_STB3,
    PIN_TPH_STB4, PIN_TPH_STB5, PIN_TPH_STB6
};

/* DRV8833 1-2 phase half-step sequence for smooth 203 DPI (0.125 mm/dot) paper feed */
static const uint8_t STEP_SEQ[8][4] = {
    {1, 0, 0, 0}, {1, 0, 1, 0}, {0, 0, 1, 0}, {0, 1, 1, 0},
    {0, 1, 0, 0}, {0, 1, 0, 1}, {0, 0, 0, 1}, {1, 0, 0, 1}
};

static spi_device_handle_t s_tph_spi = NULL;
static adc_oneshot_unit_handle_t s_adc1 = NULL;
static uint8_t s_step_phase = 0U;

void hal_tph_init(void) {
    /* Configure outputs: latch, 6 strobes, VH_EN, DRV8833 pins */
    const gpio_num_t outs[] = {
        PIN_TPH_LAT, PIN_VH_EN_MCU,
        PIN_TPH_STB1, PIN_TPH_STB2, PIN_TPH_STB3, PIN_TPH_STB4, PIN_TPH_STB5, PIN_TPH_STB6,
        PIN_MOT_AIN1, PIN_MOT_AIN2, PIN_MOT_BIN1, PIN_MOT_BIN2, PIN_MOT_NSLEEP
    };
    for (size_t i = 0; i < sizeof(outs) / sizeof(outs[0]); ++i) {
        gpio_reset_pin(outs[i]);
        gpio_set_direction(outs[i], GPIO_MODE_OUTPUT);
        gpio_set_level(outs[i], outs[i] == PIN_TPH_LAT ? 1 : 0);
    }

    /* Inputs: paper sensor, lid interlock, front button */
    const gpio_num_t ins[] = { PIN_PAPER_OUT, PIN_LID_SW, PIN_BTN_FEED_PWR };
    for (size_t i = 0; i < sizeof(ins) / sizeof(ins[0]); ++i) {
        gpio_reset_pin(ins[i]);
        gpio_set_direction(ins[i], GPIO_MODE_INPUT);
        gpio_set_pull_mode(ins[i], GPIO_PULLUP_ONLY);
    }

    /* SPI2 at 8 MHz for 48-byte shift-register DMA transfer (~48 us per line) */
    spi_bus_config_t buscfg = {
        .mosi_io_num = PIN_TPH_DI,
        .miso_io_num = -1,
        .sclk_io_num = PIN_TPH_CLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = LABELSNP_LINE_BYTES
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO));

    spi_device_interface_config_t devcfg = {
        .clock_speed_hz = 8 * 1000 * 1000,
        .mode = 0,
        .spics_io_num = -1,
        .queue_size = 2
    };
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &devcfg, &s_tph_spi));

    /* ADC1 for NTC, VBAT (1:2), VH (1:4.03) */
    adc_oneshot_unit_init_cfg_t adc_cfg = { .unit_id = ADC_UNIT_1 };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&adc_cfg, &s_adc1));
    adc_oneshot_chan_cfg_t ch_cfg = { .bitwidth = ADC_BITWIDTH_12, .atten = ADC_ATTEN_DB_12 };
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_0, &ch_cfg));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_1, &ch_cfg));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(s_adc1, ADC_CHANNEL_2, &ch_cfg));

    /* LEDC PWM for front-panel Seafoam breathing ring */
    ledc_timer_config_t tcfg = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .timer_num = LEDC_TIMER_0,
        .duty_resolution = LEDC_TIMER_10_BIT,
        .freq_hz = 4000,
        .clk_cfg = LEDC_AUTO_CLK
    };
    ESP_ERROR_CHECK(ledc_timer_config(&tcfg));
    ledc_channel_config_t ccfg = {
        .gpio_num = PIN_LED_RING_PWM,
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0,
        .timer_sel = LEDC_TIMER_0,
        .duty = 0
    };
    ESP_ERROR_CHECK(ledc_channel_config(&ccfg));
}

void hal_tph_set_vh_enable(bool enable) {
    gpio_set_level(PIN_VH_EN_MCU, enable ? 1 : 0);
}

void hal_tph_read_sensors(ls_sensor_sample_t *out) {
    int raw_ntc = 2048, raw_vbat = 2300, raw_vh = 2250;
    adc_oneshot_read(s_adc1, ADC_CHANNEL_0, &raw_ntc);
    adc_oneshot_read(s_adc1, ADC_CHANNEL_1, &raw_vbat);
    adc_oneshot_read(s_adc1, ADC_CHANNEL_2, &raw_vh);

    out->ntc_adc_raw = (uint16_t)raw_ntc;
    /* 12-bit 3.3V full-scale, 1:2 divider for VBAT, 133k/33k divider for VH */
    out->vbat_mv = (uint16_t)(((uint32_t)raw_vbat * 3300U * 2U) / 4095U);
    out->vh_mv = (uint16_t)(((uint32_t)raw_vh * 3300U * 133U) / (4095U * 33U));
    out->paper_present = (gpio_get_level(PIN_PAPER_OUT) == 0);
    out->lid_closed = (gpio_get_level(PIN_LID_SW) == 1);
}

void hal_tph_shift_and_latch(const uint8_t line[LABELSNP_LINE_BYTES]) {
    spi_transaction_t t;
    memset(&t, 0, sizeof(t));
    t.length = LABELSNP_LINE_BYTES * 8U;
    t.tx_buffer = line;
    spi_device_polling_transmit(s_tph_spi, &t);

    /* Active-low latch pulse >= 200 ns */
    gpio_set_level(PIN_TPH_LAT, 0);
    esp_rom_delay_us(1);
    gpio_set_level(PIN_TPH_LAT, 1);
}

void hal_tph_fire_plan(const ls_line_plan_t *plan) {
    for (uint8_t p = 0U; p < plan->phase_count; ++p) {
        const ls_heat_phase_t *ph = &plan->phases[p];
        for (uint8_t g = 0U; g < LABELSNP_STROBE_GROUPS; ++g) {
            gpio_set_level(STROBE_PINS[g], (ph->strobe_mask & (1U << g)) ? 1 : 0);
        }
        esp_rom_delay_us(ph->pulse_us);
        for (uint8_t g = 0U; g < LABELSNP_STROBE_GROUPS; ++g) {
            gpio_set_level(STROBE_PINS[g], 0);
        }
        esp_rom_delay_us(ph->cool_us);
    }
}

void hal_motor_enable(bool enable) {
    gpio_set_level(PIN_MOT_NSLEEP, enable ? 1 : 0);
    if (!enable) {
        gpio_set_level(PIN_MOT_AIN1, 0);
        gpio_set_level(PIN_MOT_AIN2, 0);
        gpio_set_level(PIN_MOT_BIN1, 0);
        gpio_set_level(PIN_MOT_BIN2, 0);
    }
}

void hal_motor_step_dots(uint16_t dots) {
    /* 4 half-steps per 0.125 mm dot line on standard FTP-628MCL / PT48D stepper */
    for (uint16_t d = 0U; d < dots; ++d) {
        for (int hs = 0; hs < 4; ++hs) {
            s_step_phase = (uint8_t)((s_step_phase + 1U) & 7U);
            gpio_set_level(PIN_MOT_AIN1, STEP_SEQ[s_step_phase][0]);
            gpio_set_level(PIN_MOT_AIN2, STEP_SEQ[s_step_phase][1]);
            gpio_set_level(PIN_MOT_BIN1, STEP_SEQ[s_step_phase][2]);
            gpio_set_level(PIN_MOT_BIN2, STEP_SEQ[s_step_phase][3]);
            esp_rom_delay_us(650);
        }
    }
}

void hal_led_ring_set_duty(uint8_t duty_pct) {
    if (duty_pct > 100U) duty_pct = 100U;
    uint32_t duty = ((uint32_t)duty_pct * 1023U) / 100U;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
}

bool hal_button_pressed(void) {
    return gpio_get_level(PIN_BTN_FEED_PWR) == 0;
}
#endif
