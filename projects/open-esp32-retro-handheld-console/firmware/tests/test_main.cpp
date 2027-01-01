#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

#include "cartridge.hpp"
#include "chip8.hpp"
#include "framebuffer.hpp"
#include "games.hpp"
#include "hal.hpp"
#include "input.hpp"

namespace {

int g_passed = 0;
int g_failed = 0;

#define EXPECT_TRUE(cond)                                                              \
    do {                                                                               \
        if (cond) {                                                                    \
            ++g_passed;                                                                \
        } else {                                                                       \
            ++g_failed;                                                                \
            std::fprintf(stderr, "[FAIL] %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                                              \
    } while (0)

#define EXPECT_EQ(a, b)                                                                \
    do {                                                                               \
        auto _va = (a);                                                                \
        auto _vb = (b);                                                                \
        if (_va == _vb) {                                                              \
            ++g_passed;                                                                \
        } else {                                                                       \
            ++g_failed;                                                                \
            std::fprintf(stderr, "[FAIL] %s:%d: %s != %s (%lld vs %lld)\n",            \
                         __FILE__, __LINE__, #a, #b,                                   \
                         static_cast<long long>(_va), static_cast<long long>(_vb));    \
        }                                                                              \
    } while (0)

std::vector<uint8_t> assemble(const std::vector<uint16_t>& ops) {
    std::vector<uint8_t> rom;
    rom.reserve(ops.size() * 2);
    for (uint16_t op : ops) {
        rom.push_back(static_cast<uint8_t>((op >> 8) & 0xFFu));
        rom.push_back(static_cast<uint8_t>(op & 0xFFu));
    }
    return rom;
}

// ============================================================================
// 1. CHIP-8 & Super-CHIP Virtual Machine Unit Tests
// ============================================================================
void test_chip8_alu_and_control() {
    pb::Chip8VM vm;
    auto rom = assemble({
        0x600A,  // V0 = 10
        0x6105,  // V1 = 5
        0x7003,  // V0 += 3 -> 13
        0x8200,  // V2 = V0 (13)
        0x8211,  // V2 |= V1 (13 | 5 = 13)
        0x8212,  // V2 &= V1 (13 & 5 = 5)
        0x8213,  // V2 ^= V1 (5 ^ 5 = 0)
        0x63F0,  // V3 = 240
        0x6420,  // V4 = 32
        0x8344,  // V3 += V4 -> 16, VF = 1 (carry)
        0x6505,  // V5 = 5
        0x660A,  // V6 = 10
        0x8565,  // V5 -= V6 -> 251, VF = 0 (borrow)
        0x6706,  // V7 = 6
        0x8706,  // V7 >>= 1 -> 3, VF = 0
        0x870E,  // V7 <<= 1 -> 6, VF = 0
        0x6880,  // V8 = 0x80
        0x880E,  // V8 <<= 1 -> 0, VF = 1
        0x6910,  // V9 = 16
        0x6A04,  // VA = 4
        0x8A97,  // VA = V9 - VA = 12, VF = 1 (no borrow)
        0x00FD,  // EXIT
    });
    EXPECT_TRUE(vm.loadRom(rom.data(), rom.size()));
    for (int i = 0; i < 21; ++i) EXPECT_TRUE(vm.step());
    EXPECT_EQ(vm.regV(0), 13);
    EXPECT_EQ(vm.regV(1), 5);
    EXPECT_EQ(vm.regV(2), 0);
    EXPECT_EQ(vm.regV(3), 16);
    EXPECT_EQ(vm.regV(5), 251);
    EXPECT_EQ(vm.regV(7), 6);
    EXPECT_EQ(vm.regV(8), 0);
    EXPECT_EQ(vm.regV(0xA), 12);
    EXPECT_EQ(vm.regV(0xF), 1);
    EXPECT_TRUE(!vm.step());  // 00FD exits cleanly
    EXPECT_TRUE(vm.isHalted());
}

void test_chip8_subroutine_bcd_memory_and_skips() {
    pb::Chip8VM vm;
    auto rom = assemble({
        0x220A,  // 0x200: CALL 0x20A
        0x60EB,  // 0x202: V0 = 235
        0xA300,  // 0x204: I = 0x300
        0xF033,  // 0x206: BCD(235) -> [0x300]=2, [0x301]=3, [0x302]=5
        0xF265,  // 0x208: load V0..V2 from [0x300]
        // Subroutine at 0x20A:
        0x6142,  // 0x20A: V1 = 0x42
        0x3142,  // 0x20C: skip if V1 == 0x42
        0x61FF,  // 0x20E: skipped!
        0x4199,  // 0x210: skip if V1 != 0x99
        0x61EE,  // 0x212: skipped!
        0x00EE,  // 0x214: RET
    });
    EXPECT_TRUE(vm.loadRom(rom.data(), rom.size()));
    for (int i = 0; i < 9; ++i) EXPECT_TRUE(vm.step());
    EXPECT_EQ(vm.readMem(0x300), 2);
    EXPECT_EQ(vm.readMem(0x301), 3);
    EXPECT_EQ(vm.readMem(0x302), 5);
    EXPECT_EQ(vm.regV(0), 2);
    EXPECT_EQ(vm.regV(1), 3);
    EXPECT_EQ(vm.regV(2), 5);
    EXPECT_EQ(vm.sp(), 0);
}

void test_chip8_superchip_hires_draw_scroll_rpl_and_keys() {
    pb::Chip8VM vm;
    auto rom = assemble({
        0x00FF,  // Enable Super-CHIP 128x64 high-res
        0x6008,  // V0 = 8 (X)
        0x6108,  // V1 = 8 (Y)
        0x6205,  // V2 = 5 (digit '5')
        0xF230,  // I = big 8x10 font('5')
        0xD01A,  // Draw 8x10 sprite at (8,8) -> VF=0
        0xD01A,  // Redraw same sprite (XOR collision) -> VF=1, clears pixels
        0xD01A,  // Draw again -> visible
        0x00C2,  // Scroll down 2 pixels
        0x00FB,  // Scroll right 4 pixels
        0x00FC,  // Scroll left 4 pixels (net X unchanged, Y shifted +2)
        0x63AB,  // V3 = 0xAB
        0xF375,  // Store V0..V3 to RPL flags
        0x6300,  // V3 = 0
        0xF385,  // Restore V0..V3 from RPL flags -> V3 == 0xAB
        0x640A,  // V4 = 10
        0xF415,  // DT = 10
        0xF418,  // ST = 10
        0x6503,  // V5 = key 3
        0xE59E,  // Skip if key 3 pressed
        0x6601,  // (skipped when key 3 pressed)
        0xF70A,  // Wait for key into V7
    });
    EXPECT_TRUE(vm.loadRom(rom.data(), rom.size()));
    EXPECT_TRUE(vm.step());
    EXPECT_TRUE(vm.isHighRes());
    EXPECT_EQ(vm.displayWidth(), 128);
    EXPECT_EQ(vm.displayHeight(), 64);

    // Draw first time (no collision)
    for (int i = 0; i < 5; ++i) EXPECT_TRUE(vm.step());
    EXPECT_EQ(vm.regV(0xF), 0);
    EXPECT_EQ(vm.getPixel(8, 8), 1);  // Top-left of digit '5' (0xFF row)

    // Redraw XOR collision
    EXPECT_TRUE(vm.step());
    EXPECT_EQ(vm.regV(0xF), 1);
    EXPECT_EQ(vm.getPixel(8, 8), 0);

    // Redraw + scroll down 2 + right 4 + left 4
    for (int i = 0; i < 4; ++i) EXPECT_TRUE(vm.step());
    EXPECT_EQ(vm.getPixel(8, 8), 0);
    EXPECT_EQ(vm.getPixel(8, 10), 1);  // shifted down by 2

    // RPL flags + timers
    for (int i = 0; i < 7; ++i) EXPECT_TRUE(vm.step());
    EXPECT_EQ(vm.regV(3), 0xAB);
    EXPECT_EQ(vm.dt(), 10);
    EXPECT_TRUE(vm.isSoundActive());
    vm.tickTimers();
    EXPECT_EQ(vm.dt(), 9);
    EXPECT_EQ(vm.st(), 9);

    // Keypad EX9E skip & FX0A wait
    vm.setKey(3, true);
    EXPECT_TRUE(vm.step());  // V5 = 3
    EXPECT_TRUE(vm.step());  // EX9E skips 6601
    EXPECT_EQ(vm.regV(6), 0);
    EXPECT_TRUE(vm.step());  // FX0A waits
    EXPECT_TRUE(vm.isWaitingKey());
    vm.setKey(9, true);
    EXPECT_TRUE(vm.step());  // Captures key 9
    EXPECT_TRUE(!vm.isWaitingKey());
    EXPECT_EQ(vm.regV(7), 9);
}

// ============================================================================
// 2. 60fps DMA Framebuffer Unit Tests
// ============================================================================
void test_framebuffer_dma_and_sprites() {
    pb::Framebuffer fb;
    fb.clear(pb::colors::BG_DARK);
    EXPECT_EQ(fb.getPixel(0, 0), pb::colors::BG_DARK);
    EXPECT_EQ(fb.getPixel(319, 239), pb::colors::BG_DARK);

    // Out-of-bounds clipping safety (must not trigger ASan!)
    fb.putPixel(-5, -5, pb::colors::PERSIMMON);
    fb.putPixel(400, 300, pb::colors::PERSIMMON);
    fb.fillRect(-10, -10, 20, 20, pb::colors::MINT);
    EXPECT_EQ(fb.getPixel(0, 0), pb::colors::MINT);
    EXPECT_EQ(fb.getPixel(9, 9), pb::colors::MINT);
    EXPECT_EQ(fb.getPixel(10, 10), pb::colors::BG_DARK);

    // 8x8 sprite blit + horizontal flip
    const uint8_t spr[8] = {0x80, 0, 0, 0, 0, 0, 0, 0x01};
    fb.blitSprite8x8(50, 50, spr, pb::colors::GOLD, 2, false, false);
    EXPECT_EQ(fb.getPixel(50, 50), pb::colors::GOLD);
    EXPECT_EQ(fb.getPixel(51, 51), pb::colors::GOLD);
    EXPECT_EQ(fb.getPixel(64, 64), pb::colors::GOLD);

    fb.blitSprite8x8(100, 50, spr, pb::colors::CYAN, 2, true, false);
    EXPECT_EQ(fb.getPixel(114, 50), pb::colors::CYAN);  // flipped X

    // Swap and verify DMA flush sends exactly 6 chunks of 40 lines with byte-swapped RGB565
    fb.swapBuffers();
    EXPECT_EQ(fb.frameCount(), 1u);

    struct DmaCheck {
        int chunks = 0;
        int total_lines = 0;
        uint16_t first_be_pixel = 0;
    } ctx;

    int sent = fb.flushDma(
        [](int idx, int y0, int lines, const uint16_t* px, void* u) {
            auto* c = static_cast<DmaCheck*>(u);
            if (idx == 0 && y0 == 0) c->first_be_pixel = px[0];
            c->chunks++;
            c->total_lines += lines;
        },
        &ctx);
    EXPECT_EQ(sent, pb::DMA_CHUNK_COUNT);
    EXPECT_EQ(ctx.chunks, 6);
    EXPECT_EQ(ctx.total_lines, pb::LCD_HEIGHT);
    EXPECT_EQ(ctx.first_be_pixel, pb::swap_bytes_16(pb::colors::MINT));

    // CHIP-8 64x32 integer scaling check
    std::vector<uint8_t> vram(64 * 32, 0);
    vram[0] = 1;
    fb.presentChip8(vram.data(), 64, 32, pb::colors::MINT, pb::colors::BG_DARK);
    // Centered: 64*5=320 (ox=0), 32*5=160 (oy=40)
    EXPECT_EQ(fb.getPixel(0, 40), pb::colors::MINT);
    EXPECT_EQ(fb.getPixel(4, 44), pb::colors::MINT);
}

// ============================================================================
// 3. 15-Button Input Debouncer Unit Tests
// ============================================================================
void test_input_debouncer() {
    pb::InputDebouncer db(15, 250, 75);

    // 10 ms bounce glitch must be rejected
    auto s1 = db.update(pb::BTN_A, 10);
    EXPECT_TRUE(!s1.isHeld(pb::BTN_A));
    auto s2 = db.update(0, 5);
    EXPECT_TRUE(!s2.isHeld(pb::BTN_A));

    // Sustained 15 ms press triggers held + just_pressed once
    auto s3 = db.update(pb::BTN_A, 10);
    EXPECT_TRUE(!s3.isHeld(pb::BTN_A));
    auto s4 = db.update(pb::BTN_A, 5);
    EXPECT_TRUE(s4.isHeld(pb::BTN_A));
    EXPECT_TRUE(s4.isJustPressed(pb::BTN_A));

    // Next frame while held: held=true, just_pressed=false
    auto s5 = db.update(pb::BTN_A, 16);
    EXPECT_TRUE(s5.isHeld(pb::BTN_A));
    EXPECT_TRUE(!s5.isJustPressed(pb::BTN_A));

    // Auto-repeat after 250 ms hold
    auto s6 = db.update(pb::BTN_A, 240);
    EXPECT_TRUE(s6.isRepeated(pb::BTN_A));

    // Release after 15 ms debounce
    auto s7 = db.update(0, 15);
    EXPECT_TRUE(!s7.isHeld(pb::BTN_A));
    EXPECT_TRUE(s7.isJustReleased(pb::BTN_A));

    // Hardware D-pad opposite-axis guard (UP + DOWN simultaneously suppressed)
    auto s8 = db.update(pb::BTN_UP | pb::BTN_DOWN | pb::BTN_B, 20);
    EXPECT_TRUE(!s8.isHeld(pb::BTN_UP));
    EXPECT_TRUE(!s8.isHeld(pb::BTN_DOWN));
    EXPECT_TRUE(s8.isHeld(pb::BTN_B));
}

// ============================================================================
// 4. Three Original MIT Games + Audio Synth + .pbcart Cartridge Tests
// ============================================================================
void test_three_original_games_and_cartridge() {
    pb::Framebuffer fb;
    pb::ChiptuneSynth synth;

    // --- Game 1: Starline Barrage ---
    pb::StarlineBarrage g1;
    g1.reset(42);
    const float start_x = g1.playerX();
    const int init_enemies = g1.activeEnemyCount();
    EXPECT_TRUE(init_enemies >= 5);

    pb::InputState in{};
    in.held = pb::BTN_LEFT | pb::BTN_A;
    for (int f = 0; f < 10; ++f) g1.update(in, &synth);
    EXPECT_TRUE(g1.playerX() < start_x);
    EXPECT_TRUE(synth.active());

    // Aim beneath leftmost enemy column and fire until an enemy is destroyed
    in.held = pb::BTN_A;
    for (int f = 0; f < 180; ++f) {
        if (f < 25) in.held = pb::BTN_LEFT | pb::BTN_A;
        else in.held = pb::BTN_A;
        g1.update(in, &synth);
    }
    g1.render(fb);
    EXPECT_TRUE(g1.score() > 0 || g1.activeEnemyCount() < init_enemies);

    // Verify PCM audio synth output bounds
    int16_t pcm[256];
    synth.trigger(440, 50, 0);
    synth.renderSamples(pcm, 256, 80);
    bool nonzero = false;
    for (int16_t s : pcm) {
        if (s != 0) nonzero = true;
    }
    EXPECT_TRUE(nonzero);

    // --- Game 2: Crypt of 8-Bit ---
    pb::CryptOf8Bit g2;
    g2.reset(101);
    EXPECT_EQ(g2.floor(), 1);
    EXPECT_TRUE(!g2.hasKey());
    // Verify key and door are reachable from start (no unwinnable seeds!)
    EXPECT_TRUE(g2.isReachable(2, pb::CryptOf8Bit::MAP_H - 2));
    EXPECT_TRUE(g2.isReachable(pb::CryptOf8Bit::MAP_W - 3, 2));

    pb::InputState move_right{};
    move_right.repeated = pb::BTN_RIGHT;
    g2.update(move_right, &synth);
    EXPECT_EQ(g2.playerX(), 2);
    g2.render(fb);

    // --- Game 3: Neon Pulse ---
    pb::NeonPulse g3;
    g3.reset();
    EXPECT_EQ(g3.chart().size(), 32u);
    const auto first_note = g3.chart()[0];
    // Advance right up to target_ms of first note, then hit its lane!
    pb::InputState idle{};
    while (g3.songTimeMs() + 16 < first_note.target_ms) {
        g3.update(idle, 16, &synth);
    }
    pb::InputState hit{};
    const pb::Button lane_btns[4] = {pb::BTN_LEFT, pb::BTN_DOWN, pb::BTN_UP, pb::BTN_RIGHT};
    hit.just_pressed = lane_btns[first_note.lane];
    g3.update(hit, first_note.target_ms - g3.songTimeMs(), &synth);
    EXPECT_EQ(g3.lastGrade(), pb::NeonPulse::PERFECT);
    EXPECT_EQ(g3.score(), 300u);
    EXPECT_EQ(g3.combo(), 1);
    g3.render(fb);

    // --- .pbcart Binary Cartridge Serialization & CRC32 Integrity ---
    pb::Cartridge cart;
    cart.mode = pb::CartMode::Chip8Rom;
    cart.flags = 1;
    cart.title = "POCKET DEMO";
    cart.author = "GUILD84";
    cart.sprites.push_back({{0x18, 0x3C, 0x7E, 0xFF, 0xDB, 0x7E, 0x3C, 0x18}, 2});
    cart.bytecode = {0x00, 0xE0, 0x60, 0x1C, 0x61, 0x0C, 0xA2, 0x0C, 0xD0, 0x18, 0x12, 0x0A};

    auto blob = pb::serialize_cartridge(cart);
    EXPECT_EQ(blob.size(), 44u + 9u + 12u + 4u);

    pb::Cartridge decoded;
    EXPECT_TRUE(pb::deserialize_cartridge(blob.data(), blob.size(), decoded));
    EXPECT_TRUE(decoded.title == "POCKET DEMO");
    EXPECT_TRUE(decoded.author == "GUILD84");
    EXPECT_EQ(decoded.sprites.size(), 1u);
    EXPECT_EQ(decoded.sprites[0].rows[3], 0xFF);
    EXPECT_EQ(decoded.bytecode.size(), 12u);

    // Bit-flip corruption must fail CRC32 check
    blob[10] ^= 0x01;
    EXPECT_TRUE(!pb::deserialize_cartridge(blob.data(), blob.size(), decoded));
}

}  // namespace

int main() {
    test_chip8_alu_and_control();
    test_chip8_subroutine_bcd_memory_and_skips();
    test_chip8_superchip_hires_draw_scroll_rpl_and_keys();
    test_framebuffer_dma_and_sprites();
    test_input_debouncer();
    test_three_original_games_and_cartridge();

    std::printf("[PocketBit Firmware Host Tests] passed=%d failed=%d\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
