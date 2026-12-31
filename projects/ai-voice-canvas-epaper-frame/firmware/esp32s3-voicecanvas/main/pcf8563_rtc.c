#include "pcf8563_rtc.h"

#include "board_config.h"
#include "driver/i2c.h"
#include "esp_log.h"

static const char *TAG = "pcf8563";

#define REG_CTRL_STATUS1  0x00
#define REG_CTRL_STATUS2  0x01
#define REG_TIMER_CTRL    0x0E
#define REG_TIMER_VAL     0x0F

static esp_err_t pcf_write_reg(uint8_t reg, uint8_t val) {
    uint8_t buf[2] = {reg, val};
    return i2c_master_write_to_device(I2C_NUM_0, VC_PCF8563_ADDR, buf, sizeof(buf), pdMS_TO_TICKS(100));
}

esp_err_t pcf8563_init(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = VC_PIN_I2C_SDA,
        .scl_io_num = VC_PIN_I2C_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 100000,
    };
    esp_err_t err = i2c_param_config(I2C_NUM_0, &conf);
    if (err != ESP_OK) return err;
    err = i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0);
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) return err;

    /* Normal run mode, clear AF/TF interrupt flags so /INT returns HIGH */
    ESP_ERROR_CHECK_WITHOUT_ABORT(pcf_write_reg(REG_CTRL_STATUS1, 0x00));
    return pcf_write_reg(REG_CTRL_STATUS2, 0x00);
}

esp_err_t pcf8563_schedule_wakeup(uint32_t seconds) {
    if (seconds < 60U) seconds = 60U;
    uint32_t minutes = (seconds + 30U) / 60U;
    if (minutes > 255U) minutes = 255U;

    /* Disable timer first, set countdown value in minutes (1/60 Hz clock = 0x83), enable TIE (bit 0) */
    esp_err_t err = pcf_write_reg(REG_TIMER_CTRL, 0x00);
    if (err != ESP_OK) return err;
    err = pcf_write_reg(REG_TIMER_VAL, (uint8_t)minutes);
    if (err != ESP_OK) return err;
    err = pcf_write_reg(REG_CTRL_STATUS2, 0x01); /* TIE=1, TF=0 */
    if (err != ESP_OK) return err;
    err = pcf_write_reg(REG_TIMER_CTRL, 0x83);   /* TE=1, TD=11 (1/60 Hz = 1 minute/tick) */
    if (err == ESP_OK) {
        ESP_LOGI(TAG, "Armed PCF8563 hardware wakeup in %lu min", (unsigned long)minutes);
    }
    return err;
}
