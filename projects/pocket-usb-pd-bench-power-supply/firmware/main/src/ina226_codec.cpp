#include "ina226_codec.hpp"

#include <algorithm>
#include <limits>

namespace minipsu::ina226 {

uint16_t compute_calibration(uint32_t shunt_uohm, uint32_t current_lsb_ua) {
    if (shunt_uohm == 0 || current_lsb_ua == 0) {
        return 0;
    }
    // CAL = trunc(0.00512 / (Current_LSB_A * Rshunt_Ohm))
    //     = trunc(5,120,000,000 / (current_lsb_ua * shunt_uohm))
    const uint64_t denom = static_cast<uint64_t>(shunt_uohm) * static_cast<uint64_t>(current_lsb_ua);
    const uint64_t cal = 5120000000ULL / denom;
    return static_cast<uint16_t>(std::min<uint64_t>(cal, 0x7FFFu));
}

uint16_t raw_bus_to_mv(uint16_t raw_bus) {
    // 1.25 mV per LSB => (raw_bus * 5 + 2) / 4
    const uint32_t mv = (static_cast<uint32_t>(raw_bus) * 5u + 2u) / 4u;
    return static_cast<uint16_t>(std::min<uint32_t>(mv, 65535u));
}

int16_t raw_shunt_to_ma(int16_t raw_shunt, uint32_t shunt_uohm) {
    if (shunt_uohm == 0) {
        return 0;
    }
    // Shunt voltage in nV = raw_shunt * 2500
    // Current in mA = (raw_shunt * 2500) / shunt_uohm
    const int64_t num = static_cast<int64_t>(raw_shunt) * 2500LL;
    const int64_t half = static_cast<int64_t>(shunt_uohm) / 2LL;
    const int64_t ma = (num >= 0) ? ((num + half) / static_cast<int64_t>(shunt_uohm))
                                  : ((num - half) / static_cast<int64_t>(shunt_uohm));
    return static_cast<int16_t>(std::clamp<int64_t>(
        ma, std::numeric_limits<int16_t>::min(), std::numeric_limits<int16_t>::max()));
}

int16_t raw_current_to_ma(int16_t raw_current, uint32_t current_lsb_ua) {
    const int64_t ua = static_cast<int64_t>(raw_current) * static_cast<int64_t>(current_lsb_ua);
    const int64_t ma = (ua >= 0) ? ((ua + 500LL) / 1000LL) : ((ua - 500LL) / 1000LL);
    return static_cast<int16_t>(std::clamp<int64_t>(
        ma, std::numeric_limits<int16_t>::min(), std::numeric_limits<int16_t>::max()));
}

uint32_t compute_power_mw(uint16_t v_mv, int16_t i_ma) {
    if (i_ma <= 0) {
        return 0;
    }
    const uint64_t uv_ma = static_cast<uint64_t>(v_mv) * static_cast<uint64_t>(i_ma);
    return static_cast<uint32_t>((uv_ma + 500ULL) / 1000ULL);
}

}  // namespace minipsu::ina226
