#include "power.h"

#include "driver/gpio.h"
#include "driver/rtc_io.h"
#include "esp_log.h"
#include "esp_sleep.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "platform.h"

#define HOLD_MS 3000

static const char *TAG = "power";

void power_init(void)
{
    // 深睡时这两个脚交给了 RTC，拿回来当普通 GPIO 用
    rtc_gpio_deinit(CONFIG_BOARD_PIN_BUTTON);
    rtc_gpio_deinit(CONFIG_BOARD_PIN_TOUCH_IRQ);
    const gpio_config_t button = {
        .pin_bit_mask = BIT64(CONFIG_BOARD_PIN_BUTTON),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&button));
}

bool power_button_held(uint32_t now_ms)
{
    static uint32_t since;
    static bool armed;  // 见过松开才开始计时：按键短路时不会反复清配置
    if (gpio_get_level(CONFIG_BOARD_PIN_BUTTON)) {
        armed = true;
        since = now_ms;
        return false;
    }
    if (!armed || now_ms - since < HOLD_MS) return false;
    armed = false;
    return true;
}

void power_sleep(void)
{
    ESP_LOGI(TAG, "进入深睡");
    platform_display_sleep();
    platform_net_stop();

    uint64_t wake = BIT64(CONFIG_BOARD_PIN_BUTTON);
    // 手指还没离开就睡会立刻醒来
    for (int i = 0; i < 100 && gpio_get_level(CONFIG_BOARD_PIN_TOUCH_IRQ) == 0; i++) vTaskDelay(pdMS_TO_TICKS(50));
    if (gpio_get_level(CONFIG_BOARD_PIN_TOUCH_IRQ)) wake |= BIT64(CONFIG_BOARD_PIN_TOUCH_IRQ);
    else ESP_LOGW(TAG, "T_IRQ 一直为低（没接好？），这次只能用 BOOT 键唤醒");

    // 唤醒脚靠内部上拉保持高电平，需要 RTC 外设域供电
    ESP_ERROR_CHECK(esp_sleep_pd_config(ESP_PD_DOMAIN_RTC_PERIPH, ESP_PD_OPTION_ON));
    for (int pin = 0; pin < 22; pin++) {
        if (!(wake & BIT64(pin))) continue;
        rtc_gpio_init(pin);
        rtc_gpio_set_direction(pin, RTC_GPIO_MODE_INPUT_ONLY);
        rtc_gpio_pulldown_dis(pin);
        rtc_gpio_pullup_en(pin);
    }
    ESP_ERROR_CHECK(esp_sleep_enable_ext1_wakeup(wake, ESP_EXT1_WAKEUP_ANY_LOW));
    esp_deep_sleep_start();
}
