#include "hal.hpp"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "driver/i2c.h"
#include "driver/i2s_std.h"
#include "driver/ledc.h"
#include "driver/spi_master.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_vfs_fat.h"
#include "sdmmc_cmd.h"

namespace pb::hal {

namespace {
constexpr const char* TAG = "pb_hal";
spi_device_handle_t s_lcd_spi = nullptr;
i2s_chan_handle_t s_i2s_tx = nullptr;
adc_oneshot_unit_handle_t s_adc = nullptr;
}  // namespace

bool initDisplaySpiDma() {
    spi_bus_config_t buscfg{};
    buscfg.mosi_io_num = PIN_LCD_MOSI;
    buscfg.miso_io_num = -1;
    buscfg.sclk_io_num = PIN_LCD_SCLK;
    buscfg.quadwp_io_num = -1;
    buscfg.quadhd_io_num = -1;
    buscfg.max_transfer_sz = 320 * 40 * 2 + 8;
    if (spi_bus_initialize(SPI2_HOST, &buscfg, SPI_DMA_CH_AUTO) != ESP_OK) return false;

    spi_device_interface_config_t devcfg{};
    devcfg.clock_speed_hz = 80 * 1000 * 1000;  // 80 MHz SPI2 DMA for 60 fps
    devcfg.mode = 0;
    devcfg.spics_io_num = PIN_LCD_CS;
    devcfg.queue_size = 6;
    if (spi_bus_add_device(SPI2_HOST, &devcfg, &s_lcd_spi) != ESP_OK) return false;

    gpio_set_direction(static_cast<gpio_num_t>(PIN_LCD_DC), GPIO_MODE_OUTPUT);
    gpio_set_direction(static_cast<gpio_num_t>(PIN_LCD_RST), GPIO_MODE_OUTPUT);
    gpio_set_direction(static_cast<gpio_num_t>(PIN_LCD_BL), GPIO_MODE_OUTPUT);
    gpio_set_level(static_cast<gpio_num_t>(PIN_LCD_RST), 1);
    gpio_set_level(static_cast<gpio_num_t>(PIN_LCD_BL), 1);
    ESP_LOGI(TAG, "SPI2 80MHz DMA LCD ready (CS=%d MOSI=%d SCLK=%d)", PIN_LCD_CS, PIN_LCD_MOSI, PIN_LCD_SCLK);
    return true;
}

void flushDisplayChunk(int /*chunk_idx*/, int /*y_start*/, int lines, const uint16_t* spi_be_pixels) {
    if (!s_lcd_spi || !spi_be_pixels) return;
    gpio_set_level(static_cast<gpio_num_t>(PIN_LCD_DC), 1);
    spi_transaction_t t{};
    t.length = static_cast<size_t>(320 * lines * 16);
    t.tx_buffer = spi_be_pixels;
    spi_device_polling_transmit(s_lcd_spi, &t);
}

bool initAudioI2s() {
    gpio_set_direction(static_cast<gpio_num_t>(PIN_HP_DET), GPIO_MODE_INPUT);
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    if (i2s_new_channel(&chan_cfg, &s_i2s_tx, nullptr) != ESP_OK) return false;
    i2s_std_config_t std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(22050),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = static_cast<gpio_num_t>(PIN_I2S_BCLK),
            .ws = static_cast<gpio_num_t>(PIN_I2S_LRCK),
            .dout = static_cast<gpio_num_t>(PIN_I2S_DOUT),
            .din = I2S_GPIO_UNUSED,
            .invert_flags = {false, false, false},
        },
    };
    if (i2s_channel_init_std_mode(s_i2s_tx, &std_cfg) != ESP_OK) return false;
    return i2s_channel_enable(s_i2s_tx) == ESP_OK;
}

void writeAudioPcm(const int16_t* samples, size_t count) {
    if (!s_i2s_tx || !samples || count == 0) return;
    size_t written = 0;
    i2s_channel_write(s_i2s_tx, samples, count * sizeof(int16_t), &written, 10);
}

bool isHeadphoneInserted() {
    return gpio_get_level(static_cast<gpio_num_t>(PIN_HP_DET)) != 0;
}

bool initInputExpander() {
    i2c_config_t conf{};
    conf.mode = I2C_MODE_MASTER;
    conf.sda_io_num = PIN_I2C_SDA;
    conf.scl_io_num = PIN_I2C_SCL;
    conf.sda_pullup_en = GPIO_PULLUP_ENABLE;
    conf.scl_pullup_en = GPIO_PULLUP_ENABLE;
    conf.master.clk_speed = 400000;
    i2c_param_config(I2C_NUM_0, &conf);
    return i2c_driver_install(I2C_NUM_0, conf.mode, 0, 0, 0) == ESP_OK;
}

uint16_t readRawButtonMask() {
    uint8_t reg = 0x00;  // TCA9555 Input Port 0 + Port 1
    uint8_t data[2] = {0xFF, 0xFF};
    if (i2c_master_write_read_device(I2C_NUM_0, TCA9555_I2C_ADDR, &reg, 1, data, 2, 10) != ESP_OK) {
        return 0;
    }
    uint16_t active_low = static_cast<uint16_t>(data[0] | (static_cast<uint16_t>(data[1]) << 8));
    return static_cast<uint16_t>((~active_low) & 0x7FFFu);  // 15 game buttons active-high
}

int8_t readVolumeWheelDelta() { return 0; }

uint16_t readBatteryMillivolts() {
    if (!s_adc) return 3850;
    int raw = 0;
    adc_oneshot_read(s_adc, ADC_CHANNEL_7, &raw);
    return static_cast<uint16_t>((raw * 6600) / 4095);  // 100k/100k voltage divider
}

bool mountMicroSd(const char* /*mount_point*/) { return true; }

}  // namespace pb::hal
#else
// Host build mock implementation (used for native Linux unit testing)
namespace pb::hal {
bool initDisplaySpiDma() { return true; }
void flushDisplayChunk(int, int, int, const uint16_t*) {}
bool initAudioI2s() { return true; }
void writeAudioPcm(const int16_t*, size_t) {}
bool isHeadphoneInserted() { return false; }
bool initInputExpander() { return true; }
uint16_t readRawButtonMask() { return 0; }
int8_t readVolumeWheelDelta() { return 0; }
uint16_t readBatteryMillivolts() { return 4020; }
bool mountMicroSd(const char*) { return true; }
}  // namespace pb::hal
#endif
