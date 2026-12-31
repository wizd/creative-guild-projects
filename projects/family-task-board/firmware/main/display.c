// ILI9488（SPI，18 位色）与背光
//
// ILI9488 走 SPI 时每像素收 3 字节、各取高 6 位。LVGL 的 RGB888 在内存里正好是
// B、G、R 三字节，所以不做转换直接发送，用 MADCTL 的 BGR 位对上颜色顺序。
#include "board_ui.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_heap_caps.h"
#include "esp_lcd_panel_io.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "platform.h"
#include "touch.h"

#define BUFFER_LINES 32
#define BUFFER_SIZE (UI_WIDTH * BUFFER_LINES * 3)

#ifdef CONFIG_BOARD_BL_ACTIVE_LOW
#define BL_ON 0
#else
#define BL_ON 1
#endif

// 深睡时引脚会悬空，这些脚要锁住：背光不亮、屏幕不被复位唤醒、
// 两个片选不误动作（误选中触摸芯片会让 T_IRQ 失灵）。Kconfig 限定它们在 GPIO0–21，可逐个锁
static const gpio_num_t HELD_PINS[] = {CONFIG_BOARD_PIN_LCD_BL, CONFIG_BOARD_PIN_LCD_RST, CONFIG_BOARD_PIN_LCD_CS,
                                       CONFIG_BOARD_PIN_TOUCH_CS};

#define MADCTL_MY 0x80
#define MADCTL_MX 0x40
#define MADCTL_MV 0x20
#define MADCTL_BGR 0x08

static esp_lcd_panel_io_handle_t io;

static void command(uint8_t cmd, const void *data, size_t len)
{
    ESP_ERROR_CHECK(esp_lcd_panel_io_tx_param(io, cmd, data, len));
}
#define COMMAND(cmd, ...) command(cmd, (const uint8_t[]){__VA_ARGS__}, sizeof((const uint8_t[]){__VA_ARGS__}))

static void init_panel(void)
{
    gpio_set_level(CONFIG_BOARD_PIN_LCD_RST, 0);
    vTaskDelay(pdMS_TO_TICKS(20));
    gpio_set_level(CONFIG_BOARD_PIN_LCD_RST, 1);
    vTaskDelay(pdMS_TO_TICKS(120));

    COMMAND(0xE0, 0x00, 0x03, 0x09, 0x08, 0x16, 0x0A, 0x3F, 0x78, 0x4C, 0x09, 0x0A, 0x08, 0x16, 0x1A, 0x0F);
    COMMAND(0xE1, 0x00, 0x16, 0x19, 0x03, 0x0F, 0x05, 0x32, 0x45, 0x46, 0x04, 0x0E, 0x0D, 0x35, 0x37, 0x0F);
    COMMAND(0xC0, 0x17, 0x15);        // 电源
    COMMAND(0xC1, 0x41);
    COMMAND(0xC5, 0x00, 0x12, 0x80);  // VCOM
    COMMAND(0x3A, 0x66);              // 18 位色
    COMMAND(0xB1, 0xA0);              // 60 Hz
    COMMAND(0xB4, 0x02);
    COMMAND(0xB6, 0x02, 0x02, 0x3B);
    COMMAND(0xF7, 0xA9, 0x51, 0x2C, 0x82);

    uint8_t madctl = MADCTL_MV;
#ifdef CONFIG_BOARD_LCD_FLIP
    madctl |= MADCTL_MX | MADCTL_MY;
#endif
#ifdef CONFIG_BOARD_LCD_SWAP_RED_BLUE
    madctl |= MADCTL_BGR;
#endif
    command(0x36, &madctl, 1);
#ifdef CONFIG_BOARD_LCD_INVERT
    command(0x21, NULL, 0);
#endif
    command(0x11, NULL, 0);  // 退出睡眠
    vTaskDelay(pdMS_TO_TICKS(120));
}

static bool on_flush_done(esp_lcd_panel_io_handle_t handle, esp_lcd_panel_io_event_data_t *data, void *display)
{
    lv_display_flush_ready(display);
    return false;
}

static void flush(lv_display_t *display, const lv_area_t *a, uint8_t *pixels)
{
    COMMAND(0x2A, a->x1 >> 8, a->x1 & 0xFF, a->x2 >> 8, a->x2 & 0xFF);
    COMMAND(0x2B, a->y1 >> 8, a->y1 & 0xFF, a->y2 >> 8, a->y2 & 0xFF);
    ESP_ERROR_CHECK(esp_lcd_panel_io_tx_color(io, 0x2C, pixels, lv_area_get_size(a) * 3));
}

void platform_display_init(void)
{
    // 先设好背光和复位的电平再解锁，避免闪一下
    gpio_set_level(CONFIG_BOARD_PIN_LCD_BL, !BL_ON);
    gpio_set_level(CONFIG_BOARD_PIN_LCD_RST, 1);
    const gpio_config_t outputs = {
        .pin_bit_mask = BIT64(CONFIG_BOARD_PIN_LCD_BL) | BIT64(CONFIG_BOARD_PIN_LCD_RST),
        .mode = GPIO_MODE_OUTPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&outputs));
    for (int i = 0; i < 4; i++) gpio_hold_dis(HELD_PINS[i]);

    const spi_bus_config_t bus = {
        .sclk_io_num = CONFIG_BOARD_PIN_SCK,
        .mosi_io_num = CONFIG_BOARD_PIN_MOSI,
        .miso_io_num = CONFIG_BOARD_PIN_MISO,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = BUFFER_SIZE,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));

    lv_display_t *display = lv_display_create(UI_WIDTH, UI_HEIGHT);
    const esp_lcd_panel_io_spi_config_t config = {
        .cs_gpio_num = CONFIG_BOARD_PIN_LCD_CS,
        .dc_gpio_num = CONFIG_BOARD_PIN_LCD_DC,
        .pclk_hz = CONFIG_BOARD_LCD_CLOCK_MHZ * 1000 * 1000,
        .lcd_cmd_bits = 8,
        .lcd_param_bits = 8,
        .trans_queue_depth = 4,
        .on_color_trans_done = on_flush_done,
        .user_ctx = display,
    };
    ESP_ERROR_CHECK(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)SPI2_HOST, &config, &io));
    init_panel();

    void *first = heap_caps_malloc(BUFFER_SIZE, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    void *second = heap_caps_malloc(BUFFER_SIZE, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    ESP_ERROR_CHECK(first && second ? ESP_OK : ESP_ERR_NO_MEM);
    lv_display_set_color_format(display, LV_COLOR_FORMAT_RGB888);
    lv_display_set_buffers(display, first, second, BUFFER_SIZE, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(display, flush);

    touch_init(SPI2_HOST);

    // 先画好第一屏再开显示和背光，不露出显存里的花屏
    lv_obj_set_style_bg_color(lv_screen_active(), lv_color_hex(0xeef2ef), 0);
    lv_refr_now(display);
    command(0x29, NULL, 0);
    gpio_set_level(CONFIG_BOARD_PIN_LCD_BL, BL_ON);
}

void platform_display_sleep(void)
{
    gpio_set_level(CONFIG_BOARD_PIN_LCD_BL, !BL_ON);
    command(0x28, NULL, 0);
    command(0x10, NULL, 0);
    vTaskDelay(pdMS_TO_TICKS(120));
    for (int i = 0; i < 4; i++) ESP_ERROR_CHECK(gpio_hold_en(HELD_PINS[i]));
}
