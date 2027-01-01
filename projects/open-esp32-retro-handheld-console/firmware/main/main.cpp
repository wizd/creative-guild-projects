#include <cstdint>

#include "../components/pb_chip8/chip8.hpp"
#include "../components/pb_core/cartridge.hpp"
#include "../components/pb_core/framebuffer.hpp"
#include "../components/pb_core/input.hpp"
#include "../components/pb_games/games.hpp"
#include "../components/pb_hal/hal.hpp"

#ifdef ESP_PLATFORM
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

extern "C" void app_main() {
    pb::hal::initDisplaySpiDma();
    pb::hal::initAudioI2s();
    pb::hal::initInputExpander();
    pb::hal::mountMicroSd("/sdcard");

    pb::Framebuffer fb;
    pb::InputDebouncer debouncer(15, 250, 75);
    pb::ChiptuneSynth synth;
    pb::StarlineBarrage starline;
    pb::CryptOf8Bit crypt;
    pb::NeonPulse neon;
    pb::Chip8VM chip8;

    int active_app = 0;  // 0=Starline, 1=Crypt, 2=NeonPulse, 3=Chip8
    int16_t pcm_buf[368];
    uint8_t volume = 75;

    while (true) {
        const int64_t t0 = esp_timer_get_time();
        const uint16_t raw = pb::hal::readRawButtonMask();
        const int8_t vol_d = pb::hal::readVolumeWheelDelta();
        if (vol_d != 0) {
            int next_v = static_cast<int>(volume) + vol_d * 5;
            volume = static_cast<uint8_t>(next_v < 0 ? 0 : (next_v > 100 ? 100 : next_v));
        }

        const pb::InputState in = debouncer.update(raw, 16, vol_d);
        if (in.isJustPressed(pb::BTN_MENU)) {
            active_app = (active_app + 1) % 3;
        }

        if (active_app == 0) {
            starline.update(in, &synth);
            starline.render(fb);
        } else if (active_app == 1) {
            crypt.update(in, &synth);
            crypt.render(fb);
        } else if (active_app == 2) {
            neon.update(in, 16, &synth);
            neon.render(fb);
        } else {
            for (int c = 0; c < 10; ++c) chip8.step();
            chip8.tickTimers();
            fb.presentChip8(chip8.vram(), chip8.displayWidth(), chip8.displayHeight());
        }

        fb.swapBuffers();
        fb.flushDma([](int idx, int y0, int lines, const uint16_t* px, void*) {
            pb::hal::flushDisplayChunk(idx, y0, lines, px);
        }, nullptr);

        synth.renderSamples(pcm_buf, sizeof(pcm_buf) / sizeof(pcm_buf[0]), volume);
        pb::hal::writeAudioPcm(pcm_buf, sizeof(pcm_buf) / sizeof(pcm_buf[0]));

        const int64_t elapsed = esp_timer_get_time() - t0;
        if (elapsed < pb::FRAME_BUDGET_US) {
            vTaskDelay(pdMS_TO_TICKS(static_cast<uint32_t>((pb::FRAME_BUDGET_US - elapsed) / 1000)));
        }
    }
}
#endif
