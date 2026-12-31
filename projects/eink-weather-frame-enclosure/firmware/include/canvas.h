#ifndef DAYBREAK_CANVAS_H
#define DAYBREAK_CANVAS_H

#include <stddef.h>
#include <stdint.h>
#include "board_config.h"
#include "assets/weather_icons.h"

enum InkColor : uint8_t {
  INK_WHITE = 0,
  INK_BLACK = 1,
  INK_RED   = 2
};

// Lightweight 296x128 dual-plane 1-bit framebuffer (4736 B black + 4736 B red = 9.47 KB RAM)
class Canvas296x128 {
public:
  static constexpr int16_t WIDTH  = EPD_WIDTH;   // 296
  static constexpr int16_t HEIGHT = EPD_HEIGHT;  // 128
  static constexpr size_t  ROW_BYTES   = (WIDTH + 7) / 8; // 37
  static constexpr size_t  BUFFER_SIZE = ROW_BYTES * HEIGHT; // 4736

  Canvas296x128();

  void clear(InkColor bg = INK_WHITE);
  void setPixel(int16_t x, int16_t y, InkColor color);
  InkColor getPixel(int16_t x, int16_t y) const;

  void drawHLine(int16_t x, int16_t y, int16_t w, InkColor color);
  void drawVLine(int16_t x, int16_t y, int16_t h, InkColor color);
  void drawDashedVLine(int16_t x, int16_t y, int16_t h, int16_t dash, int16_t gap, InkColor color);
  void drawDashedHLine(int16_t x, int16_t y, int16_t w, int16_t dash, int16_t gap, InkColor color);
  void drawRect(int16_t x, int16_t y, int16_t w, int16_t h, InkColor color);
  void fillRect(int16_t x, int16_t y, int16_t w, int16_t h, InkColor color);

  // Draw a dual-plane tri-color icon (transparent white background)
  void drawIcon(int16_t x, int16_t y, const TriColorIcon& icon, bool forceRed = false);

  // Text measurement & drawing (UTF-8 mixed Chinese + ASCII)
  // fontHeight = 12 (ASCII 6x12 + CN 12x12) or 16 (ASCII 8x16 + CN 16x16)
  int16_t measureText(const char* utf8, uint8_t fontHeight) const;
  int16_t drawText(int16_t x, int16_t y, const char* utf8, uint8_t fontHeight, InkColor color, int16_t maxWidth = 0);
  void drawTextRight(int16_t rightX, int16_t y, const char* utf8, uint8_t fontHeight, InkColor color);
  void drawTextCentered(int16_t centerX, int16_t y, const char* utf8, uint8_t fontHeight, InkColor color);

  // Large 44px bold temperature string ("23°", "-8°", etc.)
  int16_t measureLargeTemp(const char* utf8) const;
  int16_t drawLargeTemp(int16_t x, int16_t y, const char* utf8, InkColor numColor, InkColor degreeColor);

  const uint8_t* blackPlane() const { return black_; }
  const uint8_t* redPlane() const { return red_; }

private:
  uint8_t black_[BUFFER_SIZE];
  uint8_t red_[BUFFER_SIZE];

  void blitMonoPROGMEM(int16_t x, int16_t y, uint8_t w, uint8_t h, const uint8_t* bitmap, InkColor color);
};

#endif // DAYBREAK_CANVAS_H
