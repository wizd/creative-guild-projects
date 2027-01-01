#include "chip8.hpp"

#include <algorithm>
#include <cstring>

namespace pb {

namespace {
// Standard 4x5 CHIP-8 hex font loaded at 0x000..0x04F
constexpr uint8_t kFont4x5[80] = {
    0xF0, 0x90, 0x90, 0x90, 0xF0,  // 0
    0x20, 0x60, 0x20, 0x20, 0x70,  // 1
    0xF0, 0x10, 0xF0, 0x80, 0xF0,  // 2
    0xF0, 0x10, 0xF0, 0x10, 0xF0,  // 3
    0x90, 0x90, 0xF0, 0x10, 0x10,  // 4
    0xF0, 0x80, 0xF0, 0x10, 0xF0,  // 5
    0xF0, 0x80, 0xF0, 0x90, 0xF0,  // 6
    0xF0, 0x10, 0x20, 0x40, 0x40,  // 7
    0xF0, 0x90, 0xF0, 0x90, 0xF0,  // 8
    0xF0, 0x90, 0xF0, 0x10, 0xF0,  // 9
    0xF0, 0x90, 0xF0, 0x90, 0x90,  // A
    0xE0, 0x90, 0xE0, 0x90, 0xE0,  // B
    0xF0, 0x80, 0x80, 0x80, 0xF0,  // C
    0xE0, 0x90, 0x90, 0x90, 0xE0,  // D
    0xF0, 0x80, 0xF0, 0x80, 0xF0,  // E
    0xF0, 0x80, 0xF0, 0x80, 0x80,  // F
};

// Super-CHIP 8x10 big font for digits 0..9 loaded at 0x050..0x0B3
constexpr uint8_t kFont8x10[100] = {
    0x3C, 0x7E, 0xE7, 0xC3, 0xC3, 0xC3, 0xC3, 0xE7, 0x7E, 0x3C,  // 0
    0x18, 0x38, 0x58, 0x18, 0x18, 0x18, 0x18, 0x18, 0x18, 0x3C,  // 1
    0x3E, 0x7F, 0xC3, 0x06, 0x0C, 0x18, 0x30, 0x60, 0xFF, 0xFF,  // 2
    0x3C, 0x7E, 0xC3, 0x03, 0x0E, 0x0E, 0x03, 0xC3, 0x7E, 0x3C,  // 3
    0x06, 0x0E, 0x1E, 0x36, 0x66, 0xC6, 0xFF, 0xFF, 0x06, 0x06,  // 4
    0xFF, 0xFF, 0xC0, 0xC0, 0xFC, 0xFE, 0x03, 0xC3, 0x7E, 0x3C,  // 5
    0x3E, 0x7C, 0xC0, 0xC0, 0xFC, 0xFE, 0xC3, 0xC3, 0x7E, 0x3C,  // 6
    0xFF, 0xFF, 0x03, 0x06, 0x0C, 0x18, 0x30, 0x60, 0x60, 0x60,  // 7
    0x3C, 0x7E, 0xC3, 0xC3, 0x7E, 0x7E, 0xC3, 0xC3, 0x7E, 0x3C,  // 8
    0x3C, 0x7E, 0xC3, 0xC3, 0x7F, 0x3F, 0x03, 0x03, 0x3E, 0x7C,  // 9
};
}  // namespace

Chip8VM::Chip8VM() {
    reset();
}

void Chip8VM::reset(uint32_t rng_seed) {
    mem_.fill(0);
    v_.fill(0);
    stack_.fill(0);
    rpl_.fill(0);
    vram_.fill(0);
    std::memcpy(mem_.data(), kFont4x5, sizeof(kFont4x5));
    std::memcpy(mem_.data() + 0x50, kFont8x10, sizeof(kFont8x10));
    i_ = 0;
    pc_ = CHIP8_PROG_START;
    sp_ = 0;
    dt_ = 0;
    st_ = 0;
    keys_ = 0;
    prev_keys_ = 0;
    wait_key_reg_ = -1;
    high_res_ = false;
    halted_ = false;
    rng_ = rng_seed ? rng_seed : 0xC0FFEE42u;
}

bool Chip8VM::loadRom(const uint8_t* rom, size_t len) {
    if (!rom || len == 0 || len > (CHIP8_MEM_SIZE - CHIP8_PROG_START)) return false;
    reset(rng_);
    std::memcpy(mem_.data() + CHIP8_PROG_START, rom, len);
    return true;
}

void Chip8VM::setKey(uint8_t key, bool pressed) {
    if (key >= 16) return;
    if (pressed) {
        keys_ |= static_cast<uint16_t>(1u << key);
    } else {
        keys_ &= static_cast<uint16_t>(~(1u << key));
    }
}

void Chip8VM::setKeyMask(uint16_t mask) {
    keys_ = mask;
}

uint8_t Chip8VM::nextRandomByte() {
    uint32_t x = rng_;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    rng_ = x;
    return static_cast<uint8_t>(x & 0xFFu);
}

void Chip8VM::clearDisplay() {
    vram_.fill(0);
}

uint8_t Chip8VM::getPixel(int x, int y) const {
    const int w = displayWidth();
    const int h = displayHeight();
    if (x < 0 || x >= w || y < 0 || y >= h) return 0;
    return vram_[static_cast<size_t>(y * w + x)];
}

void Chip8VM::scrollDown(int n) {
    if (n <= 0) return;
    const int w = displayWidth();
    const int h = displayHeight();
    for (int y = h - 1; y >= 0; --y) {
        for (int x = 0; x < w; ++x) {
            vram_[static_cast<size_t>(y * w + x)] =
                (y >= n) ? vram_[static_cast<size_t>((y - n) * w + x)] : 0u;
        }
    }
}

void Chip8VM::scrollRight() {
    const int w = displayWidth();
    const int h = displayHeight();
    for (int y = 0; y < h; ++y) {
        for (int x = w - 1; x >= 0; --x) {
            vram_[static_cast<size_t>(y * w + x)] =
                (x >= 4) ? vram_[static_cast<size_t>(y * w + (x - 4))] : 0u;
        }
    }
}

void Chip8VM::scrollLeft() {
    const int w = displayWidth();
    const int h = displayHeight();
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            vram_[static_cast<size_t>(y * w + x)] =
                (x + 4 < w) ? vram_[static_cast<size_t>(y * w + (x + 4))] : 0u;
        }
    }
}

void Chip8VM::drawSprite(uint8_t vx, uint8_t vy, uint8_t n) {
    const int w = displayWidth();
    const int h = displayHeight();
    const int sx = vx % w;
    const int sy = vy % h;
    v_[0xF] = 0;

    if (n == 0 && high_res_) {
        // Super-CHIP 16x16 sprite (32 bytes, 2 bytes per row)
        for (int row = 0; row < 16; ++row) {
            const int py = sy + row;
            if (py >= h) break;
            const uint16_t addr = static_cast<uint16_t>((i_ + row * 2) & 0x0FFFu);
            const uint16_t word = static_cast<uint16_t>(
                (static_cast<uint16_t>(mem_[addr]) << 8) | mem_[(addr + 1) & 0x0FFFu]);
            for (int col = 0; col < 16; ++col) {
                const int px = sx + col;
                if (px >= w) break;
                if ((word >> (15 - col)) & 1u) {
                    uint8_t& dst = vram_[static_cast<size_t>(py * w + px)];
                    if (dst) v_[0xF] = 1;
                    dst ^= 1u;
                }
            }
        }
        return;
    }

    const int rows = (n == 0) ? 16 : n;
    for (int row = 0; row < rows; ++row) {
        const int py = sy + row;
        if (py >= h) break;
        const uint8_t bits = mem_[(i_ + row) & 0x0FFFu];
        for (int col = 0; col < 8; ++col) {
            const int px = sx + col;
            if (px >= w) break;
            if ((bits >> (7 - col)) & 1u) {
                uint8_t& dst = vram_[static_cast<size_t>(py * w + px)];
                if (dst) v_[0xF] = 1;
                dst ^= 1u;
            }
        }
    }
}

void Chip8VM::tickTimers() {
    if (dt_ > 0) --dt_;
    if (st_ > 0) --st_;
}

bool Chip8VM::step() {
    if (halted_) return false;

    // Handle FX0A blocking key wait
    if (wait_key_reg_ >= 0) {
        const uint16_t newly_pressed = static_cast<uint16_t>(keys_ & ~prev_keys_);
        prev_keys_ = keys_;
        if (newly_pressed) {
            for (uint8_t k = 0; k < 16; ++k) {
                if (newly_pressed & (1u << k)) {
                    v_[static_cast<size_t>(wait_key_reg_)] = k;
                    wait_key_reg_ = -1;
                    break;
                }
            }
        }
        return true;
    }
    prev_keys_ = keys_;

    if (static_cast<size_t>(pc_) + 1 >= CHIP8_MEM_SIZE) {
        halted_ = true;
        return false;
    }

    const uint16_t op = static_cast<uint16_t>((static_cast<uint16_t>(mem_[pc_]) << 8) | mem_[pc_ + 1]);
    pc_ = static_cast<uint16_t>(pc_ + 2);

    const uint16_t nnn = op & 0x0FFFu;
    const uint8_t nn = static_cast<uint8_t>(op & 0x00FFu);
    const uint8_t n = static_cast<uint8_t>(op & 0x000Fu);
    const uint8_t x = static_cast<uint8_t>((op >> 8) & 0x0Fu);
    const uint8_t y = static_cast<uint8_t>((op >> 4) & 0x0Fu);

    switch (op & 0xF000u) {
        case 0x0000:
            if ((op & 0xFFF0u) == 0x00C0u) {
                scrollDown(n);
            } else if (op == 0x00E0u) {
                clearDisplay();
            } else if (op == 0x00EEu) {
                if (sp_ == 0) {
                    halted_ = true;
                    return false;
                }
                pc_ = stack_[--sp_];
            } else if (op == 0x00FBu) {
                scrollRight();
            } else if (op == 0x00FCu) {
                scrollLeft();
            } else if (op == 0x00FDu) {
                halted_ = true;
                return false;
            } else if (op == 0x00FEu) {
                high_res_ = false;
                clearDisplay();
            } else if (op == 0x00FFu) {
                high_res_ = true;
                clearDisplay();
            }
            break;

        case 0x1000:
            pc_ = nnn;
            break;

        case 0x2000:
            if (sp_ >= CHIP8_STACK_DEPTH) {
                halted_ = true;
                return false;
            }
            stack_[sp_++] = pc_;
            pc_ = nnn;
            break;

        case 0x3000:
            if (v_[x] == nn) pc_ = static_cast<uint16_t>(pc_ + 2);
            break;

        case 0x4000:
            if (v_[x] != nn) pc_ = static_cast<uint16_t>(pc_ + 2);
            break;

        case 0x5000:
            if (n == 0 && v_[x] == v_[y]) pc_ = static_cast<uint16_t>(pc_ + 2);
            break;

        case 0x6000:
            v_[x] = nn;
            break;

        case 0x7000:
            v_[x] = static_cast<uint8_t>(v_[x] + nn);
            break;

        case 0x8000:
            switch (n) {
                case 0x0:
                    v_[x] = v_[y];
                    break;
                case 0x1:
                    v_[x] |= v_[y];
                    break;
                case 0x2:
                    v_[x] &= v_[y];
                    break;
                case 0x3:
                    v_[x] ^= v_[y];
                    break;
                case 0x4: {
                    const uint16_t sum = static_cast<uint16_t>(v_[x]) + static_cast<uint16_t>(v_[y]);
                    v_[x] = static_cast<uint8_t>(sum & 0xFFu);
                    v_[0xF] = (sum > 0xFFu) ? 1u : 0u;
                    break;
                }
                case 0x5: {
                    const uint8_t not_borrow = (v_[x] >= v_[y]) ? 1u : 0u;
                    v_[x] = static_cast<uint8_t>(v_[x] - v_[y]);
                    v_[0xF] = not_borrow;
                    break;
                }
                case 0x6: {
                    // Super-CHIP 1.1 shift in-place (VX >>= 1)
                    const uint8_t lsb = v_[x] & 1u;
                    v_[x] >>= 1;
                    v_[0xF] = lsb;
                    break;
                }
                case 0x7: {
                    const uint8_t not_borrow = (v_[y] >= v_[x]) ? 1u : 0u;
                    v_[x] = static_cast<uint8_t>(v_[y] - v_[x]);
                    v_[0xF] = not_borrow;
                    break;
                }
                case 0xE: {
                    const uint8_t msb = (v_[x] >> 7) & 1u;
                    v_[x] = static_cast<uint8_t>(v_[x] << 1);
                    v_[0xF] = msb;
                    break;
                }
                default:
                    break;
            }
            break;

        case 0x9000:
            if (n == 0 && v_[x] != v_[y]) pc_ = static_cast<uint16_t>(pc_ + 2);
            break;

        case 0xA000:
            i_ = nnn;
            break;

        case 0xB000:
            pc_ = static_cast<uint16_t>((nnn + v_[0]) & 0x0FFFu);
            break;

        case 0xC000:
            v_[x] = static_cast<uint8_t>(nextRandomByte() & nn);
            break;

        case 0xD000:
            drawSprite(v_[x], v_[y], n);
            break;

        case 0xE000:
            if (nn == 0x9Eu) {
                if (keys_ & (1u << (v_[x] & 0x0Fu))) pc_ = static_cast<uint16_t>(pc_ + 2);
            } else if (nn == 0xA1u) {
                if (!(keys_ & (1u << (v_[x] & 0x0Fu)))) pc_ = static_cast<uint16_t>(pc_ + 2);
            }
            break;

        case 0xF000:
            switch (nn) {
                case 0x07:
                    v_[x] = dt_;
                    break;
                case 0x0A:
                    wait_key_reg_ = static_cast<int8_t>(x);
                    break;
                case 0x15:
                    dt_ = v_[x];
                    break;
                case 0x18:
                    st_ = v_[x];
                    break;
                case 0x1E:
                    i_ = static_cast<uint16_t>((i_ + v_[x]) & 0x0FFFu);
                    break;
                case 0x29:
                    i_ = static_cast<uint16_t>((v_[x] & 0x0Fu) * 5u);
                    break;
                case 0x30:
                    i_ = static_cast<uint16_t>(0x50u + (v_[x] % 10u) * 10u);
                    break;
                case 0x33:
                    mem_[i_ & 0x0FFFu] = static_cast<uint8_t>(v_[x] / 100u);
                    mem_[(i_ + 1) & 0x0FFFu] = static_cast<uint8_t>((v_[x] / 10u) % 10u);
                    mem_[(i_ + 2) & 0x0FFFu] = static_cast<uint8_t>(v_[x] % 10u);
                    break;
                case 0x55:
                    for (uint8_t k = 0; k <= x; ++k) {
                        mem_[(i_ + k) & 0x0FFFu] = v_[k];
                    }
                    break;
                case 0x65:
                    for (uint8_t k = 0; k <= x; ++k) {
                        v_[k] = mem_[(i_ + k) & 0x0FFFu];
                    }
                    break;
                case 0x75:
                    for (uint8_t k = 0; k <= std::min<uint8_t>(x, 7u); ++k) {
                        rpl_[k] = v_[k];
                    }
                    break;
                case 0x85:
                    for (uint8_t k = 0; k <= std::min<uint8_t>(x, 7u); ++k) {
                        v_[k] = rpl_[k];
                    }
                    break;
                default:
                    break;
            }
            break;

        default:
            break;
    }

    return true;
}

}  // namespace pb
