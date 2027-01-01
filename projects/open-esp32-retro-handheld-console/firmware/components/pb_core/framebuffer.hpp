#pragma once

#include <cstddef>
#include <cstdint>

namespace pb {

constexpr int LCD_WIDTH = 320;
constexpr int LCD_HEIGHT = 240;
constexpr int DMA_CHUNK_LINES = 40;
constexpr int DMA_CHUNK_COUNT = LCD_HEIGHT / DMA_CHUNK_LINES;  // 6 chunks per frame
constexpr uint32_t TARGET_FPS = 60;
constexpr uint32_t FRAME_BUDGET_US = 16667;

inline constexpr uint16_t rgb888_to_565(uint8_t r, uint8_t g, uint8_t b) {
    return static_cast<uint16_t>(((r & 0xF8u) << 8) | ((g & 0xFCu) << 3) | (b >> 3));
}

inline constexpr uint16_t swap_bytes_16(uint16_t v) {
    return static_cast<uint16_t>((v << 8) | (v >> 8));
}

// PocketBit Retro signature palette (RGB565)
namespace colors {
constexpr uint16_t BG_DARK = rgb888_to_565(15, 20, 42);
constexpr uint16_t INDIGO = rgb888_to_565(46, 52, 128);
constexpr uint16_t LAVENDER = rgb888_to_565(162, 155, 224);
constexpr uint16_t PERSIMMON = rgb888_to_565(242, 97, 56);
constexpr uint16_t MINT = rgb888_to_565(92, 232, 186);
constexpr uint16_t CREAM = rgb888_to_565(238, 234, 222);
constexpr uint16_t GOLD = rgb888_to_565(250, 204, 21);
constexpr uint16_t CYAN = rgb888_to_565(56, 189, 248);
constexpr uint16_t MAGENTA = rgb888_to_565(232, 121, 249);
constexpr uint16_t RED = rgb888_to_565(239, 68, 68);
constexpr uint16_t GREEN = rgb888_to_565(74, 222, 128);
constexpr uint16_t SLATE = rgb888_to_565(71, 85, 105);
}  // namespace colors

using DmaChunkCallback = void (*)(int chunk_index, int y_start, int lines,
                                  const uint16_t* spi_be_pixels, void* user_ctx);

class Framebuffer {
  public:
    Framebuffer();

    void clear(uint16_t rgb565);
    void putPixel(int x, int y, uint16_t rgb565);
    uint16_t getPixel(int x, int y) const;
    void fillRect(int x, int y, int w, int h, uint16_t rgb565);
    void drawRect(int x, int y, int w, int h, uint16_t rgb565);
    void drawHLine(int x, int y, int w, uint16_t rgb565);
    void drawVLine(int x, int y, int h, uint16_t rgb565);

    // 8x8 1-bit sprite mask (8 bytes, MSB = leftmost pixel), integer scaled
    void blitSprite8x8(int x, int y, const uint8_t sprite[8], uint16_t fg_color,
                       int scale = 2, bool flip_x = false, bool flip_y = false);

    // Built-in 5x7 uppercase/ASCII bitmap text
    void drawChar(int x, int y, char c, uint16_t color, int scale = 1);
    void drawText(int x, int y, const char* text, uint16_t color, int scale = 1);

    // Integer-scaled CHIP-8 (64x32 -> 5x = 320x160) or Super-CHIP (128x64 -> 2x = 256x128)
    void presentChip8(const uint8_t* vram, int w, int h,
                      uint16_t fg = colors::MINT, uint16_t bg = colors::BG_DARK);

    // Double-buffer swap & DMA chunk flush (prepares big-endian SPI DMA slices)
    void swapBuffers();
    int flushDma(DmaChunkCallback cb, void* user_ctx);

    const uint16_t* backBuffer() const { return buffers_[back_idx_]; }
    const uint16_t* frontBuffer() const { return buffers_[1 - back_idx_]; }
    uint32_t frameCount() const { return frame_count_; }

  private:
    uint16_t buffers_[2][LCD_WIDTH * LCD_HEIGHT];
    uint16_t dma_scratch_[LCD_WIDTH * DMA_CHUNK_LINES];
    int back_idx_ = 0;
    uint32_t frame_count_ = 0;
};

}  // namespace pb
