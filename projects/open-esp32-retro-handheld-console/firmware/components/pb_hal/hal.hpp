#pragma once

#include <cstddef>
#include <cstdint>

namespace pb::hal {

// Exact ESP32-S3-WROOM-1-N16R8 Pinout matching hardware/kicad/pocketbit_retro.kicad_sch
constexpr int PIN_LCD_CS   = 10;
constexpr int PIN_LCD_MOSI = 11;
constexpr int PIN_LCD_SCLK = 12;
constexpr int PIN_LCD_DC   = 13;
constexpr int PIN_LCD_RST  = 14;
constexpr int PIN_LCD_BL   = 21;

constexpr int PIN_I2S_BCLK = 4;
constexpr int PIN_I2S_LRCK = 5;
constexpr int PIN_I2S_DOUT = 6;
constexpr int PIN_HP_DET   = 7;

constexpr int PIN_SD_CLK   = 38;
constexpr int PIN_SD_MOSI  = 39;
constexpr int PIN_SD_MISO  = 40;
constexpr int PIN_SD_CS    = 41;

constexpr int PIN_I2C_SDA  = 47;
constexpr int PIN_I2C_SCL  = 48;
constexpr int PIN_BTN_INT  = 18;
constexpr uint8_t TCA9555_I2C_ADDR = 0x20;

constexpr int PIN_VOL_A    = 1;
constexpr int PIN_VOL_B    = 2;
constexpr int PIN_BAT_ADC  = 8;
constexpr int PIN_PWR_SENSE = 9;
constexpr int PIN_LED_STAT = 15;

bool initDisplaySpiDma();
void flushDisplayChunk(int chunk_idx, int y_start, int lines, const uint16_t* spi_be_pixels);
bool initAudioI2s();
void writeAudioPcm(const int16_t* samples, size_t count);
bool isHeadphoneInserted();
bool initInputExpander();
uint16_t readRawButtonMask();
int8_t readVolumeWheelDelta();
uint16_t readBatteryMillivolts();
bool mountMicroSd(const char* mount_point = "/sdcard");

}  // namespace pb::hal
