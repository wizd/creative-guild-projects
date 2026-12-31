#include "aw9523_io.h"
#include "board_config.h"

#include "driver/i2c.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

static const char *TAG = "aw9523_io";

/* AW9523B register definitions (per AW9523B datasheet) */
#define AW9523_REG_INPUT_P0    0x00U
#define AW9523_REG_INPUT_P1    0x01U
#define AW9523_REG_OUTPUT_P0   0x02U
#define AW9523_REG_OUTPUT_P1   0x03U
#define AW9523_REG_CONFIG_P0   0x04U
#define AW9523_REG_CONFIG_P1   0x05U
#define AW9523_REG_ID          0x10U
#define AW9523_REG_GCR         0x11U
#define AW9523_REG_LED_MODE_P0 0x12U
#define AW9523_REG_LED_MODE_P1 0x13U
#define AW9523_REG_DIM_P0_BASE 0x24U /* DIM4..DIM11 map to P0_0..P0_7 */
#define AW9523_REG_SW_RESET    0x7FU

#define AW9523_CHIP_ID         0x23U
#define AW9523_I2C_TIMEOUT_MS  50U

static SemaphoreHandle_t s_i2c_lock = NULL;
static bool s_present = false;
static uint8_t s_p1_out_cache = 0x00U;

static esp_err_t aw9523_write_reg(uint8_t reg, uint8_t val)
{
    uint8_t buf[2] = { reg, val };
    return i2c_master_write_to_device(IO_I2C_PORT,
                                      AW9523_I2C_ADDR,
                                      buf,
                                      sizeof(buf),
                                      pdMS_TO_TICKS(AW9523_I2C_TIMEOUT_MS));
}

static esp_err_t aw9523_read_reg(uint8_t reg, uint8_t *val)
{
    return i2c_master_write_read_device(IO_I2C_PORT,
                                        AW9523_I2C_ADDR,
                                        &reg,
                                        1,
                                        val,
                                        1,
                                        pdMS_TO_TICKS(AW9523_I2C_TIMEOUT_MS));
}

esp_err_t aw9523_io_init(void)
{
    if (!s_i2c_lock) {
        s_i2c_lock = xSemaphoreCreateMutex();
        if (!s_i2c_lock) {
            return ESP_ERR_NO_MEM;
        }
    }

    /*
     * Note on ESP-IDF 5.x + espressif/esp32-camera:
     * esp32-camera installs legacy driver/i2c on sccb_i2c_port (I2C_NUM_0) for OV2640 SCCB.
     * We share I2C_NUM_0 cleanly without reinstalling if already installed, avoiding the
     * ESP-IDF 5.x i2c_master vs legacy driver conflict panic.
     */
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = IO_I2C_SDA,
        .scl_io_num = IO_I2C_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = 100000,
    };
    esp_err_t err = i2c_param_config(IO_I2C_PORT, &conf);
    if (err == ESP_OK) {
        err = i2c_driver_install(IO_I2C_PORT, conf.mode, 0, 0, 0);
        if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) {
            ESP_LOGW(TAG, "i2c_driver_install returned %s", esp_err_to_name(err));
        }
    }

    xSemaphoreTake(s_i2c_lock, portMAX_DELAY);

    uint8_t chip_id = 0;
    err = aw9523_read_reg(AW9523_REG_ID, &chip_id);
    if (err != ESP_OK || chip_id != AW9523_CHIP_ID) {
        s_present = false;
        xSemaphoreGive(s_i2c_lock);
        ESP_LOGW(TAG, "AW9523B not found on I2C%d addr 0x%02X (err=%s, id=0x%02X)",
                 IO_I2C_PORT, AW9523_I2C_ADDR, esp_err_to_name(err), chip_id);
        return (err == ESP_OK) ? ESP_ERR_NOT_FOUND : err;
    }

    /* Software reset AW9523B */
    (void)aw9523_write_reg(AW9523_REG_SW_RESET, 0x00U);
    vTaskDelay(pdMS_TO_TICKS(5));

    /* GCR: P0 push-pull (bit4=1), ISEL=0b10 (18.5 mA max constant current for 0603/2835 LEDs) */
    err = aw9523_write_reg(AW9523_REG_GCR, 0x12U);
    /* Port 0: all 8 pins in constant-current LED mode (0 = LED mode) */
    if (err == ESP_OK) err = aw9523_write_reg(AW9523_REG_LED_MODE_P0, 0x00U);
    /* Port 1: all 8 pins in GPIO mode (1 = GPIO mode) */
    if (err == ESP_OK) err = aw9523_write_reg(AW9523_REG_LED_MODE_P1, 0xFFU);
    /* Port 1 direction: P1_0(BTN)=input(1), P1_1(PIR)=input(1), P1_2(AMP_SD)=output(0), rest=input(1) */
    uint8_t p1_cfg = (uint8_t)(0xFFU & ~(1U << AW9523_P1_BIT_AMP_SD));
    if (err == ESP_OK) err = aw9523_write_reg(AW9523_REG_CONFIG_P1, p1_cfg);
    /* Start with speaker amp muted (AMP_SD = LOW) */
    s_p1_out_cache = 0x00U;
    if (err == ESP_OK) err = aw9523_write_reg(AW9523_REG_OUTPUT_P1, s_p1_out_cache);

    /* Clear all 8 ring LEDs */
    for (uint8_t i = 0; err == ESP_OK && i < RING_LED_COUNT; ++i) {
        err = aw9523_write_reg((uint8_t)(AW9523_REG_DIM_P0_BASE + i), 0U);
    }

    s_present = (err == ESP_OK);
    xSemaphoreGive(s_i2c_lock);

    if (s_present) {
        ESP_LOGI(TAG, "AW9523B initialized (ID=0x%02X, 8x LED + BTN/PIR/AMP_SD)", chip_id);
    }
    return err;
}

bool aw9523_io_is_present(void)
{
    return s_present;
}

esp_err_t aw9523_io_read_inputs(bool *btn_pressed, bool *pir_active)
{
    if (!s_present) {
        if (btn_pressed) *btn_pressed = false;
        if (pir_active)  *pir_active  = false;
        return ESP_ERR_INVALID_STATE;
    }
    uint8_t p1 = 0xFFU;
    xSemaphoreTake(s_i2c_lock, portMAX_DELAY);
    esp_err_t err = aw9523_read_reg(AW9523_REG_INPUT_P1, &p1);
    xSemaphoreGive(s_i2c_lock);

    if (err == ESP_OK) {
        /* Button is active-LOW; PIR (AM312) is active-HIGH */
        if (btn_pressed) {
            *btn_pressed = ((p1 & (1U << AW9523_P1_BIT_BUTTON)) == 0U);
        }
        if (pir_active) {
            *pir_active = ((p1 & (1U << AW9523_P1_BIT_PIR)) != 0U);
        }
    }
    return err;
}

esp_err_t aw9523_io_set_amp_enable(bool enable)
{
    if (!s_present) {
        return ESP_ERR_INVALID_STATE;
    }
    xSemaphoreTake(s_i2c_lock, portMAX_DELAY);
    if (enable) {
        s_p1_out_cache |= (uint8_t)(1U << AW9523_P1_BIT_AMP_SD);
    } else {
        s_p1_out_cache &= (uint8_t)~(1U << AW9523_P1_BIT_AMP_SD);
    }
    esp_err_t err = aw9523_write_reg(AW9523_REG_OUTPUT_P1, s_p1_out_cache);
    xSemaphoreGive(s_i2c_lock);
    return err;
}

esp_err_t aw9523_io_set_ring_leds(const uint8_t levels[RING_LED_COUNT])
{
    if (!s_present || !levels) {
        return ESP_ERR_INVALID_STATE;
    }
    xSemaphoreTake(s_i2c_lock, portMAX_DELAY);
    esp_err_t err = ESP_OK;
    for (uint8_t i = 0; i < RING_LED_COUNT; ++i) {
        err = aw9523_write_reg((uint8_t)(AW9523_REG_DIM_P0_BASE + i), levels[i]);
        if (err != ESP_OK) {
            break;
        }
    }
    xSemaphoreGive(s_i2c_lock);
    return err;
}
