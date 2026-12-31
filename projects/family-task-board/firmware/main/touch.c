// XPT2046 电阻触摸，与屏幕共用 SPI 总线
#include "touch.h"

#include "board_ui.h"
#include "driver/gpio.h"
#include "platform.h"

#define SAMPLES 4
#define PRESSURE_MIN 400

// 控制字：末两位 01 表示转换后 ADC 保持开启；最后一次用 00，关闭 ADC 并重新打开笔中断，
// 否则 T_IRQ 不再动作，也就唤醒不了深睡
#define READ_Z1 0xB1
#define READ_Z2 0xC1
#define READ_Y 0x91
#define READ_X 0xD1
#define READ_X_LAST 0xD0

static spi_device_handle_t device;
static touch_matrix_t matrix;

static int median3(const uint16_t v[3])
{
    int a = v[0], b = v[1], c = v[2];
    return a > b ? (b > c ? b : a > c ? c : a) : (a > c ? a : b > c ? c : b);
}

bool platform_touch_raw(touch_point_t *out)
{
    if (gpio_get_level(CONFIG_BOARD_PIN_TOUCH_IRQ)) return false;

    // 每次转换 16 个时钟：命令一字节，结果在其后两字节的 [14:3] 位，下一条命令与第二字节重叠
    enum { COUNT = 2 + 2 * SAMPLES, LEN = COUNT * 2 + 1 };
    WORD_ALIGNED_ATTR uint8_t tx[LEN + 3] = {[0] = READ_Z1, [2] = READ_Z2}, rx[LEN + 3];
    for (int i = 0; i < SAMPLES; i++) {
        tx[4 + i * 4] = READ_Y;
        tx[6 + i * 4] = i == SAMPLES - 1 ? READ_X_LAST : READ_X;
    }
    spi_transaction_t t = {.length = LEN * 8, .tx_buffer = tx, .rx_buffer = rx};
    ESP_ERROR_CHECK(spi_device_transmit(device, &t));

    uint16_t value[COUNT];
    for (int i = 0; i < COUNT; i++) value[i] = ((rx[i * 2 + 1] << 8 | rx[i * 2 + 2]) >> 3) & 0xFFF;
    if (value[0] + 4095 - value[1] < PRESSURE_MIN) return false;

    // 第一组还没稳定，丢掉
    uint16_t x[3], y[3];
    for (int i = 0; i < 3; i++) {
        y[i] = value[4 + i * 2];
        x[i] = value[5 + i * 2];
    }
    *out = (touch_point_t){median3(x), median3(y)};
    return true;
}

bool platform_touch_needs_calibration(void) { return true; }
void platform_touch_set_matrix(const touch_matrix_t *m) { matrix = *m; }

static void read_touch(lv_indev_t *indev, lv_indev_data_t *data)
{
    static touch_point_t last;
    touch_point_t raw;
    bool pressed = platform_touch_raw(&raw);
    if (pressed) last = touch_map(&matrix, raw, UI_WIDTH, UI_HEIGHT);
    data->point = (lv_point_t){last.x, last.y};
    data->state = pressed ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

void touch_init(spi_host_device_t host)
{
    const gpio_config_t irq = {
        .pin_bit_mask = BIT64(CONFIG_BOARD_PIN_TOUCH_IRQ),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&irq));
    const spi_device_interface_config_t config = {
        .clock_speed_hz = 2 * 1000 * 1000,
        .spics_io_num = CONFIG_BOARD_PIN_TOUCH_CS,
        .queue_size = 1,
    };
    ESP_ERROR_CHECK(spi_bus_add_device(host, &config, &device));

    lv_indev_t *indev = lv_indev_create();
    lv_indev_set_type(indev, LV_INDEV_TYPE_POINTER);
    lv_indev_set_read_cb(indev, read_touch);
}
