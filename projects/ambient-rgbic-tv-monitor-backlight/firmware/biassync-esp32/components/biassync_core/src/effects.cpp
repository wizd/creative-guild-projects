#include "biassync/effects.hpp"
#include "biassync/color_pipeline.hpp"

#include <algorithm>
#include <cmath>

namespace biassync {

namespace {
constexpr float kTwoPi = 6.28318530718f;

float clamp01(float v) {
    return std::clamp(v, 0.0f, 1.0f);
}

uint8_t to_u8(float v) {
    return static_cast<uint8_t>(std::clamp(static_cast<int>(std::lround(v * 255.0f)), 0, 255));
}
}  // namespace

const char* EffectEngine::mode_name(BuiltinMode mode) {
    switch (mode) {
        case BuiltinMode::Bias6500K: return "Bias 6500K Eye-Care";
        case BuiltinMode::RainbowFlow: return "RGBIC Rainbow Flow";
        case BuiltinMode::AuroraGradient: return "Aurora Borealis";
        case BuiltinMode::CyberNeon: return "Cyber Neon Segments";
        case BuiltinMode::SunsetBreathe: return "Warm Sunset Breathe";
        case BuiltinMode::OceanWave: return "Deep Ocean Wave";
        case BuiltinMode::CinemaSubtle: return "Cinema Subtle Halo";
        case BuiltinMode::FireplaceEmber: return "Fireplace Embers";
        case BuiltinMode::CometChase: return "Dual Comet Chase";
        case BuiltinMode::MusicSpectrum: return "Music 3-Band Spectrum";
        case BuiltinMode::MusicPulse: return "Music Energy Pulse";
        case BuiltinMode::MusicBeatStrobe: return "Music Beat Rainbow";
        default: return "Unknown";
    }
}

Rgb EffectEngine::hsv_to_rgb(float h_deg, float s, float v) {
    float h = std::fmod(h_deg, 360.0f);
    if (h < 0.0f) h += 360.0f;
    s = clamp01(s);
    v = clamp01(v);

    const float c = v * s;
    const float x = c * (1.0f - std::fabs(std::fmod(h / 60.0f, 2.0f) - 1.0f));
    const float m = v - c;
    float r = 0, g = 0, b = 0;
    if (h < 60.0f) { r = c; g = x; }
    else if (h < 120.0f) { r = x; g = c; }
    else if (h < 180.0f) { g = c; b = x; }
    else if (h < 240.0f) { g = x; b = c; }
    else if (h < 300.0f) { r = x; b = c; }
    else { r = c; b = x; }
    return Rgb{to_u8(r + m), to_u8(g + m), to_u8(b + m)};
}

Rgb EffectEngine::lerp_rgb(Rgb a, Rgb b, float t) {
    t = clamp01(t);
    return Rgb{
        static_cast<uint8_t>(std::lround(a.r + (b.r - a.r) * t)),
        static_cast<uint8_t>(std::lround(a.g + (b.g - a.g) * t)),
        static_cast<uint8_t>(std::lround(a.b + (b.b - a.b) * t)),
    };
}

void EffectEngine::render(
    const EffectParams& params,
    uint32_t time_ms,
    const AudioBands& audio,
    Rgb* out_pixels,
    size_t count) {
    if (!out_pixels || count == 0) return;

    const float spd = 0.25f + (static_cast<float>(params.speed) / 255.0f) * 2.25f;
    const float t = (static_cast<float>(time_ms) * 0.001f) * spd;
    const float inten = 0.25f + (static_cast<float>(params.intensity) / 255.0f) * 0.75f;

    for (size_t i = 0; i < count; ++i) {
        const float u = count > 1 ? static_cast<float>(i) / static_cast<float>(count - 1) : 0.0f;
        const float center_dist = std::fabs(u - 0.5f) * 2.0f;

        switch (params.mode) {
            case BuiltinMode::Bias6500K: {
                out_pixels[i] = ColorPipeline::kD65BiasWhite;
                break;
            }
            case BuiltinMode::RainbowFlow: {
                const float hue = std::fmod(u * 360.0f + t * 55.0f, 360.0f);
                out_pixels[i] = hsv_to_rgb(hue, 0.92f, 1.0f);
                break;
            }
            case BuiltinMode::AuroraGradient: {
                const float wave = 0.5f + 0.5f * std::sin(u * kTwoPi * 1.5f + t * 0.9f);
                const float shimmer = 0.5f + 0.5f * std::cos(u * kTwoPi * 3.0f - t * 1.4f);
                const Rgb c1{12, 235, 195};
                const Rgb c2{60, 120, 255};
                const Rgb c3{165, 55, 245};
                const Rgb mix = wave < 0.5f
                    ? lerp_rgb(c1, c2, wave * 2.0f)
                    : lerp_rgb(c2, c3, (wave - 0.5f) * 2.0f);
                const float amp = 0.65f + 0.35f * shimmer * inten;
                out_pixels[i] = Rgb{
                    static_cast<uint8_t>(mix.r * amp),
                    static_cast<uint8_t>(mix.g * amp),
                    static_cast<uint8_t>(mix.b * amp),
                };
                break;
            }
            case BuiltinMode::CyberNeon: {
                const float phase = std::fmod(u * 3.0f + t * 0.35f, 3.0f);
                if (phase < 1.0f) out_pixels[i] = lerp_rgb(params.primary, params.secondary, phase);
                else if (phase < 2.0f) out_pixels[i] = lerp_rgb(params.secondary, params.tertiary, phase - 1.0f);
                else out_pixels[i] = lerp_rgb(params.tertiary, params.primary, phase - 2.0f);
                break;
            }
            case BuiltinMode::SunsetBreathe: {
                const float breath = 0.55f + 0.45f * (0.5f + 0.5f * std::sin(t * 1.2f));
                const Rgb base = lerp_rgb(Rgb{255, 85, 28}, Rgb{255, 188, 72}, 0.5f + 0.5f * std::sin(u * kTwoPi + t * 0.3f));
                out_pixels[i] = Rgb{
                    static_cast<uint8_t>(base.r * breath),
                    static_cast<uint8_t>(base.g * breath),
                    static_cast<uint8_t>(base.b * breath),
                };
                break;
            }
            case BuiltinMode::OceanWave: {
                const float w = 0.5f + 0.5f * std::sin(u * kTwoPi * 2.0f - t * 1.5f);
                out_pixels[i] = lerp_rgb(Rgb{8, 45, 140}, Rgb{18, 220, 235}, std::pow(w, 1.3f));
                break;
            }
            case BuiltinMode::CinemaSubtle: {
                const float drift = 0.85f + 0.15f * std::sin(u * kTwoPi + t * 0.4f);
                out_pixels[i] = Rgb{
                    static_cast<uint8_t>(180 * drift),
                    static_cast<uint8_t>(155 * drift),
                    static_cast<uint8_t>(132 * drift),
                };
                break;
            }
            case BuiltinMode::FireplaceEmber: {
                const float n1 = 0.5f + 0.5f * std::sin(u * 23.0f + t * 5.2f);
                const float n2 = 0.5f + 0.5f * std::sin(u * 41.0f - t * 8.1f);
                const float flicker = clamp01(0.35f + 0.65f * (0.6f * n1 + 0.4f * n2) * inten);
                out_pixels[i] = lerp_rgb(Rgb{95, 14, 0}, Rgb{255, 140, 24}, flicker);
                break;
            }
            case BuiltinMode::CometChase: {
                const float head = std::fmod(t * 0.45f, 1.0f);
                float d = head - u;
                if (d < 0.0f) d += 1.0f;
                const float tail = d < 0.25f ? std::pow(1.0f - d / 0.25f, 2.2f) : 0.0f;
                out_pixels[i] = lerp_rgb(Rgb{10, 14, 28}, params.primary, tail);
                break;
            }
            case BuiltinMode::MusicSpectrum: {
                // Split perimeter symmetrically: bass in center, mid on flanks, treble at edges
                float level = 0.0f;
                Rgb band_col{};
                if (center_dist < 0.33f) {
                    level = audio.bass;
                    band_col = Rgb{255, 45, 95};
                } else if (center_dist < 0.66f) {
                    level = audio.mid;
                    band_col = Rgb{40, 225, 185};
                } else {
                    level = audio.treble;
                    band_col = Rgb{95, 130, 255};
                }
                const float lit = clamp01(0.12f + level * 1.15f * inten);
                out_pixels[i] = Rgb{
                    static_cast<uint8_t>(band_col.r * lit),
                    static_cast<uint8_t>(band_col.g * lit),
                    static_cast<uint8_t>(band_col.b * lit),
                };
                break;
            }
            case BuiltinMode::MusicPulse: {
                const float radius = clamp01(audio.peak * 1.25f * inten);
                const float mask = center_dist <= radius ? (1.0f - center_dist / std::max(radius, 0.01f)) : 0.05f;
                const Rgb col = lerp_rgb(params.secondary, params.primary, center_dist);
                out_pixels[i] = Rgb{
                    static_cast<uint8_t>(col.r * mask),
                    static_cast<uint8_t>(col.g * mask),
                    static_cast<uint8_t>(col.b * mask),
                };
                break;
            }
            case BuiltinMode::MusicBeatStrobe: {
                const float hue = std::fmod(u * 180.0f + t * 90.0f + (audio.beat ? 90.0f : 0.0f), 360.0f);
                const float val = clamp01(0.22f + audio.bass * 0.55f + (audio.beat ? 0.35f : 0.0f));
                out_pixels[i] = hsv_to_rgb(hue, 0.95f, val);
                break;
            }
            default:
                out_pixels[i] = Rgb{0, 0, 0};
                break;
        }
    }
}

}  // namespace biassync
