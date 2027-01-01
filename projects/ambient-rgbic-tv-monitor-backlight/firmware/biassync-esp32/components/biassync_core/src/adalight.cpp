#include "biassync/adalight.hpp"

#include <algorithm>
#include <cstring>

namespace biassync {

AdalightParser::AdalightParser(uint16_t max_leds)
    : max_leds_(std::min<uint16_t>(max_leds, kMaxTotalLeds)) {}

void AdalightParser::reset() {
    state_ = State::WaitA;
    hdr_hi_ = 0;
    hdr_lo_ = 0;
    expected_leds_ = 0;
    payload_bytes_expected_ = 0;
    payload_bytes_seen_ = 0;
    rgb_idx_ = 0;
}

bool AdalightParser::feed(const uint8_t* data, size_t len) {
    if (!data || len == 0) return false;
    bool completed = false;

    for (size_t i = 0; i < len; ++i) {
        const uint8_t b = data[i];
        switch (state_) {
            case State::WaitA:
                if (b == 'A') state_ = State::WaitD;
                break;

            case State::WaitD:
                if (b == 'd') {
                    state_ = State::WaitA2;
                } else if (b == 'A') {
                    state_ = State::WaitD;
                } else {
                    state_ = State::WaitA;
                }
                break;

            case State::WaitA2:
                if (b == 'a') {
                    state_ = State::WaitHi;
                } else if (b == 'A') {
                    state_ = State::WaitD;
                } else {
                    state_ = State::WaitA;
                }
                break;

            case State::WaitHi:
                hdr_hi_ = b;
                state_ = State::WaitLo;
                break;

            case State::WaitLo:
                hdr_lo_ = b;
                state_ = State::WaitChk;
                break;

            case State::WaitChk: {
                const uint8_t expected_chk = static_cast<uint8_t>(hdr_hi_ ^ hdr_lo_ ^ 0x55U);
                if (b != expected_chk) {
                    ++checksum_errors_;
                    state_ = (b == 'A') ? State::WaitD : State::WaitA;
                    break;
                }
                const uint32_t count = ((static_cast<uint32_t>(hdr_hi_) << 8) | hdr_lo_) + 1U;
                if (count == 0 || count > 2048U) {
                    ++checksum_errors_;
                    state_ = State::WaitA;
                    break;
                }
                expected_leds_ = static_cast<uint16_t>(count);
                payload_bytes_expected_ = static_cast<size_t>(count) * 3U;
                payload_bytes_seen_ = 0;
                rgb_idx_ = 0;
                state_ = State::Payload;
                break;
            }

            case State::Payload: {
                rgb_scratch_[rgb_idx_++] = b;
                ++payload_bytes_seen_;
                if (rgb_idx_ == 3) {
                    const size_t led_idx = (payload_bytes_seen_ / 3U) - 1U;
                    if (led_idx < max_leds_) {
                        staging_buf_[led_idx] = Rgb{rgb_scratch_[0], rgb_scratch_[1], rgb_scratch_[2]};
                    }
                    rgb_idx_ = 0;
                }
                if (payload_bytes_seen_ >= payload_bytes_expected_) {
                    const uint16_t commit_count = std::min<uint16_t>(expected_leds_, max_leds_);
                    std::copy_n(staging_buf_.data(), commit_count, frame_buf_.data());
                    last_led_count_ = commit_count;
                    ++frames_decoded_;
                    completed = true;
                    state_ = State::WaitA;
                }
                break;
            }
        }
    }

    return completed;
}

size_t AdalightParser::encode(const Rgb* pixels, uint16_t led_count, uint8_t* out, size_t out_cap) {
    if (!pixels || !out || led_count == 0) return 0;
    const size_t total_len = 6U + static_cast<size_t>(led_count) * 3U;
    if (out_cap < total_len) return 0;

    const uint16_t count_minus_1 = static_cast<uint16_t>(led_count - 1U);
    const uint8_t hi = static_cast<uint8_t>((count_minus_1 >> 8) & 0xFFU);
    const uint8_t lo = static_cast<uint8_t>(count_minus_1 & 0xFFU);

    out[0] = 'A';
    out[1] = 'd';
    out[2] = 'a';
    out[3] = hi;
    out[4] = lo;
    out[5] = static_cast<uint8_t>(hi ^ lo ^ 0x55U);

    for (uint16_t i = 0; i < led_count; ++i) {
        const size_t off = 6U + static_cast<size_t>(i) * 3U;
        out[off + 0] = pixels[i].r;
        out[off + 1] = pixels[i].g;
        out[off + 2] = pixels[i].b;
    }
    return total_len;
}

}  // namespace biassync
