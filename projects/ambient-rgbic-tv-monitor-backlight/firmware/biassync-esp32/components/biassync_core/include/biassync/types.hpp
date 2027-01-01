#pragma once

#include <cstdint>
#include <cstddef>
#include <array>

namespace biassync {

constexpr uint16_t kMaxTotalLeds = 300;
constexpr uint16_t kMaxChannelLeds = 150;

enum class StripType : uint8_t {
    WS2812B_GRB = 0,
    SK6812_GRBW = 1,
};

enum class SyncSource : uint8_t {
    Standalone = 0,
    AdalightSerial = 1,
    UdpDdp = 2,
    UdpE131 = 3,
};

// 12 built-in PC-free standalone RGBIC modes
enum class BuiltinMode : uint8_t {
    Bias6500K = 0,        // 1. Eye-care D65 6500K neutral bias light
    RainbowFlow = 1,      // 2. Smooth RGBIC rainbow stream
    AuroraGradient = 2,   // 3. Polar aurora cyan/emerald/violet wave
    CyberNeon = 3,        // 4. Multi-segment magenta/cyan neon
    SunsetBreathe = 4,    // 5. Warm amber/coral cinema breathing
    OceanWave = 5,        // 6. Deep teal/cobalt rolling tide
    CinemaSubtle = 6,     // 7. Low-saturation warm theater halo
    FireplaceEmber = 7,   // 8. Organic flickering hearth embers
    CometChase = 8,       // 9. Dual-direction luminous comet trails
    MusicSpectrum = 9,    // 10. INMP441 3-band bass/mid/treble spectrum
    MusicPulse = 10,      // 11. INMP441 center-out energy pulse
    MusicBeatStrobe = 11, // 12. INMP441 transient beat-synced rainbow
    Count = 12,
};

struct Rgb {
    uint8_t r = 0;
    uint8_t g = 0;
    uint8_t b = 0;
};

struct Rgbw {
    uint8_t r = 0;
    uint8_t g = 0;
    uint8_t b = 0;
    uint8_t w = 0;
};

struct PowerBudget {
    uint16_t max_total_ma = 3200;    // Default matches Phase 1 safety budget (3.2A, hardware ceiling 4.0A)
    uint16_t max_channel_ma = 1350;  // Per-channel harness budget (1.35A default, 2.0A PTC hard limit)
    uint16_t mcu_overhead_ma = 500;  // ESP32-S3 + Wi-Fi + mic + sensors reserve
    uint8_t ma_per_channel_full = 20; // ~20 mA per R/G/B/W emitter at 255
    uint8_t idle_ma_per_led = 1;     // Quiescent driver IC current
};

struct AudioBands {
    float bass = 0.0f;    // 0..1 normalized low-frequency energy
    float mid = 0.0f;     // 0..1 normalized mid-frequency energy
    float treble = 0.0f;  // 0..1 normalized high-frequency energy
    float peak = 0.0f;    // 0..1 instantaneous envelope
    bool beat = false;    // Transient beat trigger
};

struct FrameTelemetry {
    uint32_t estimated_ch_a_ma = 0;
    uint32_t estimated_ch_b_ma = 0;
    uint32_t estimated_total_ma = 0;
    float throttle_scale = 1.0f;
    bool current_limited = false;
};

}  // namespace biassync
