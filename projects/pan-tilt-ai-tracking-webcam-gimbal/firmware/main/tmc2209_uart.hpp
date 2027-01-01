#pragma once

#include <array>
#include <cstdint>

namespace trackcam {

/**
 * TMC2209 Single-Wire UART Datagram Builder (CRC-8 ATM polynomial 0x07).
 * Configures StealthChop2 silent operation, 1/16 microstepping + 256x interpolation,
 * and RMS phase current limiting (Pan 350 mA, Tilt 180 mA) over shared UART bus.
 */
class Tmc2209Protocol {
public:
    static constexpr uint8_t kRegGconf = 0x00;
    static constexpr uint8_t kRegIholdIrun = 0x10;
    static constexpr uint8_t kRegChopconf = 0x6C;

    static uint8_t crc8(const uint8_t* data, size_t len) {
        uint8_t crc = 0;
        for (size_t i = 0; i < len; ++i) {
            uint8_t b = data[i];
            for (int bit = 0; bit < 8; ++bit) {
                if ((crc >> 7) ^ (b & 0x01)) {
                    crc = static_cast<uint8_t>((crc << 1) ^ 0x07);
                } else {
                    crc = static_cast<uint8_t>(crc << 1);
                }
                b >>= 1;
            }
        }
        return crc;
    }

    static std::array<uint8_t, 8> buildWriteDatagram(uint8_t slave_addr, uint8_t reg, uint32_t value) {
        std::array<uint8_t, 8> pkt{};
        pkt[0] = 0x05; // Sync nibble
        pkt[1] = slave_addr & 0x03;
        pkt[2] = reg | 0x80; // Write bit
        pkt[3] = static_cast<uint8_t>((value >> 24) & 0xFF);
        pkt[4] = static_cast<uint8_t>((value >> 16) & 0xFF);
        pkt[5] = static_cast<uint8_t>((value >> 8) & 0xFF);
        pkt[6] = static_cast<uint8_t>(value & 0xFF);
        pkt[7] = crc8(pkt.data(), 7);
        return pkt;
    }

    /**
     * Compute CS (0..31) for 0.11 Ohm sense resistors (R3..R6 on TrackCam AI PCB), VSENSE=1 (0.180V).
     * I_rms = (CS + 1)/32 * (0.180 / (0.11 + 0.02)) / sqrt(2) ~= (CS + 1) * 30.6 mA.
     */
    static uint8_t currentMaToCs(uint16_t ma) {
        const float cs_f = (static_cast<float>(ma) / 30.6f) - 1.0f;
        if (cs_f <= 0.0f) return 0;
        if (cs_f >= 31.0f) return 31;
        return static_cast<uint8_t>(cs_f + 0.5f);
    }

    static uint32_t encodeIholdIrun(uint16_t run_ma, uint16_t hold_ma, uint8_t iholddelay = 6) {
        const uint32_t irun = currentMaToCs(run_ma);
        const uint32_t ihold = currentMaToCs(hold_ma);
        return (static_cast<uint32_t>(iholddelay & 0x0F) << 16) | ((irun & 0x1F) << 8) | (ihold & 0x1F);
    }
};

} // namespace trackcam
