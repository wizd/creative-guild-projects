#include "display.h"

#include "board.h"
#include "driver/i2c_master.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_ssd1306.h"
#include "esp_log.h"
#include "pomo_ui.h"

static const char *TAG = "display";
static esp_lcd_panel_handle_t panel;

void display_init(void)
{
#if !CONFIG_POMO_QEMU // no I2C in the emulator
    i2c_master_bus_handle_t bus;
    const i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0, .sda_io_num = PIN_I2C_SDA, .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &bus));

    uint8_t address = 0x3C;
    if (i2c_master_probe(bus, address, 50) != ESP_OK && i2c_master_probe(bus, ++address, 50) != ESP_OK) {
        ESP_LOGW(TAG, "no SSD1306 at 0x3C or 0x3D, running without a display");
        return;
    }
    esp_lcd_panel_io_handle_t io;
    const esp_lcd_panel_io_i2c_config_t io_cfg = {
        .dev_addr = address, .scl_speed_hz = 400000, .control_phase_bytes = 1, .dc_bit_offset = 6,
        .lcd_cmd_bits = 8, .lcd_param_bits = 8,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_i2c(bus, &io_cfg, &io));
    esp_lcd_panel_ssd1306_config_t ssd1306 = {.height = UI_HEIGHT};
    const esp_lcd_panel_dev_config_t panel_cfg = {
        .bits_per_pixel = 1, .reset_gpio_num = -1, .vendor_config = &ssd1306,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_ssd1306(io, &panel_cfg, &panel));
    ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
    ESP_ERROR_CHECK(esp_lcd_panel_mirror(panel, true, true)); // pin header at the top
    static const uint8_t blank[UI_BYTES];
    display_flush(blank); // the controller powers up with noise in its RAM
    ESP_ERROR_CHECK(esp_lcd_panel_disp_on_off(panel, true));
#else
    (void)TAG;
#endif
}

void display_flush(const uint8_t *framebuffer)
{
    if (panel)
        esp_lcd_panel_draw_bitmap(panel, 0, 0, UI_WIDTH, UI_HEIGHT, framebuffer);
}

void display_off(void)
{
    if (panel)
        esp_lcd_panel_disp_on_off(panel, false);
}
