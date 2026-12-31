#include "tps55288_codec.hpp"

#include <algorithm>

namespace minipsu::tps55288 {

std::pair<uint8_t, uint8_t> encode_vout_mv(uint16_t target_mv) {
    const uint16_t clamped = std::clamp(target_mv, kMinRegMv, kMaxRegMv);
    // 10-bit code with 20mV step from 800mV baseline (rounded to nearest step)
    const uint16_t code = static_cast<uint16_t>((clamped - kMinRegMv + (kStepMv / 2)) / kStepMv);
    const uint8_t lsb = static_cast<uint8_t>(code & 0xFFu);
    const uint8_t msb = static_cast<uint8_t>((code >> 8) & 0x03u);
    return {lsb, msb};
}

uint16_t decode_vout_mv(uint8_t ref_lsb, uint8_t ref_msb) {
    const uint16_t code = static_cast<uint16_t>(ref_lsb) |
                          static_cast<uint16_t>((ref_msb & 0x03u) << 8);
    const uint32_t mv = static_cast<uint32_t>(kMinRegMv) + static_cast<uint32_t>(code) * kStepMv;
    return static_cast<uint16_t>(std::min<uint32_t>(mv, kMaxRegMv));
}

uint8_t encode_iout_limit(uint16_t limit_ma, uint32_t shunt_uohm) {
    if (shunt_uohm == 0) {
        return 0x80u;
    }
    // Vsense_uv = limit_ma * shunt_uohm / 1000
    // Step = 500 uV (0.5 mV) per LSB, bits 6:0 (0..127 => 0..63.5 mV)
    const uint64_t vsense_uv = (static_cast<uint64_t>(limit_ma) * shunt_uohm) / 1000ULL;
    const uint64_t code = std::min<uint64_t>(127ULL, (vsense_uv + 250ULL) / 500ULL);
    return static_cast<uint8_t>(0x80u | static_cast<uint8_t>(code));
}

uint16_t decode_iout_limit_ma(uint8_t reg_val, uint32_t shunt_uohm) {
    if (shunt_uohm == 0 || (reg_val & 0x80u) == 0) {
        return 0;
    }
    const uint64_t code = reg_val & 0x7Fu;
    const uint64_t vsense_uv = code * 500ULL;
    return static_cast<uint16_t>((vsense_uv * 1000ULL + shunt_uohm / 2) / shunt_uohm);
}

StatusFlags decode_status(uint8_t status_reg) {
    StatusFlags flags{};
    flags.scp = (status_reg & 0x80u) != 0;
    flags.ocp = (status_reg & 0x40u) != 0;
    flags.ovp = (status_reg & 0x20u) != 0;
    flags.mode = static_cast<uint8_t>(status_reg & 0x03u);
    return flags;
}

}  // namespace minipsu::tps55288
