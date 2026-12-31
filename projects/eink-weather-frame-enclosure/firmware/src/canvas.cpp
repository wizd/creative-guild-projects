#include "canvas.h"
#include "assets/font_ascii_6x12.h"
#include "assets/font_ascii_8x16.h"
#include "assets/font_cn_12.h"
#include "assets/font_cn_16.h"
#include "assets/font_temp_large.h"

#include <cstring>

#ifdef ARDUINO
#include <pgmspace.h>
#else
#ifndef pgm_read_byte
#define pgm_read_byte(addr) (*(const uint8_t*)(addr))
#endif
#ifndef pgm_read_word
#define pgm_read_word(addr) (*(const uint16_t*)(addr))
#endif
#endif

namespace {

// Decode one UTF-8 codepoint and advance pointer
uint32_t nextUtf8(const char*& p) {
  const uint8_t c = static_cast<uint8_t>(*p);
  if (c == 0) return 0;
  if (c < 0x80) {
    ++p;
    return c;
  }
  if ((c & 0xE0) == 0xC0 && p[1]) {
    uint32_t cp = ((c & 0x1Fu) << 6) | (static_cast<uint8_t>(p[1]) & 0x3Fu);
    p += 2;
    return cp;
  }
  if ((c & 0xF0) == 0xE0 && p[1] && p[2]) {
    uint32_t cp = ((c & 0x0Fu) << 12) |
                  ((static_cast<uint8_t>(p[1]) & 0x3Fu) << 6) |
                  (static_cast<uint8_t>(p[2]) & 0x3Fu);
    p += 3;
    return cp;
  }
  if ((c & 0xF8) == 0xF0 && p[1] && p[2] && p[3]) {
    uint32_t cp = ((c & 0x07u) << 18) |
                  ((static_cast<uint8_t>(p[1]) & 0x3Fu) << 12) |
                  ((static_cast<uint8_t>(p[2]) & 0x3Fu) << 6) |
                  (static_cast<uint8_t>(p[3]) & 0x3Fu);
    p += 4;
    return cp;
  }
  ++p;
  return '?';
}

int binarySearchU16(const uint16_t* table, uint16_t count, uint16_t target) {
  int lo = 0;
  int hi = static_cast<int>(count) - 1;
  while (lo <= hi) {
    int mid = lo + (hi - lo) / 2;
    uint16_t v = pgm_read_word(&table[mid]);
    if (v == target) return mid;
    if (v < target) lo = mid + 1;
    else hi = mid - 1;
  }
  return -1;
}

int findLargeTempGlyph(uint16_t cp) {
  int lo = 0;
  int hi = static_cast<int>(FONT_TEMP_LARGE_COUNT) - 1;
  while (lo <= hi) {
    int mid = lo + (hi - lo) / 2;
    uint16_t v = pgm_read_word(&FONT_TEMP_LARGE_META[mid].codepoint);
    if (v == cp) return mid;
    if (v < cp) lo = mid + 1;
    else hi = mid - 1;
  }
  return -1;
}

} // namespace

Canvas296x128::Canvas296x128() {
  clear(INK_WHITE);
}

void Canvas296x128::clear(InkColor bg) {
  if (bg == INK_BLACK) {
    std::memset(black_, 0xFF, BUFFER_SIZE);
    std::memset(red_, 0x00, BUFFER_SIZE);
  } else if (bg == INK_RED) {
    std::memset(black_, 0x00, BUFFER_SIZE);
    std::memset(red_, 0xFF, BUFFER_SIZE);
  } else {
    std::memset(black_, 0x00, BUFFER_SIZE);
    std::memset(red_, 0x00, BUFFER_SIZE);
  }
}

void Canvas296x128::setPixel(int16_t x, int16_t y, InkColor color) {
  if (x < 0 || x >= WIDTH || y < 0 || y >= HEIGHT) return;
  const size_t idx = static_cast<size_t>(y) * ROW_BYTES + static_cast<size_t>(x >> 3);
  const uint8_t mask = static_cast<uint8_t>(0x80u >> (x & 7));

  if (color == INK_BLACK) {
    black_[idx] |= mask;
    red_[idx] &= static_cast<uint8_t>(~mask);
  } else if (color == INK_RED) {
    red_[idx] |= mask;
    black_[idx] &= static_cast<uint8_t>(~mask);
  } else {
    black_[idx] &= static_cast<uint8_t>(~mask);
    red_[idx] &= static_cast<uint8_t>(~mask);
  }
}

InkColor Canvas296x128::getPixel(int16_t x, int16_t y) const {
  if (x < 0 || x >= WIDTH || y < 0 || y >= HEIGHT) return INK_WHITE;
  const size_t idx = static_cast<size_t>(y) * ROW_BYTES + static_cast<size_t>(x >> 3);
  const uint8_t mask = static_cast<uint8_t>(0x80u >> (x & 7));
  if (red_[idx] & mask) return INK_RED;
  if (black_[idx] & mask) return INK_BLACK;
  return INK_WHITE;
}

void Canvas296x128::drawHLine(int16_t x, int16_t y, int16_t w, InkColor color) {
  for (int16_t i = 0; i < w; ++i) setPixel(x + i, y, color);
}

void Canvas296x128::drawVLine(int16_t x, int16_t y, int16_t h, InkColor color) {
  for (int16_t i = 0; i < h; ++i) setPixel(x, y + i, color);
}

void Canvas296x128::drawDashedVLine(int16_t x, int16_t y, int16_t h, int16_t dash, int16_t gap, InkColor color) {
  int16_t step = dash + gap;
  if (step <= 0) return;
  for (int16_t i = 0; i < h; ++i) {
    if ((i % step) < dash) setPixel(x, y + i, color);
  }
}

void Canvas296x128::drawDashedHLine(int16_t x, int16_t y, int16_t w, int16_t dash, int16_t gap, InkColor color) {
  int16_t step = dash + gap;
  if (step <= 0) return;
  for (int16_t i = 0; i < w; ++i) {
    if ((i % step) < dash) setPixel(x + i, y, color);
  }
}

void Canvas296x128::drawRect(int16_t x, int16_t y, int16_t w, int16_t h, InkColor color) {
  if (w <= 0 || h <= 0) return;
  drawHLine(x, y, w, color);
  drawHLine(x, y + h - 1, w, color);
  drawVLine(x, y, h, color);
  drawVLine(x + w - 1, y, h, color);
}

void Canvas296x128::fillRect(int16_t x, int16_t y, int16_t w, int16_t h, InkColor color) {
  for (int16_t dy = 0; dy < h; ++dy) {
    drawHLine(x, y + dy, w, color);
  }
}

void Canvas296x128::blitMonoPROGMEM(int16_t x, int16_t y, uint8_t w, uint8_t h, const uint8_t* bitmap, InkColor color) {
  const uint8_t rowBytes = (w + 7) / 8;
  for (uint8_t py = 0; py < h; ++py) {
    const uint8_t* row = bitmap + py * rowBytes;
    for (uint8_t px = 0; px < w; ++px) {
      uint8_t b = pgm_read_byte(&row[px >> 3]);
      if (b & (0x80u >> (px & 7))) {
        setPixel(x + px, y + py, color);
      }
    }
  }
}

void Canvas296x128::drawIcon(int16_t x, int16_t y, const TriColorIcon& icon, bool forceRed) {
  if (icon.black) {
    blitMonoPROGMEM(x, y, icon.width, icon.height, icon.black, forceRed ? INK_RED : INK_BLACK);
  }
  if (icon.red) {
    blitMonoPROGMEM(x, y, icon.width, icon.height, icon.red, INK_RED);
  }
}

int16_t Canvas296x128::measureText(const char* utf8, uint8_t fontHeight) const {
  if (!utf8) return 0;
  const bool use16 = (fontHeight >= 16);
  const int16_t asciiW = use16 ? FONT_ASCII_8X16_WIDTH : FONT_ASCII_6X12_WIDTH;
  const int16_t cnW    = use16 ? FONT_CN_16_SIZE : FONT_CN_12_SIZE;

  int16_t total = 0;
  const char* p = utf8;
  while (*p) {
    uint32_t cp = nextUtf8(p);
    if (cp == 0) break;
    if (cp >= 0x20 && cp <= 0x7E) {
      total += asciiW;
    } else if (cp <= 0xFFFF) {
      int idx = use16
          ? binarySearchU16(FONT_CN_16_CODEPOINTS, FONT_CN_16_COUNT, static_cast<uint16_t>(cp))
          : binarySearchU16(FONT_CN_12_CODEPOINTS, FONT_CN_12_COUNT, static_cast<uint16_t>(cp));
      // Compact advance for superscript degree ring '°' (U+00B0)
      int16_t adv = (cp == 0x00B0) ? asciiW : ((idx >= 0) ? cnW : asciiW);
      total += adv;
    } else {
      total += asciiW;
    }
  }
  return total;
}

int16_t Canvas296x128::drawText(int16_t x, int16_t y, const char* utf8, uint8_t fontHeight, InkColor color, int16_t maxWidth) {
  if (!utf8) return x;
  const bool use16 = (fontHeight >= 16);
  const int16_t asciiW = use16 ? FONT_ASCII_8X16_WIDTH : FONT_ASCII_6X12_WIDTH;
  const int16_t asciiH = use16 ? FONT_ASCII_8X16_HEIGHT : FONT_ASCII_6X12_HEIGHT;
  const int16_t cnW    = use16 ? FONT_CN_16_SIZE : FONT_CN_12_SIZE;

  int16_t cx = x;
  const char* p = utf8;
  while (*p) {
    uint32_t cp = nextUtf8(p);
    if (cp == 0) break;

    if (cp >= 0x20 && cp <= 0x7E) {
      if (maxWidth > 0 && (cx - x + asciiW) > maxWidth) break;
      const uint8_t idx = static_cast<uint8_t>(cp - 0x20);
      const uint8_t* bmp = use16
          ? (FONT_ASCII_8X16_DATA + static_cast<size_t>(idx) * FONT_ASCII_8X16_STRIDE)
          : (FONT_ASCII_6X12_DATA + static_cast<size_t>(idx) * FONT_ASCII_6X12_STRIDE);
      blitMonoPROGMEM(cx, y, asciiW, asciiH, bmp, color);
      cx += asciiW;
    } else if (cp <= 0xFFFF) {
      int idx = use16
          ? binarySearchU16(FONT_CN_16_CODEPOINTS, FONT_CN_16_COUNT, static_cast<uint16_t>(cp))
          : binarySearchU16(FONT_CN_12_CODEPOINTS, FONT_CN_12_COUNT, static_cast<uint16_t>(cp));
      if (idx >= 0) {
        int16_t adv = (cp == 0x00B0) ? asciiW : cnW;
        if (maxWidth > 0 && (cx - x + adv) > maxWidth) break;
        const uint8_t* bmp = use16
            ? (FONT_CN_16_BITMAPS + static_cast<size_t>(idx) * FONT_CN_16_STRIDE)
            : (FONT_CN_12_BITMAPS + static_cast<size_t>(idx) * FONT_CN_12_STRIDE);
        blitMonoPROGMEM(cx, y, cnW, cnW, bmp, color);
        cx += adv;
      } else {
        // Fallback: crisp hollow box for missing rare glyph
        if (maxWidth > 0 && (cx - x + asciiW) > maxWidth) break;
        drawRect(cx + 1, y + 2, asciiW - 2, asciiH - 4, color);
        cx += asciiW;
      }
    }
  }
  return cx;
}

void Canvas296x128::drawTextRight(int16_t rightX, int16_t y, const char* utf8, uint8_t fontHeight, InkColor color) {
  int16_t w = measureText(utf8, fontHeight);
  drawText(rightX - w, y, utf8, fontHeight, color);
}

void Canvas296x128::drawTextCentered(int16_t centerX, int16_t y, const char* utf8, uint8_t fontHeight, InkColor color) {
  int16_t w = measureText(utf8, fontHeight);
  drawText(centerX - w / 2, y, utf8, fontHeight, color);
}

int16_t Canvas296x128::measureLargeTemp(const char* utf8) const {
  if (!utf8) return 0;
  int16_t total = 0;
  const char* p = utf8;
  while (*p) {
    uint32_t cp = nextUtf8(p);
    if (cp == 0 || cp > 0xFFFF) continue;
    int idx = findLargeTempGlyph(static_cast<uint16_t>(cp));
    if (idx >= 0) {
      total += pgm_read_byte(&FONT_TEMP_LARGE_META[idx].width) + 1;
    }
  }
  return (total > 0) ? (total - 1) : 0;
}

int16_t Canvas296x128::drawLargeTemp(int16_t x, int16_t y, const char* utf8, InkColor numColor, InkColor degreeColor) {
  if (!utf8) return x;
  int16_t cx = x;
  const char* p = utf8;
  while (*p) {
    uint32_t cp = nextUtf8(p);
    if (cp == 0 || cp > 0xFFFF) continue;
    int idx = findLargeTempGlyph(static_cast<uint16_t>(cp));
    if (idx >= 0) {
      uint8_t w = pgm_read_byte(&FONT_TEMP_LARGE_META[idx].width);
      uint16_t off = pgm_read_word(&FONT_TEMP_LARGE_META[idx].offset);
      InkColor col = (cp == 0x00B0) ? degreeColor : numColor;
      blitMonoPROGMEM(cx, y, w, FONT_TEMP_LARGE_HEIGHT, FONT_TEMP_LARGE_BITMAPS + off, col);
      cx += w + 1;
    }
  }
  return cx;
}
