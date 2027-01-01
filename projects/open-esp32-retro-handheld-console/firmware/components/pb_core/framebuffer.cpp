#include "framebuffer.hpp"

#include <algorithm>
#include <cstring>

namespace pb {

namespace {
// Minimal 5x7 bitmap font for ASCII 32..95 (original public-domain/MIT bitmaps)
struct Glyph5x7 {
    char ch;
    uint8_t rows[7];  // lower 5 bits per row (bit4 = left)
};

constexpr Glyph5x7 kFont[] = {
    {' ', {0, 0, 0, 0, 0, 0, 0}},
    {'0', {0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E}},
    {'1', {0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E}},
    {'2', {0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F}},
    {'3', {0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E}},
    {'4', {0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02}},
    {'5', {0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E}},
    {'6', {0x0E, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x0E}},
    {'7', {0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08}},
    {'8', {0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E}},
    {'9', {0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C}},
    {'A', {0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11}},
    {'B', {0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E}},
    {'C', {0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E}},
    {'D', {0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E}},
    {'E', {0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F}},
    {'F', {0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10}},
    {'G', {0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F}},
    {'H', {0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11}},
    {'I', {0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E}},
    {'J', {0x07, 0x02, 0x02, 0x02, 0x12, 0x12, 0x0C}},
    {'K', {0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11}},
    {'L', {0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F}},
    {'M', {0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11}},
    {'N', {0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11}},
    {'O', {0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E}},
    {'P', {0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10}},
    {'Q', {0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D}},
    {'R', {0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11}},
    {'S', {0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E}},
    {'T', {0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04}},
    {'U', {0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E}},
    {'V', {0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04}},
    {'W', {0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11}},
    {'X', {0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11}},
    {'Y', {0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04}},
    {'Z', {0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F}},
    {':', {0x00, 0x04, 0x04, 0x00, 0x04, 0x04, 0x00}},
    {'-', {0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00}},
    {'+', {0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00}},
    {'/', {0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10}},
    {'!', {0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04}},
    {'.', {0x00, 0x00, 0x00, 0x00, 0x00, 0x04, 0x04}},
};

const uint8_t* findGlyph(char c) {
    if (c >= 'a' && c <= 'z') c = static_cast<char>(c - 'a' + 'A');
    for (const auto& g : kFont) {
        if (g.ch == c) return g.rows;
    }
    return kFont[0].rows;
}
}  // namespace

Framebuffer::Framebuffer() {
    std::memset(buffers_, 0, sizeof(buffers_));
    std::memset(dma_scratch_, 0, sizeof(dma_scratch_));
}

void Framebuffer::clear(uint16_t rgb565) {
    uint16_t* dst = buffers_[back_idx_];
    std::fill(dst, dst + (LCD_WIDTH * LCD_HEIGHT), rgb565);
}

void Framebuffer::putPixel(int x, int y, uint16_t rgb565) {
    if (x < 0 || x >= LCD_WIDTH || y < 0 || y >= LCD_HEIGHT) return;
    buffers_[back_idx_][y * LCD_WIDTH + x] = rgb565;
}

uint16_t Framebuffer::getPixel(int x, int y) const {
    if (x < 0 || x >= LCD_WIDTH || y < 0 || y >= LCD_HEIGHT) return 0;
    return buffers_[back_idx_][y * LCD_WIDTH + x];
}

void Framebuffer::fillRect(int x, int y, int w, int h, uint16_t rgb565) {
    if (w <= 0 || h <= 0) return;
    int x0 = std::max(0, x);
    int y0 = std::max(0, y);
    int x1 = std::min(LCD_WIDTH, x + w);
    int y1 = std::min(LCD_HEIGHT, y + h);
    if (x0 >= x1 || y0 >= y1) return;

    uint16_t* buf = buffers_[back_idx_];
    for (int row = y0; row < y1; ++row) {
        std::fill(buf + row * LCD_WIDTH + x0, buf + row * LCD_WIDTH + x1, rgb565);
    }
}

void Framebuffer::drawHLine(int x, int y, int w, uint16_t rgb565) {
    fillRect(x, y, w, 1, rgb565);
}

void Framebuffer::drawVLine(int x, int y, int h, uint16_t rgb565) {
    fillRect(x, y, 1, h, rgb565);
}

void Framebuffer::drawRect(int x, int y, int w, int h, uint16_t rgb565) {
    if (w <= 0 || h <= 0) return;
    drawHLine(x, y, w, rgb565);
    drawHLine(x, y + h - 1, w, rgb565);
    drawVLine(x, y, h, rgb565);
    drawVLine(x + w - 1, y, h, rgb565);
}

void Framebuffer::blitSprite8x8(int x, int y, const uint8_t sprite[8], uint16_t fg_color,
                                int scale, bool flip_x, bool flip_y) {
    if (scale <= 0) return;
    for (int sy = 0; sy < 8; ++sy) {
        uint8_t row = sprite[flip_y ? (7 - sy) : sy];
        if (row == 0) continue;
        for (int sx = 0; sx < 8; ++sx) {
            int bit = flip_x ? sx : (7 - sx);
            if ((row >> bit) & 1u) {
                fillRect(x + sx * scale, y + sy * scale, scale, scale, fg_color);
            }
        }
    }
}

void Framebuffer::drawChar(int x, int y, char c, uint16_t color, int scale) {
    if (scale <= 0) return;
    const uint8_t* rows = findGlyph(c);
    for (int ry = 0; ry < 7; ++ry) {
        uint8_t bits = rows[ry];
        for (int rx = 0; rx < 5; ++rx) {
            if ((bits >> (4 - rx)) & 1u) {
                fillRect(x + rx * scale, y + ry * scale, scale, scale, color);
            }
        }
    }
}

void Framebuffer::drawText(int x, int y, const char* text, uint16_t color, int scale) {
    if (!text || scale <= 0) return;
    int cx = x;
    while (*text) {
        drawChar(cx, y, *text, color, scale);
        cx += 6 * scale;
        ++text;
    }
}

void Framebuffer::presentChip8(const uint8_t* vram, int w, int h, uint16_t fg, uint16_t bg) {
    clear(bg);
    if (!vram || w <= 0 || h <= 0) return;
    int scale = std::min(LCD_WIDTH / w, LCD_HEIGHT / h);
    if (scale < 1) scale = 1;
    int ox = (LCD_WIDTH - w * scale) / 2;
    int oy = (LCD_HEIGHT - h * scale) / 2;
    drawRect(ox - 2, oy - 2, w * scale + 4, h * scale + 4, colors::INDIGO);
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            if (vram[y * w + x]) {
                fillRect(ox + x * scale, oy + y * scale, scale, scale, fg);
            }
        }
    }
}

void Framebuffer::swapBuffers() {
    back_idx_ = 1 - back_idx_;
    ++frame_count_;
}

int Framebuffer::flushDma(DmaChunkCallback cb, void* user_ctx) {
    const uint16_t* front = frontBuffer();
    int chunks_sent = 0;
    for (int c = 0; c < DMA_CHUNK_COUNT; ++c) {
        int y0 = c * DMA_CHUNK_LINES;
        const uint16_t* src = front + y0 * LCD_WIDTH;
        const int count = LCD_WIDTH * DMA_CHUNK_LINES;
        for (int i = 0; i < count; ++i) {
            dma_scratch_[i] = swap_bytes_16(src[i]);
        }
        if (cb) {
            cb(c, y0, DMA_CHUNK_LINES, dma_scratch_, user_ctx);
        }
        ++chunks_sent;
    }
    return chunks_sent;
}

}  // namespace pb
