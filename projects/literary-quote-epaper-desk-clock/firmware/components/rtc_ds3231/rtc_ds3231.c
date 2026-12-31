#include "rtc_ds3231.h"
#include "driver/i2c.h"
#include "epd_driver.h"

#define DS3231_ADDR        0x68
#define DS3231_REG_TIME    0x00
#define DS3231_REG_ALARM1  0x07
#define DS3231_REG_CTRL    0x0E
#define DS3231_REG_STATUS  0x0F

static uint8_t bcd2bin(uint8_t v) { return (uint8_t)((v & 0x0F) + ((v >> 4) * 10)); }
static uint8_t bin2bcd(uint8_t v) { return (uint8_t)(((v / 10) << 4) | (v % 10)); }

int qc_rtc_init(void) {
    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = QC_PIN_I2C_SDA,
        .scl_io_num = QC_PIN_I2C_SCL,
        .sda_pullup_en = GPIO_PULLUP_DISABLE, /* External 4.7k R11/R12 on PCB */
        .scl_pullup_en = GPIO_PULLUP_DISABLE,
        .master.clk_speed = 100000,
    };
    i2c_param_config(I2C_NUM_0, &conf);
    return i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0);
}

int qc_rtc_get_time(qc_datetime_t *dt) {
    if (!dt) return -1;
    uint8_t reg = DS3231_REG_TIME;
    uint8_t buf[7] = {0};
    esp_err_t err = i2c_master_write_read_device(I2C_NUM_0, DS3231_ADDR, &reg, 1, buf, sizeof(buf), pdMS_TO_TICKS(100));
    if (err != ESP_OK) return -1;
    dt->second = bcd2bin(buf[0] & 0x7F);
    dt->minute = bcd2bin(buf[1] & 0x7F);
    dt->hour   = bcd2bin(buf[2] & 0x3F);
    dt->day    = bcd2bin(buf[4] & 0x3F);
    dt->month  = bcd2bin(buf[5] & 0x1F);
    dt->year   = (uint16_t)(2000 + bcd2bin(buf[6]));
    return 0;
}

int qc_rtc_set_time(const qc_datetime_t *dt) {
    if (!dt) return -1;
    uint8_t buf[8] = {
        DS3231_REG_TIME,
        bin2bcd(dt->second),
        bin2bcd(dt->minute),
        bin2bcd(dt->hour),
        1,
        bin2bcd(dt->day),
        bin2bcd(dt->month),
        bin2bcd((uint8_t)(dt->year >= 2000 ? dt->year - 2000 : 0)),
    };
    return (i2c_master_write_to_device(I2C_NUM_0, DS3231_ADDR, buf, sizeof(buf), pdMS_TO_TICKS(100)) == ESP_OK) ? 0 : -1;
}

int qc_rtc_arm_next_minute_alarm(void) {
    /* Alarm 1: fire every minute when seconds == 00 (A1M1=0, A1M2=1, A1M3=1, A1M4=1) */
    uint8_t a1[5] = {DS3231_REG_ALARM1, 0x00, 0x80, 0x80, 0x80};
    if (i2c_master_write_to_device(I2C_NUM_0, DS3231_ADDR, a1, sizeof(a1), pdMS_TO_TICKS(100)) != ESP_OK) return -1;
    /* Control reg: INTCN=1 (bit 2), A1IE=1 (bit 0) -> 0x05 */
    uint8_t ctrl[2] = {DS3231_REG_CTRL, 0x05};
    if (i2c_master_write_to_device(I2C_NUM_0, DS3231_ADDR, ctrl, sizeof(ctrl), pdMS_TO_TICKS(100)) != ESP_OK) return -1;
    return qc_rtc_clear_alarm_flags();
}

int qc_rtc_clear_alarm_flags(void) {
    uint8_t reg = DS3231_REG_STATUS;
    uint8_t st = 0;
    if (i2c_master_write_read_device(I2C_NUM_0, DS3231_ADDR, &reg, 1, &st, 1, pdMS_TO_TICKS(100)) != ESP_OK) return -1;
    st &= (uint8_t)~0x03; /* Clear A1F and A2F */
    uint8_t wr[2] = {DS3231_REG_STATUS, st};
    return (i2c_master_write_to_device(I2C_NUM_0, DS3231_ADDR, wr, 2, pdMS_TO_TICKS(100)) == ESP_OK) ? 0 : -1;
}
