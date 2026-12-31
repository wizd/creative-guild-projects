#pragma once

#include <cstdint>
#include "pipo/ahrs.hpp"

namespace pipo {

struct RgbColor {
    uint8_t r{0};
    uint8_t g{0};
    uint8_t b{0};
};

class LedHalo {
public:
    bool init();
    /// Update the 4 side-emitting LEDs (Left, Front, Right, Rear) based on attitude, FSR & preset.
    void render(const EulerAngles& euler, float fsr_pressure, float shake, uint8_t preset_idx, bool charging);

private:
    void flush(const RgbColor pixels[4]);
    void* rmt_chan_{nullptr};
    void* rmt_enc_{nullptr};
};

}  // namespace pipo
