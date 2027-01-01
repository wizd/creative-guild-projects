#include "biassync/adalight.hpp"
#include "biassync/audio_dsp.hpp"
#include "biassync/color_pipeline.hpp"
#include "biassync/effects.hpp"
#include "biassync/network_sync.hpp"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

using namespace biassync;

static int g_passed = 0;
static int g_failed = 0;

#define EXPECT_TRUE(cond, msg)                                                 \
    do {                                                                       \
        if (cond) {                                                            \
            ++g_passed;                                                        \
        } else {                                                               \
            ++g_failed;                                                        \
            std::fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, msg); \
        }                                                                      \
    } while (0)

static void test_gamma_22_and_calibration() {
    ColorPipeline pipe(2.2f);
    pipe.set_white_balance(1.0f, 1.0f, 1.0f);

    EXPECT_TRUE(pipe.apply_gamma(0) == 0, "gamma(0) == 0");
    EXPECT_TRUE(pipe.apply_gamma(255) == 255, "gamma(255) == 255");

    // 128/255 = 0.50196 -> 0.50196^2.2 = 0.21948 -> ~56
    const uint8_t mid = pipe.apply_gamma(128);
    EXPECT_TRUE(mid >= 54 && mid <= 58, "gamma 2.2 midpoint ~56");

    // Monotonicity check across all 256 levels
    bool monotonic = true;
    for (int i = 1; i < 256; ++i) {
        if (pipe.apply_gamma(static_cast<uint8_t>(i)) < pipe.apply_gamma(static_cast<uint8_t>(i - 1))) {
            monotonic = false;
            break;
        }
    }
    EXPECT_TRUE(monotonic, "gamma 2.2 LUT is strictly non-decreasing");

    // SK6812 RGBW white extraction check
    pipe.set_strip_type(StripType::SK6812_GRBW);
    const Rgbw w_pure = pipe.to_rgbw(Rgb{200, 200, 200});
    EXPECT_TRUE(w_pure.r == 0 && w_pure.g == 0 && w_pure.b == 0 && w_pure.w == 200, "pure white moves to W die");

    const Rgbw warm = pipe.to_rgbw(Rgb{220, 180, 100});
    EXPECT_TRUE(warm.w == 100 && warm.r == 120 && warm.g == 80 && warm.b == 0, "warm color extracts min channel to W");
}

static void test_dual_channel_current_limiter() {
    ColorPipeline pipe(2.2f);
    pipe.set_white_balance(1.0f, 1.0f, 1.0f);
    pipe.set_brightness(255);
    pipe.set_strip_type(StripType::WS2812B_GRB);

    PowerBudget budget{};
    budget.max_total_ma = 3200;
    budget.max_channel_ma = 1350;
    budget.mcu_overhead_ma = 500;
    pipe.set_power_budget(budget);

    // 180 full-white WS2812B LEDs would draw ~10.98 A unlimited — must throttle below 1350 mA/ch & 3200 mA total
    std::vector<Rgb> pixels(180, Rgb{255, 255, 255});
    std::vector<uint8_t> wire_a(90 * 3, 0);
    std::vector<uint8_t> wire_b(90 * 3, 0);

    const FrameTelemetry tel = pipe.process_frame(
        pixels.data(), pixels.size(), 90, wire_a.data(), wire_a.size(), wire_b.data(), wire_b.size());

    EXPECT_TRUE(tel.current_limited, "full white 180 LEDs triggers current limiter");
    EXPECT_TRUE(tel.estimated_ch_a_ma <= budget.max_channel_ma, "CH_A within 1350 mA budget");
    EXPECT_TRUE(tel.estimated_ch_b_ma <= budget.max_channel_ma, "CH_B within 1350 mA budget");
    EXPECT_TRUE(tel.estimated_total_ma <= budget.max_total_ma, "Total within 3200 mA budget");
    EXPECT_TRUE(wire_a[0] > 0 && wire_a[0] < 100, "Output throttled smoothly without blacking out");
}

static void test_adalight_protocol_streaming() {
    AdalightParser parser(300);
    std::vector<Rgb> tx(120);
    for (size_t i = 0; i < tx.size(); ++i) {
        tx[i] = Rgb{
            static_cast<uint8_t>((i * 7) & 0xFF),
            static_cast<uint8_t>((i * 13 + 40) & 0xFF),
            static_cast<uint8_t>((255 - i * 2) & 0xFF),
        };
    }

    std::vector<uint8_t> pkt(6 + tx.size() * 3);
    const size_t n = AdalightParser::encode(tx.data(), static_cast<uint16_t>(tx.size()), pkt.data(), pkt.size());
    EXPECT_TRUE(n == pkt.size(), "Adalight encode size exact");

    // Prefix with random serial noise + a corrupted header before valid packet
    std::vector<uint8_t> stream = {0x00, 0xFF, 'A', 'd', 'a', 0x00, 0x10, 0x00};  // bad checksum
    stream.insert(stream.end(), pkt.begin(), pkt.end());

    // Feed in uneven chunks simulating USB-CDC fragmentation
    bool got_frame = false;
    for (size_t pos = 0; pos < stream.size(); pos += 17) {
        const size_t chunk = std::min<size_t>(17, stream.size() - pos);
        if (parser.feed(stream.data() + pos, chunk)) got_frame = true;
    }

    EXPECT_TRUE(got_frame, "Adalight decoded fragmented stream");
    EXPECT_TRUE(parser.frames_decoded() == 1, "exactly 1 valid frame decoded");
    EXPECT_TRUE(parser.checksum_errors() == 1, "1 corrupted header rejected");
    EXPECT_TRUE(parser.last_led_count() == 120, "120 LEDs decoded");

    bool pixel_match = true;
    for (size_t i = 0; i < tx.size(); ++i) {
        const Rgb got = parser.frame_data()[i];
        if (got.r != tx[i].r || got.g != tx[i].g || got.b != tx[i].b) {
            pixel_match = false;
            break;
        }
    }
    EXPECT_TRUE(pixel_match, "all 120 Adalight pixels match byte-for-byte");
}

static void test_ddp_and_e131_protocols() {
    std::vector<Rgb> buf(300);
    const Rgb sample[3] = {{10, 20, 30}, {40, 50, 60}, {200, 100, 50}};
    uint8_t ddp_pkt[64]{};
    const size_t ddp_len = DdpProtocol::encode(sample, 10, 3, 5, true, ddp_pkt, sizeof(ddp_pkt));
    EXPECT_TRUE(ddp_len == 19, "DDP encode 10-byte header + 9-byte RGB");

    const PacketParseResult dr = DdpProtocol::parse(ddp_pkt, ddp_len, buf.data(), 300);
    EXPECT_TRUE(dr.valid && dr.push_frame && dr.start_led == 10 && dr.leds_written == 3, "DDP parse metadata valid");
    EXPECT_TRUE(buf[12].r == 200 && buf[12].g == 100 && buf[12].b == 50, "DDP pixel offset mapping exact");

    // Build minimal valid E1.31 sACN Universe 2 packet (base universe 1 -> start LED 170)
    std::vector<uint8_t> sacn(126 + 6, 0);
    const char acn_id[12] = {'A', 'S', 'C', '-', 'E', '1', '.', '1', '7', 0, 0, 0};
    for (int i = 0; i < 12; ++i) sacn[4 + i] = static_cast<uint8_t>(acn_id[i]);
    sacn[113] = 0;
    sacn[114] = 2;   // Universe 2
    sacn[123] = 0;
    sacn[124] = 7;   // 1 start code + 6 DMX channels (2 LEDs)
    sacn[125] = 0;   // DMX start code
    sacn[126] = 11; sacn[127] = 22; sacn[128] = 33;
    sacn[129] = 44; sacn[130] = 55; sacn[131] = 66;

    const PacketParseResult er = E131Protocol::parse(sacn.data(), sacn.size(), 1, buf.data(), 300);
    EXPECT_TRUE(er.valid && er.universe == 2 && er.start_led == 170 && er.leds_written == 2, "E1.31 universe 2 offset 170");
    EXPECT_TRUE(buf[171].r == 44 && buf[171].g == 55 && buf[171].b == 66, "E1.31 pixel values exact");
}

static void test_12_effects_and_audio_dsp() {
    AudioDsp dsp(16000);
    std::vector<int16_t> bass_tone(256);
    for (size_t i = 0; i < bass_tone.size(); ++i) {
        const float s = std::sin(2.0f * 3.14159265f * 100.0f * static_cast<float>(i) / 16000.0f);
        bass_tone[i] = static_cast<int16_t>(s * 24000.0f);
    }
    AudioBands bands{};
    for (int k = 0; k < 4; ++k) {
        bands = dsp.process_block(bass_tone.data(), bass_tone.size());
    }
    EXPECT_TRUE(bands.bass > bands.treble && bands.bass > 0.3f, "AudioDsp separates 100Hz bass from treble");

    std::vector<Rgb> out(120);
    for (uint8_t m = 0; m < static_cast<uint8_t>(BuiltinMode::Count); ++m) {
        EffectParams ep{};
        ep.mode = static_cast<BuiltinMode>(m);
        EffectEngine::render(ep, 12345, bands, out.data(), out.size());
        uint32_t energy = 0;
        for (const auto& px : out) energy += px.r + px.g + px.b;
        EXPECT_TRUE(energy > 0, EffectEngine::mode_name(ep.mode));
    }

    // Verify Bias6500K outputs exact D65 bias white across all LEDs
    EffectParams bias{};
    bias.mode = BuiltinMode::Bias6500K;
    EffectEngine::render(bias, 0, AudioBands{}, out.data(), out.size());
    EXPECT_TRUE(
        out[0].r == ColorPipeline::kD65BiasWhite.r &&
        out[0].g == ColorPipeline::kD65BiasWhite.g &&
        out[0].b == ColorPipeline::kD65BiasWhite.b,
        "Bias6500K outputs calibrated D65 white");
}

int main() {
    test_gamma_22_and_calibration();
    test_dual_channel_current_limiter();
    test_adalight_protocol_streaming();
    test_ddp_and_e131_protocols();
    test_12_effects_and_audio_dsp();

    std::printf("BiasSync Core Unit Tests: %d passed, %d failed.\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
