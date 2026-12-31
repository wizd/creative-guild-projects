#include "epd_driver.h"
#include "board_config.h"

#ifdef ARDUINO
#include <Arduino.h>
#include <SPI.h>

namespace {
SPISettings kEpdSpiSettings(4000000, MSBFIRST, SPI_MODE0);
constexpr int16_t NATIVE_W = 128; // 16 bytes per native row
constexpr int16_t NATIVE_H = 296;
constexpr int16_t NATIVE_ROW_BYTES = NATIVE_W / 8; // 16
} // namespace

void EpdDriver296::resetHardware() {
  digitalWrite(PIN_EPD_RST, HIGH);
  delay(20);
  digitalWrite(PIN_EPD_RST, LOW);
  delay(5);
  digitalWrite(PIN_EPD_RST, HIGH);
  delay(20);
}

void EpdDriver296::sendCommand(uint8_t cmd) {
  digitalWrite(PIN_EPD_DC, LOW);
  digitalWrite(PIN_EPD_CS, LOW);
  SPI.beginTransaction(kEpdSpiSettings);
  SPI.transfer(cmd);
  SPI.endTransaction();
  digitalWrite(PIN_EPD_CS, HIGH);
}

void EpdDriver296::sendData(uint8_t data) {
  digitalWrite(PIN_EPD_DC, HIGH);
  digitalWrite(PIN_EPD_CS, LOW);
  SPI.beginTransaction(kEpdSpiSettings);
  SPI.transfer(data);
  SPI.endTransaction();
  digitalWrite(PIN_EPD_CS, HIGH);
}

bool EpdDriver296::waitBusy(uint32_t timeoutMs) {
  uint32_t start = millis();
#if defined(EPD_PANEL_V1_IL0373)
  // IL0373 / UC8151D: BUSY pin is LOW while busy, HIGH when idle
  while (digitalRead(PIN_EPD_BUSY) == LOW) {
    if (millis() - start > timeoutMs) return false;
    delay(10);
  }
#else
  // SSD1680 (Waveshare 2.9" B V2 / Rev 2.2): BUSY pin is HIGH while busy, LOW when idle
  while (digitalRead(PIN_EPD_BUSY) == HIGH) {
    if (millis() - start > timeoutMs) return false;
    delay(10);
  }
#endif
  return true;
}

bool EpdDriver296::begin() {
  pinMode(PIN_EPD_CS, OUTPUT);
  pinMode(PIN_EPD_DC, OUTPUT);
  pinMode(PIN_EPD_RST, OUTPUT);
  pinMode(PIN_EPD_BUSY, INPUT);

  digitalWrite(PIN_EPD_CS, HIGH);
  digitalWrite(PIN_EPD_DC, HIGH);
  digitalWrite(PIN_EPD_RST, HIGH);

  SPI.begin(PIN_EPD_SCK, -1, PIN_EPD_MOSI, PIN_EPD_CS);
  resetHardware();

#if defined(EPD_PANEL_V1_IL0373)
  // Waveshare 2.9" B V1 (IL0373 / UC8151D) init sequence
  sendCommand(0x06); // Booster soft start
  sendData(0x17);
  sendData(0x17);
  sendData(0x17);

  sendCommand(0x04); // Power ON
  if (!waitBusy(5000)) return false;

  sendCommand(0x00); // Panel setting: KW/R from OTP, 128x296
  sendData(0x0F);

  sendCommand(0x61); // Resolution setting: 128 x 296
  sendData(0x80);
  sendData(0x01);
  sendData(0x28);

  sendCommand(0x50); // VCOM and data interval setting
  sendData(0x77);
  return true;
#else
  // Waveshare 2.9" B V2 (SSD1680) init sequence
  if (!waitBusy(5000)) return false;

  sendCommand(0x12); // SWRESET
  if (!waitBusy(5000)) return false;

  sendCommand(0x01); // Driver output control: 296 gate lines (0x0127)
  sendData(0x27);
  sendData(0x01);
  sendData(0x00);

  sendCommand(0x11); // Data entry mode: X increment, Y increment
  sendData(0x03);

  sendCommand(0x44); // Set RAM-X address start/end: 0..15 (128 px)
  sendData(0x00);
  sendData(0x0F);

  sendCommand(0x45); // Set RAM-Y address start/end: 0..295
  sendData(0x00);
  sendData(0x00);
  sendData(0x27);
  sendData(0x01);

  sendCommand(0x3C); // BorderWaveform
  sendData(0x05);

  sendCommand(0x21); // Display update control
  sendData(0x00);
  sendData(0x80);

  sendCommand(0x18); // Read built-in temperature sensor
  sendData(0x80);

  sendCommand(0x4E); // Set RAM X address counter = 0
  sendData(0x00);
  sendCommand(0x4F); // Set RAM Y address counter = 0
  sendData(0x00);
  sendData(0x00);

  return waitBusy(5000);
#endif
}

bool EpdDriver296::display(const Canvas296x128& canvas, bool rotate180) {
  auto sampleColor = [&](int16_t nativeX, int16_t nativeY) -> InkColor {
    // Map native 128x296 panel coordinates back to landscape 296x128 canvas:
    // rotate180=false -> FPC ribbon on LEFT (matches Phase 1 Daybreak-296 enclosure)
    int16_t lx = rotate180 ? (EPD_WIDTH - 1 - nativeY) : nativeY;
    int16_t ly = rotate180 ? nativeX : (EPD_HEIGHT - 1 - nativeX);
    return canvas.getPixel(lx, ly);
  };

#if defined(EPD_PANEL_V1_IL0373)
  // IL0373 Black/White plane (0x10): bit=1 white, bit=0 black
  sendCommand(0x10);
  for (int16_t ny = 0; ny < NATIVE_H; ++ny) {
    for (int16_t bx = 0; bx < NATIVE_ROW_BYTES; ++bx) {
      uint8_t outByte = 0xFF;
      for (uint8_t bit = 0; bit < 8; ++bit) {
        if (sampleColor(bx * 8 + bit, ny) == INK_BLACK) {
          outByte &= static_cast<uint8_t>(~(0x80u >> bit));
        }
      }
      sendData(outByte);
    }
  }

  // IL0373 Red plane (0x13): bit=0 red, bit=1 non-red
  sendCommand(0x13);
  for (int16_t ny = 0; ny < NATIVE_H; ++ny) {
    for (int16_t bx = 0; bx < NATIVE_ROW_BYTES; ++bx) {
      uint8_t outByte = 0xFF;
      for (uint8_t bit = 0; bit < 8; ++bit) {
        if (sampleColor(bx * 8 + bit, ny) == INK_RED) {
          outByte &= static_cast<uint8_t>(~(0x80u >> bit));
        }
      }
      sendData(outByte);
    }
  }

  sendCommand(0x12); // Display Refresh
  delay(100);
  return waitBusy(25000);
#else
  // SSD1680 Black/White RAM (0x24): bit=1 white, bit=0 black
  sendCommand(0x4E); sendData(0x00);
  sendCommand(0x4F); sendData(0x00); sendData(0x00);
  sendCommand(0x24);
  for (int16_t ny = 0; ny < NATIVE_H; ++ny) {
    for (int16_t bx = 0; bx < NATIVE_ROW_BYTES; ++bx) {
      uint8_t outByte = 0xFF;
      for (uint8_t bit = 0; bit < 8; ++bit) {
        if (sampleColor(bx * 8 + bit, ny) == INK_BLACK) {
          outByte &= static_cast<uint8_t>(~(0x80u >> bit));
        }
      }
      sendData(outByte);
    }
  }

  // SSD1680 Red RAM (0x26): bit=1 red, bit=0 non-red
  sendCommand(0x4E); sendData(0x00);
  sendCommand(0x4F); sendData(0x00); sendData(0x00);
  sendCommand(0x26);
  for (int16_t ny = 0; ny < NATIVE_H; ++ny) {
    for (int16_t bx = 0; bx < NATIVE_ROW_BYTES; ++bx) {
      uint8_t outByte = 0x00;
      for (uint8_t bit = 0; bit < 8; ++bit) {
        if (sampleColor(bx * 8 + bit, ny) == INK_RED) {
          outByte |= static_cast<uint8_t>(0x80u >> bit);
        }
      }
      sendData(outByte);
    }
  }

  sendCommand(0x22); // Display Update Control 2: Full tri-color refresh
  sendData(0xF7);
  sendCommand(0x20); // Activate Display Update Sequence
  return waitBusy(25000);
#endif
}

void EpdDriver296::hibernate() {
#if defined(EPD_PANEL_V1_IL0373)
  sendCommand(0x50);
  sendData(0xF7);
  sendCommand(0x02); // Power OFF
  waitBusy(3000);
  sendCommand(0x07); // Deep Sleep
  sendData(0xA5);
#else
  sendCommand(0x10); // Enter deep sleep mode 1
  sendData(0x01);
#endif
  delay(20);
  SPI.end();

  // Put EPD control pins in low-leakage state prior to MCU deep sleep
  pinMode(PIN_EPD_CS, INPUT);
  pinMode(PIN_EPD_DC, INPUT);
  pinMode(PIN_EPD_RST, INPUT);
  pinMode(PIN_EPD_SCK, INPUT);
  pinMode(PIN_EPD_MOSI, INPUT);
}

#endif // ARDUINO
