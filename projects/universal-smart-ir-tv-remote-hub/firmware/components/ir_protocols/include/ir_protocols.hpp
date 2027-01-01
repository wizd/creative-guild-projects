#pragma once

#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace irhub {

enum class IrProtocol : uint8_t {
    UNKNOWN = 0,
    NEC,
    NEC_REPEAT,
    SONY_SIRC,
    RC5,
    RC6,
    SAMSUNG32,
    AC_RAW
};

struct IrSymbol {
    uint16_t mark_us{0};   // Active IR LED carrier burst duration in microseconds
    uint16_t space_us{0};  // Idle gap duration in microseconds
};

struct IrFrame {
    IrProtocol protocol{IrProtocol::UNKNOWN};
    uint32_t address{0};
    uint32_t command{0};
    uint32_t raw_value{0};   // Packed protocol word (NEC/Samsung 32-bit, etc.)
    uint8_t bits{0};         // Bit count (12/15/20 for Sony, 14 for RC5, 20 for RC6, 32 for NEC/Samsung)
    bool toggle{false};      // RC5 / RC6 toggle bit
    uint32_t carrier_hz{38000};
    std::vector<IrSymbol> raw_symbols;  // Populated for AC_RAW or debug inspection
};

struct Sht40Reading {
    bool crc_ok{false};
    float temperature_c{0.0f};
    float humidity_rh{0.0f};
};

class IrCodec {
public:
    static const char* protocol_name(IrProtocol proto);
    static uint32_t default_carrier_hz(IrProtocol proto);

    // Encode structured protocol or AC_RAW frame into RMT-compatible mark/space pairs (1us resolution)
    static std::vector<IrSymbol> encode(const IrFrame& frame);

    // Decode captured RMT mark/space pairs into structured protocol (or AC_RAW fallback for long bursts)
    static IrFrame decode(const std::vector<IrSymbol>& symbols, uint8_t tolerance_pct = 25);

    // Filter sub-100us optical noise spikes from raw receiver captures
    static std::vector<IrSymbol> filter_glitches(const std::vector<IrSymbol>& symbols, uint16_t min_pulse_us = 120);

    // Compact lossless/10us-quantized serialization for AC long-frame storage & REST/MQTT transport
    static std::string encode_raw_compact(const std::vector<IrSymbol>& symbols, uint32_t carrier_hz = 38000);
    static std::optional<IrFrame> decode_raw_compact(const std::string& compact);

    // Sensirion SHT40 CRC-8 (poly 0x31, init 0xFF) & physical unit conversion
    static uint8_t sht40_crc8(uint8_t msb, uint8_t lsb);
    static Sht40Reading decode_sht40_bytes(const uint8_t data[6]);

private:
    static bool match_us(uint32_t measured, uint32_t expected, uint8_t tol_pct);
    static std::optional<IrFrame> try_decode_nec(const std::vector<IrSymbol>& s, uint8_t tol);
    static std::optional<IrFrame> try_decode_samsung32(const std::vector<IrSymbol>& s, uint8_t tol);
    static std::optional<IrFrame> try_decode_sony(const std::vector<IrSymbol>& s, uint8_t tol);
    static std::optional<IrFrame> try_decode_rc5(const std::vector<IrSymbol>& s, uint8_t tol);
    static std::optional<IrFrame> try_decode_rc6(const std::vector<IrSymbol>& s, uint8_t tol);
};

}  // namespace irhub
