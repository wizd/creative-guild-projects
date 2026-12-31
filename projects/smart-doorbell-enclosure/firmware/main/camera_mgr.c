#include "camera_mgr.h"
#include "board_config.h"

#include "driver/ledc.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

static const char *TAG = "camera_mgr";

#define FLASH_LEDC_TIMER   LEDC_TIMER_1
#define FLASH_LEDC_MODE    LEDC_LOW_SPEED_MODE
#define FLASH_LEDC_CHANNEL LEDC_CHANNEL_1

static SemaphoreHandle_t s_cam_lock = NULL;
static bool s_ready = false;
static uint8_t s_flash_pct = 0;

static void flash_led_init(void)
{
    ledc_timer_config_t timer_cfg = {
        .speed_mode      = FLASH_LEDC_MODE,
        .duty_resolution = LEDC_TIMER_8_BIT,
        .timer_num       = FLASH_LEDC_TIMER,
        .freq_hz         = 5000,
        .clk_cfg         = LEDC_AUTO_CLK,
    };
    (void)ledc_timer_config(&timer_cfg);

    ledc_channel_config_t ch_cfg = {
        .gpio_num   = FLASH_LED_GPIO,
        .speed_mode = FLASH_LEDC_MODE,
        .channel    = FLASH_LEDC_CHANNEL,
        .intr_type  = LEDC_INTR_DISABLE,
        .timer_sel  = FLASH_LEDC_TIMER,
        .duty       = 0,
        .hpoint     = 0,
    };
    (void)ledc_channel_config(&ch_cfg);
}

esp_err_t camera_mgr_init(void)
{
    if (!s_cam_lock) {
        s_cam_lock = xSemaphoreCreateMutex();
        if (!s_cam_lock) {
            return ESP_ERR_NO_MEM;
        }
    }

    flash_led_init();

    camera_config_t config = {
        .pin_pwdn       = CAM_PIN_PWDN,
        .pin_reset      = CAM_PIN_RESET,
        .pin_xclk       = CAM_PIN_XCLK,
        .pin_sccb_sda   = CAM_PIN_SIOD,
        .pin_sccb_scl   = CAM_PIN_SIOC,
        .sccb_i2c_port  = IO_I2C_PORT,

        .pin_d7         = CAM_PIN_D7,
        .pin_d6         = CAM_PIN_D6,
        .pin_d5         = CAM_PIN_D5,
        .pin_d4         = CAM_PIN_D4,
        .pin_d3         = CAM_PIN_D3,
        .pin_d2         = CAM_PIN_D2,
        .pin_d1         = CAM_PIN_D1,
        .pin_d0         = CAM_PIN_D0,
        .pin_vsync      = CAM_PIN_VSYNC,
        .pin_href       = CAM_PIN_HREF,
        .pin_pclk       = CAM_PIN_PCLK,

        .xclk_freq_hz   = 20000000,
        .ledc_timer     = LEDC_TIMER_0,
        .ledc_channel   = LEDC_CHANNEL_0,

        .pixel_format   = PIXFORMAT_JPEG,
        .frame_size     = FRAMESIZE_VGA,   /* 640x480: balanced latency & clarity */
        .jpeg_quality   = 14,
        .fb_count       = 2,
        .fb_location    = CAMERA_FB_IN_PSRAM,
        .grab_mode      = CAMERA_GRAB_LATEST,
    };

    esp_err_t err = esp_camera_init(&config);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "esp_camera_init failed: %s", esp_err_to_name(err));
        s_ready = false;
        return err;
    }

    sensor_t *s = esp_camera_sensor_get();
    if (s) {
        /* Horizontal board orientation inside 90x60x30mm enclosure */
        s->set_vflip(s, 0);
        s->set_hmirror(s, 0);
        s->set_whitebal(s, 1);
        s->set_awb_gain(s, 1);
        s->set_exposure_ctrl(s, 1);
        s->set_gain_ctrl(s, 1);
    }

    s_ready = true;
    ESP_LOGI(TAG, "OV2640 camera initialized (VGA JPEG, PSRAM double-buffer)");
    return ESP_OK;
}

bool camera_mgr_is_ready(void)
{
    return s_ready;
}

esp_err_t camera_mgr_set_flash_pct(uint8_t pct)
{
    if (pct > 100U) {
        pct = 100U;
    }
    s_flash_pct = pct;
    uint32_t duty = (pct * 255U) / 100U;
    esp_err_t err = ledc_set_duty(FLASH_LEDC_MODE, FLASH_LEDC_CHANNEL, duty);
    if (err == ESP_OK) {
        err = ledc_update_duty(FLASH_LEDC_MODE, FLASH_LEDC_CHANNEL);
    }
    return err;
}

camera_fb_t *camera_mgr_fb_get(bool auto_flash)
{
    if (!s_ready) {
        return NULL;
    }
    xSemaphoreTake(s_cam_lock, portMAX_DELAY);

    uint8_t prev_flash = s_flash_pct;
    if (auto_flash && prev_flash > 0U) {
        (void)camera_mgr_set_flash_pct(prev_flash);
        vTaskDelay(pdMS_TO_TICKS(80));
    }

    camera_fb_t *fb = esp_camera_fb_get();

    if (auto_flash && prev_flash > 0U) {
        /* Turn fill light off immediately after snapshot unless user forced continuous */
        (void)ledc_set_duty(FLASH_LEDC_MODE, FLASH_LEDC_CHANNEL, 0);
        (void)ledc_update_duty(FLASH_LEDC_MODE, FLASH_LEDC_CHANNEL);
    }

    xSemaphoreGive(s_cam_lock);
    return fb;
}

void camera_mgr_fb_return(camera_fb_t *fb)
{
    if (fb) {
        esp_camera_fb_return(fb);
    }
}

esp_err_t camera_mgr_set_quality(int jpeg_quality)
{
    if (!s_ready) {
        return ESP_ERR_INVALID_STATE;
    }
    if (jpeg_quality < 10) jpeg_quality = 10;
    if (jpeg_quality > 63) jpeg_quality = 63;

    xSemaphoreTake(s_cam_lock, portMAX_DELAY);
    sensor_t *s = esp_camera_sensor_get();
    int rc = s ? s->set_quality(s, jpeg_quality) : -1;
    xSemaphoreGive(s_cam_lock);
    return (rc == 0) ? ESP_OK : ESP_FAIL;
}
