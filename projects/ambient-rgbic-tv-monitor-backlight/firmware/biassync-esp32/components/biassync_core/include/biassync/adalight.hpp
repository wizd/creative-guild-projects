#pragma once

#include "biassync/types.hpp"
#include <array>
#include <cstddef>
#include <cstdint>

namespace biassync {

// Hyperion / Adalight binary stream parser:
// Header: 'A', 'd', 'a', count_hi, count_lo, checksum (count_hi ^ count_lo ^ 0x55)
// where led_count = ((count_hi << 8) | count_lo) + 1
// Payload: led_count * 3 bytes (R, G, B)
class AdalightParser {
public:
    explicit AdalightParser(uint16_t max_leds = kMaxTotalLeds);

    void reset();

    // Feeds a chunk of serial bytes. Returns true whenever at least one complete frame finished.
    bool feed(const uint8_t* data, size_t len);

    // Encodes an RGB frame into Adalight wire format. Returns bytes written (0 on overflow).
    static size_t encode(const Rgb* pixels, uint16_t led_count, uint8_t* out, size_t out_cap);

    uint16_t last_led_count() const { return last_led_count_; }
    uint32_t frames_decoded() const { return frames_decoded_; }
    uint32_t checksum_errors() const { return checksum_errors_; }
    const Rgb* frame_data() const { return frame_buf_.data(); }

private:
    enum class State : uint8_t {
        WaitA,
        WaitD,
        WaitA2,
        WaitHi,
        WaitLo,
        WaitChk,
        Payload,
    };

    uint16_t max_leds_;
    State state_ = State::WaitA;
    uint8_t hdr_hi_ = 0;
    uint8_t hdr_lo_ = 0;
    uint16_t expected_leds_ = 0;
    size_t payload_bytes_expected_ = 0;
    size_t payload_bytes_seen_ = 0;
    uint8_t rgb_scratch_[3]{};
    uint8_t rgb_idx_ = 0;

    uint16_t last_led_count_ = 0;
    uint32_t frames_decoded_ = 0;
    uint32_t checksum_errors_ = 0;
    std::array<Rgb, kMaxTotalLeds> staging_buf_{};
    std::array<Rgb, kMaxTotalLeds> frame_buf_{};
};

}  // namespace biassync
