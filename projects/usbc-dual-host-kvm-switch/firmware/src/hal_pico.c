#include "kvm_config.h"
#include "kvm_hal.h"

#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "pico/stdlib.h"

static void pico_set_mux_select(kvm_host_t host) {
    gpio_put(KVM_PIN_MUX_SEL, (host == KVM_HOST_B) ? 1 : 0);
}

static void pico_set_mux_oe(bool enabled) {
    /* Active-low OE_N on TS3USB30E & HD3SS3212 */
    gpio_put(KVM_PIN_MUX_OE_N, enabled ? 0 : 1);
}

static void pico_set_hub_reset(bool in_reset) {
    /* Active-low HUB_RST_N on FE1.1s */
    gpio_put(KVM_PIN_HUB_RST_N, in_reset ? 0 : 1);
}

static void pico_set_vbus_enable(bool enabled) {
    gpio_put(KVM_PIN_VBUS_EN, enabled ? 1 : 0);
}

static void pico_set_leds(bool host_a, bool host_b, bool fault) {
    gpio_put(KVM_PIN_LED_HOST_A, host_a ? 1 : 0);
    gpio_put(KVM_PIN_LED_HOST_B, host_b ? 1 : 0);
    gpio_put(KVM_PIN_LED_FAULT, fault ? 1 : 0);
}

static bool pico_read_oc_fault(void) {
    return gpio_get(KVM_PIN_OC_FAULT_N) == 0;
}

static bool pico_read_btn_main(void) {
    return gpio_get(KVM_PIN_BTN_MAIN) == 0;
}

static bool pico_read_btn_ext(void) {
    return gpio_get(KVM_PIN_BTN_EXT) == 0;
}

static uint32_t pico_millis(void) {
    return to_ms_since_boot(get_absolute_time());
}

static void ssd1306_cmd(uint8_t cmd) {
    uint8_t pkt[2] = {0x00, cmd};
    i2c_write_blocking(i2c0, KVM_OLED_I2C_ADDR, pkt, 2, false);
}

static void pico_oled_flush(const uint8_t *fb, uint16_t len) {
    ssd1306_cmd(0x21); ssd1306_cmd(0); ssd1306_cmd(KVM_OLED_WIDTH - 1);
    ssd1306_cmd(0x22); ssd1306_cmd(0); ssd1306_cmd(KVM_OLED_PAGES - 1);
    uint8_t pkt[1 + KVM_OLED_BUF_SIZE];
    pkt[0] = 0x40;
    for (uint16_t i = 0; i < len && i < KVM_OLED_BUF_SIZE; ++i) {
        pkt[1 + i] = fb[i];
    }
    i2c_write_blocking(i2c0, KVM_OLED_I2C_ADDR, pkt, 1 + len, false);
}

void kvm_hal_pico_init(void) {
    const uint out_pins[] = {
        KVM_PIN_MUX_SEL, KVM_PIN_MUX_OE_N, KVM_PIN_HUB_RST_N,
        KVM_PIN_VBUS_EN, KVM_PIN_LED_HOST_A, KVM_PIN_LED_HOST_B, KVM_PIN_LED_FAULT
    };
    for (size_t i = 0; i < sizeof(out_pins) / sizeof(out_pins[0]); ++i) {
        gpio_init(out_pins[i]);
        gpio_set_dir(out_pins[i], GPIO_OUT);
    }

    const uint in_pins[] = {KVM_PIN_OC_FAULT_N, KVM_PIN_BTN_MAIN, KVM_PIN_BTN_EXT};
    for (size_t i = 0; i < sizeof(in_pins) / sizeof(in_pins[0]); ++i) {
        gpio_init(in_pins[i]);
        gpio_set_dir(in_pins[i], GPIO_IN);
        gpio_pull_up(in_pins[i]);
    }

    i2c_init(i2c0, 400 * 1000);
    gpio_set_function(KVM_PIN_I2C0_SDA, GPIO_FUNC_I2C);
    gpio_set_function(KVM_PIN_I2C0_SCL, GPIO_FUNC_I2C);
    gpio_pull_up(KVM_PIN_I2C0_SDA);
    gpio_pull_up(KVM_PIN_I2C0_SCL);

    /* Minimal SSD1306 128x32 initialization sequence */
    const uint8_t init_seq[] = {
        0xAE, 0xD5, 0x80, 0xA8, 0x1F, 0xD3, 0x00, 0x40,
        0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x02,
        0x81, 0x8F, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF
    };
    for (size_t i = 0; i < sizeof(init_seq); ++i) {
        ssd1306_cmd(init_seq[i]);
    }
}

const kvm_hal_t g_kvm_hal_pico = {
    .set_mux_select = pico_set_mux_select,
    .set_mux_oe = pico_set_mux_oe,
    .set_hub_reset = pico_set_hub_reset,
    .set_vbus_enable = pico_set_vbus_enable,
    .set_leds = pico_set_leds,
    .read_oc_fault = pico_read_oc_fault,
    .read_btn_main = pico_read_btn_main,
    .read_btn_ext = pico_read_btn_ext,
    .millis = pico_millis,
    .oled_flush = pico_oled_flush,
};
