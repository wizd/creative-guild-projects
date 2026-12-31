// QEMU 用的平台层：虚拟屏、OpenCores 有线网卡。串口命令：
//   tap x y / swipe x0 y0 x1 y1   模拟触摸
//   show                          把当前画面推到虚拟屏，会一直等到 QEMU 取走（screendump）
#include <stdio.h>
#include <string.h>

#include "board_ui.h"
#include "driver/uart.h"
#include "esp_eth.h"
#include "esp_event.h"
#include "esp_lcd_qemu_rgb.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "events.h"
#include "platform.h"

static uint32_t *screen;
static esp_lcd_panel_handle_t panel;
static struct {
    int x0, y0, x1, y1;
    int step;  // 0 表示空闲
} gesture;

static void flush(lv_display_t *display, const lv_area_t *a, uint8_t *px)
{
    for (int y = a->y1; y <= a->y2; y++) {
        for (int x = a->x1; x <= a->x2; x++, px += 3) screen[y * UI_WIDTH + x] = px[2] << 16 | px[1] << 8 | px[0];
    }
    lv_display_flush_ready(display);
}

static void read_serial(void)
{
    static char line[64];
    static size_t used;
    char c;
    while (uart_read_bytes(UART_NUM_0, &c, 1, 0) == 1) {
        if (c != '\n') {
            if (used + 1 < sizeof line) line[used++] = c;
            continue;
        }
        line[used] = 0;
        used = 0;
        if (strcmp(line, "show") == 0) esp_lcd_rgb_qemu_refresh(panel);
        int n = sscanf(line, "tap %d %d", &gesture.x0, &gesture.y0);
        if (n == 2) {
            gesture.x1 = gesture.x0;
            gesture.y1 = gesture.y0;
        } else {
            n = sscanf(line, "swipe %d %d %d %d", &gesture.x0, &gesture.y0, &gesture.x1, &gesture.y1) / 2;
        }
        if (n == 2) gesture.step = 1;
    }
}

static void read_touch(lv_indev_t *indev, lv_indev_data_t *data)
{
    enum { STEPS = 10 };
    read_serial();
    data->state = gesture.step ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
    data->point.x = gesture.x0 + (gesture.x1 - gesture.x0) * gesture.step / STEPS;
    data->point.y = gesture.y0 + (gesture.y1 - gesture.y0) * gesture.step / STEPS;
    if (gesture.step && gesture.step++ == STEPS) gesture.step = 0;
}

void platform_display_init(void)
{
    ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 256, 0, 0, NULL, 0));
    const esp_lcd_rgb_qemu_config_t config = {.width = UI_WIDTH, .height = UI_HEIGHT, .bpp = RGB_QEMU_BPP_32};
    ESP_ERROR_CHECK(esp_lcd_new_rgb_qemu(&config, &panel));
    ESP_ERROR_CHECK(esp_lcd_rgb_qemu_get_frame_buffer(panel, (void **)&screen));

    static uint8_t buffer[UI_WIDTH * 32 * 3];
    lv_display_t *display = lv_display_create(UI_WIDTH, UI_HEIGHT);
    lv_display_set_color_format(display, LV_COLOR_FORMAT_RGB888);
    lv_display_set_buffers(display, buffer, NULL, sizeof buffer, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(display, flush);
    lv_indev_t *indev = lv_indev_create();
    lv_indev_set_type(indev, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(indev, read_touch);
}

void platform_display_sleep(void) {}
bool platform_touch_needs_calibration(void) { return false; }
bool platform_touch_raw(touch_point_t *out) { return false; }
void platform_touch_set_matrix(const touch_matrix_t *m) {}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == IP_EVENT) events_post(EV_NET_UP);
    else if (id == ETHERNET_EVENT_DISCONNECTED) events_post(EV_NET_DOWN);
}

static void start_ethernet(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    const esp_netif_config_t netif_config = ESP_NETIF_DEFAULT_ETH();
    esp_netif_t *netif = esp_netif_new(&netif_config);
    const eth_mac_config_t mac_config = ETH_MAC_DEFAULT_CONFIG();
    eth_phy_config_t phy_config = ETH_PHY_DEFAULT_CONFIG();
    phy_config.autonego_timeout_ms = 100;
    const esp_eth_config_t config =
        ETH_DEFAULT_CONFIG(esp_eth_mac_new_openeth(&mac_config), esp_eth_phy_new_dp83848(&phy_config));
    esp_eth_handle_t eth;
    ESP_ERROR_CHECK(esp_eth_driver_install(&config, &eth));
    ESP_ERROR_CHECK(esp_netif_attach(netif, esp_eth_new_netif_glue(eth)));
    ESP_ERROR_CHECK(esp_event_handler_register(ETH_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_ETH_GOT_IP, on_event, NULL));
    ESP_ERROR_CHECK(esp_eth_start(eth));
}

void platform_net_start(const settings_t *s) { start_ethernet(); }

void platform_net_start_setup(char ssid[33], char password[65], char url[64])
{
    start_ethernet();
    strcpy(ssid, "QEMU");
    strcpy(password, "qemu-has-no-wifi");
    strcpy(url, "http://127.0.0.1");
}

void platform_net_stop(void) {}
