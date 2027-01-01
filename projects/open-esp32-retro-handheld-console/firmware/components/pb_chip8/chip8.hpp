#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace pb {

constexpr size_t CHIP8_MEM_SIZE = 4096;
constexpr uint16_t CHIP8_PROG_START = 0x200;
constexpr int CHIP8_LOW_W = 64;
constexpr int CHIP8_LOW_H = 32;
constexpr int CHIP8_HIGH_W = 128;
constexpr int CHIP8_HIGH_H = 64;
constexpr size_t CHIP8_STACK_DEPTH = 16;

class Chip8VM {
  public:
    Chip8VM();

    void reset(uint32_t rng_seed = 0xC0FFEE42u);
    bool loadRom(const uint8_t* rom, size_t len);
    void setKey(uint8_t key, bool pressed);
    void setKeyMask(uint16_t mask);

    // Execute one instruction; returns false if halted/exited (00FD) or faulted
    bool step();
    // Decrement 60 Hz delay & sound timers
    void tickTimers();

    int displayWidth() const { return high_res_ ? CHIP8_HIGH_W : CHIP8_LOW_W; }
    int displayHeight() const { return high_res_ ? CHIP8_HIGH_H : CHIP8_LOW_H; }
    bool isHighRes() const { return high_res_; }
    bool isHalted() const { return halted_; }
    bool isSoundActive() const { return st_ > 0; }
    bool isWaitingKey() const { return wait_key_reg_ >= 0; }

    // Packed buffer of size displayWidth() * displayHeight(), values 0 or 1
    const uint8_t* vram() const { return vram_.data(); }
    uint8_t getPixel(int x, int y) const;

    // Inspection accessors for debugger & unit tests
    uint16_t pc() const { return pc_; }
    uint16_t regI() const { return i_; }
    uint8_t regV(uint8_t idx) const { return v_[idx & 0x0Fu]; }
    uint8_t sp() const { return sp_; }
    uint8_t dt() const { return dt_; }
    uint8_t st() const { return st_; }
    uint8_t rplFlag(uint8_t idx) const { return rpl_[idx & 0x07u]; }
    uint8_t readMem(uint16_t addr) const { return mem_[addr & 0x0FFFu]; }

  private:
    uint8_t nextRandomByte();
    void clearDisplay();
    void scrollDown(int n);
    void scrollRight();
    void scrollLeft();
    void drawSprite(uint8_t vx, uint8_t vy, uint8_t n);

    std::array<uint8_t, CHIP8_MEM_SIZE> mem_{};
    std::array<uint8_t, 16> v_{};
    std::array<uint16_t, CHIP8_STACK_DEPTH> stack_{};
    std::array<uint8_t, 8> rpl_{};
    std::array<uint8_t, CHIP8_HIGH_W * CHIP8_HIGH_H> vram_{};

    uint16_t i_ = 0;
    uint16_t pc_ = CHIP8_PROG_START;
    uint8_t sp_ = 0;
    uint8_t dt_ = 0;
    uint8_t st_ = 0;
    uint16_t keys_ = 0;
    uint16_t prev_keys_ = 0;
    int8_t wait_key_reg_ = -1;
    bool high_res_ = false;
    bool halted_ = false;
    uint32_t rng_ = 0xC0FFEE42u;
};

}  // namespace pb
