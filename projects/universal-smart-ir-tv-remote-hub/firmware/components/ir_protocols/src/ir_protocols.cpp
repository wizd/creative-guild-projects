#include "ir_protocols.hpp"

#include <algorithm>
#include <cmath>
#include <sstream>

namespace irhub {

namespace {

// Convert alternating mark/space symbols into unit-time Manchester half-bit level stream (1=mark, 0=space)
std::vector<uint8_t> expand_manchester_halfbits(const std::vector<IrSymbol>& syms, uint32_t unit_us, size_t max_units) {
    std::vector<uint8_t> levels;
    levels.reserve(max_units);
    auto push_units = [&](uint8_t lvl, uint16_t dur_us) {
        if (dur_us == 0) return;
        uint32_t count = (dur_us + unit_us / 2) / unit_us;
        if (count == 0) count = 1;
        // Clamp final trailing idle space so we don't blow up memory
        if (lvl == 0 && count > 8) count = 8;
        for (uint32_t i = 0; i < count && levels.size() < max_units; ++i) {
            levels.push_back(lvl);
        }
    };
    for (const auto& sym : syms) {
        push_units(1, sym.mark_us);
        push_units(0, sym.space_us);
        if (levels.size() >= max_units) break;
    }
    return levels;
}

// Collapse a level stream (1=mark, 0=space) back into RMT mark/space symbol pairs
std::vector<IrSymbol> collapse_levels_to_symbols(const std::vector<uint8_t>& levels, uint16_t unit_us) {
    std::vector<IrSymbol> out;
    size_t i = 0;
    while (i < levels.size() && levels[i] == 0) {
        ++i;
    }
    while (i < levels.size()) {
        uint32_t mark_cnt = 0;
        while (i < levels.size() && levels[i] == 1) {
            ++mark_cnt;
            ++i;
        }
        uint32_t space_cnt = 0;
        while (i < levels.size() && levels[i] == 0) {
            ++space_cnt;
            ++i;
        }
        if (mark_cnt > 0) {
            IrSymbol sym;
            sym.mark_us = static_cast<uint16_t>(std::min<uint32_t>(mark_cnt * unit_us, 65000));
            sym.space_us = static_cast<uint16_t>(
                space_cnt > 0 ? std::min<uint32_t>(space_cnt * unit_us, 65000) : 10000);
            out.push_back(sym);
        }
    }
    return out;
}

}  // namespace

const char* IrCodec::protocol_name(IrProtocol proto) {
    switch (proto) {
        case IrProtocol::NEC: return "NEC";
        case IrProtocol::NEC_REPEAT: return "NEC_REPEAT";
        case IrProtocol::SONY_SIRC: return "SONY_SIRC";
        case IrProtocol::RC5: return "RC5";
        case IrProtocol::RC6: return "RC6";
        case IrProtocol::SAMSUNG32: return "SAMSUNG32";
        case IrProtocol::AC_RAW: return "AC_RAW";
        default: return "UNKNOWN";
    }
}

uint32_t IrCodec::default_carrier_hz(IrProtocol proto) {
    switch (proto) {
        case IrProtocol::SONY_SIRC: return 40000;
        case IrProtocol::RC5:
        case IrProtocol::RC6: return 36000;
        default: return 38000;
    }
}

bool IrCodec::match_us(uint32_t measured, uint32_t expected, uint8_t tol_pct) {
    const uint32_t margin = std::max<uint32_t>(100, (expected * tol_pct) / 100);
    const uint32_t lo = expected > margin ? expected - margin : 0;
    const uint32_t hi = expected + margin;
    return measured >= lo && measured <= hi;
}

std::vector<IrSymbol> IrCodec::encode(const IrFrame& frame) {
    std::vector<IrSymbol> syms;

    if (frame.protocol == IrProtocol::NEC) {
        uint32_t payload = frame.raw_value;
        if (payload == 0) {
            uint8_t addr_lo = static_cast<uint8_t>(frame.address & 0xFF);
            uint8_t addr_hi = frame.address > 0xFF
                                  ? static_cast<uint8_t>((frame.address >> 8) & 0xFF)
                                  : static_cast<uint8_t>(~addr_lo);
            uint8_t cmd = static_cast<uint8_t>(frame.command & 0xFF);
            uint8_t cmd_inv = static_cast<uint8_t>(~cmd);
            payload = static_cast<uint32_t>(addr_lo) | (static_cast<uint32_t>(addr_hi) << 8) |
                      (static_cast<uint32_t>(cmd) << 16) | (static_cast<uint32_t>(cmd_inv) << 24);
        }
        syms.reserve(34);
        syms.push_back({9000, 4500});
        for (int i = 0; i < 32; ++i) {
            bool bit = (payload >> i) & 1U;
            syms.push_back({562, static_cast<uint16_t>(bit ? 1687 : 562)});
        }
        syms.push_back({562, 10000});
        return syms;
    }

    if (frame.protocol == IrProtocol::NEC_REPEAT) {
        return {{9000, 2250}, {562, 10000}};
    }

    if (frame.protocol == IrProtocol::SAMSUNG32) {
        uint32_t payload = frame.raw_value;
        if (payload == 0) {
            uint8_t addr = static_cast<uint8_t>(frame.address & 0xFF);
            uint8_t cmd = static_cast<uint8_t>(frame.command & 0xFF);
            uint8_t cmd_inv = static_cast<uint8_t>(~cmd);
            payload = static_cast<uint32_t>(addr) | (static_cast<uint32_t>(addr) << 8) |
                      (static_cast<uint32_t>(cmd) << 16) | (static_cast<uint32_t>(cmd_inv) << 24);
        }
        syms.reserve(34);
        syms.push_back({4500, 4500});
        for (int i = 0; i < 32; ++i) {
            bool bit = (payload >> i) & 1U;
            syms.push_back({560, static_cast<uint16_t>(bit ? 1690 : 560)});
        }
        syms.push_back({560, 10000});
        return syms;
    }

    if (frame.protocol == IrProtocol::SONY_SIRC) {
        uint8_t bits = (frame.bits == 15 || frame.bits == 20) ? frame.bits : 12;
        uint32_t payload = frame.raw_value;
        if (payload == 0) {
            payload = (frame.command & 0x7FU) | ((frame.address & 0x1FFFU) << 7);
        }
        syms.reserve(bits + 1);
        syms.push_back({2400, 600});
        for (uint8_t i = 0; i < bits; ++i) {
            bool bit = (payload >> i) & 1U;
            uint16_t sp = (i + 1 == bits) ? 12000 : 600;
            syms.push_back({static_cast<uint16_t>(bit ? 1200 : 600), sp});
        }
        return syms;
    }

    if (frame.protocol == IrProtocol::RC5) {
        // 14-bit Manchester bi-phase (unit = 889us):
        // bit13 = S1 (1), bit12 = S2 (inverted cmd bit6), bit11 = toggle, bits10..6 = addr(5), bits5..0 = cmd(6)
        uint16_t word = static_cast<uint16_t>(frame.raw_value & 0x3FFFU);
        if (word == 0) {
            uint16_t s1 = 1U;
            uint16_t s2 = ((frame.command & 0x40U) == 0) ? 1U : 0U;
            uint16_t t = frame.toggle ? 1U : 0U;
            uint16_t addr = static_cast<uint16_t>(frame.address & 0x1FU);
            uint16_t cmd = static_cast<uint16_t>(frame.command & 0x3FU);
            word = static_cast<uint16_t>((s1 << 13) | (s2 << 12) | (t << 11) | (addr << 6) | cmd);
        }
        std::vector<uint8_t> halfbits;
        halfbits.reserve(28);
        for (int b = 13; b >= 0; --b) {
            bool bit = (word >> b) & 1U;
            // RC5: logic 1 = space then mark (0,1); logic 0 = mark then space (1,0)
            if (bit) {
                halfbits.push_back(0);
                halfbits.push_back(1);
            } else {
                halfbits.push_back(1);
                halfbits.push_back(0);
            }
        }
        return collapse_levels_to_symbols(halfbits, 889);
    }

    if (frame.protocol == IrProtocol::RC6) {
        // RC6 Mode 0 (unit T = 444us):
        // Leader: 6T mark (2666us), 2T space (889us)
        // Start bit (1): 1T mark + 1T space
        // Mode bits (3 bits = 000): each 1T+1T (1=mark-space, 0=space-mark)
        // Trailer bit (toggle): double-width 2T+2T
        // Payload: 8-bit address + 8-bit command (16 bits MSB-first)
        std::vector<uint8_t> units;
        units.reserve(64);
        // Leader: 6 mark, 2 space
        for (int i = 0; i < 6; ++i) units.push_back(1);
        for (int i = 0; i < 2; ++i) units.push_back(0);

        auto push_rc6_bit = [&](bool bit, int width) {
            // RC6: logic 1 = mark then space; logic 0 = space then mark
            for (int i = 0; i < width; ++i) units.push_back(bit ? 1 : 0);
            for (int i = 0; i < width; ++i) units.push_back(bit ? 0 : 1);
        };

        push_rc6_bit(true, 1);          // Start bit = 1
        push_rc6_bit(false, 1);         // Mode bit 2 = 0
        push_rc6_bit(false, 1);         // Mode bit 1 = 0
        push_rc6_bit(false, 1);         // Mode bit 0 = 0
        push_rc6_bit(frame.toggle, 2);  // Double-width trailer toggle bit

        uint16_t payload = static_cast<uint16_t>(frame.raw_value & 0xFFFFU);
        if (payload == 0) {
            payload = static_cast<uint16_t>(((frame.address & 0xFFU) << 8) | (frame.command & 0xFFU));
        }
        for (int b = 15; b >= 0; --b) {
            push_rc6_bit((payload >> b) & 1U, 1);
        }
        return collapse_levels_to_symbols(units, 444);
    }

    if (frame.protocol == IrProtocol::AC_RAW) {
        return frame.raw_symbols;
    }

    return {};
}

std::vector<IrSymbol> IrCodec::filter_glitches(const std::vector<IrSymbol>& symbols, uint16_t min_pulse_us) {
    std::vector<IrSymbol> clean;
    clean.reserve(symbols.size());
    for (const auto& s : symbols) {
        if (s.mark_us >= min_pulse_us) {
            clean.push_back(s);
        }
    }
    return clean;
}

std::optional<IrFrame> IrCodec::try_decode_nec(const std::vector<IrSymbol>& s, uint8_t tol) {
    if (s.size() == 2 && match_us(s[0].mark_us, 9000, tol) && match_us(s[0].space_us, 2250, tol) &&
        match_us(s[1].mark_us, 562, tol)) {
        IrFrame f;
        f.protocol = IrProtocol::NEC_REPEAT;
        f.carrier_hz = 38000;
        return f;
    }
    if (s.size() < 34) return std::nullopt;
    if (!match_us(s[0].mark_us, 9000, tol) || !match_us(s[0].space_us, 4500, tol)) return std::nullopt;

    uint32_t data = 0;
    for (int i = 0; i < 32; ++i) {
        const auto& bit_sym = s[1 + i];
        if (!match_us(bit_sym.mark_us, 562, tol)) return std::nullopt;
        if (match_us(bit_sym.space_us, 1687, tol)) {
            data |= (1U << i);
        } else if (!match_us(bit_sym.space_us, 562, tol)) {
            return std::nullopt;
        }
    }
    if (!match_us(s[33].mark_us, 562, tol)) return std::nullopt;

    uint8_t addr_lo = static_cast<uint8_t>(data & 0xFFU);
    uint8_t addr_hi = static_cast<uint8_t>((data >> 8) & 0xFFU);
    uint8_t cmd = static_cast<uint8_t>((data >> 16) & 0xFFU);
    uint8_t cmd_inv = static_cast<uint8_t>((data >> 24) & 0xFFU);
    if (static_cast<uint8_t>(cmd ^ cmd_inv) != 0xFFU) {
        return std::nullopt;  // Corrupted command inverse byte
    }

    IrFrame f;
    f.protocol = IrProtocol::NEC;
    f.bits = 32;
    f.raw_value = data;
    f.address = (static_cast<uint8_t>(addr_lo ^ addr_hi) == 0xFFU)
                    ? addr_lo
                    : (static_cast<uint32_t>(addr_lo) | (static_cast<uint32_t>(addr_hi) << 8));
    f.command = cmd;
    f.carrier_hz = 38000;
    return f;
}

std::optional<IrFrame> IrCodec::try_decode_samsung32(const std::vector<IrSymbol>& s, uint8_t tol) {
    if (s.size() < 34) return std::nullopt;
    if (!match_us(s[0].mark_us, 4500, tol) || !match_us(s[0].space_us, 4500, tol)) return std::nullopt;

    uint32_t data = 0;
    for (int i = 0; i < 32; ++i) {
        const auto& bit_sym = s[1 + i];
        if (!match_us(bit_sym.mark_us, 560, tol)) return std::nullopt;
        if (match_us(bit_sym.space_us, 1690, tol)) {
            data |= (1U << i);
        } else if (!match_us(bit_sym.space_us, 560, tol)) {
            return std::nullopt;
        }
    }
    if (!match_us(s[33].mark_us, 560, tol)) return std::nullopt;

    uint8_t addr1 = static_cast<uint8_t>(data & 0xFFU);
    uint8_t addr2 = static_cast<uint8_t>((data >> 8) & 0xFFU);
    uint8_t cmd = static_cast<uint8_t>((data >> 16) & 0xFFU);
    uint8_t cmd_inv = static_cast<uint8_t>((data >> 24) & 0xFFU);
    if (addr1 != addr2 || static_cast<uint8_t>(cmd ^ cmd_inv) != 0xFFU) {
        return std::nullopt;
    }

    IrFrame f;
    f.protocol = IrProtocol::SAMSUNG32;
    f.bits = 32;
    f.raw_value = data;
    f.address = addr1;
    f.command = cmd;
    f.carrier_hz = 38000;
    return f;
}

std::optional<IrFrame> IrCodec::try_decode_sony(const std::vector<IrSymbol>& s, uint8_t tol) {
    if (s.size() != 13 && s.size() != 16 && s.size() != 21) return std::nullopt;
    if (!match_us(s[0].mark_us, 2400, tol) || !match_us(s[0].space_us, 600, tol)) return std::nullopt;

    uint8_t bits = static_cast<uint8_t>(s.size() - 1);
    uint32_t data = 0;
    for (uint8_t i = 0; i < bits; ++i) {
        const auto& sym = s[1 + i];
        if (i + 1 < bits && !match_us(sym.space_us, 600, tol)) return std::nullopt;
        if (match_us(sym.mark_us, 1200, tol)) {
            data |= (1U << i);
        } else if (!match_us(sym.mark_us, 600, tol)) {
            return std::nullopt;
        }
    }

    IrFrame f;
    f.protocol = IrProtocol::SONY_SIRC;
    f.bits = bits;
    f.raw_value = data;
    f.command = data & 0x7FU;
    f.address = data >> 7;
    f.carrier_hz = 40000;
    return f;
}

std::optional<IrFrame> IrCodec::try_decode_rc5(const std::vector<IrSymbol>& s, uint8_t tol) {
    if (s.size() < 7 || s.size() > 16) return std::nullopt;
    // First mark must be ~1T (889us) or ~2T (1778us)
    if (!match_us(s[0].mark_us, 889, tol) && !match_us(s[0].mark_us, 1778, tol)) return std::nullopt;

    // Prepend implicit leading 0 half-bit from Start bit S1 (logic 1 = 0,1)
    auto raw_levels = expand_manchester_halfbits(s, 889, 32);
    std::vector<uint8_t> levels;
    levels.reserve(raw_levels.size() + 1);
    levels.push_back(0);
    levels.insert(levels.end(), raw_levels.begin(), raw_levels.end());
    while (levels.size() < 28) levels.push_back(0);

    uint16_t word = 0;
    for (int i = 0; i < 14; ++i) {
        uint8_t a = levels[2 * i];
        uint8_t b = levels[2 * i + 1];
        if (a == b) return std::nullopt;  // Invalid Manchester pair
        word = static_cast<uint16_t>((word << 1) | (b == 1 ? 1U : 0U));
    }
    if (((word >> 13) & 1U) != 1U) return std::nullopt;

    bool s2 = ((word >> 12) & 1U) != 0;
    bool toggle = ((word >> 11) & 1U) != 0;
    uint8_t addr = static_cast<uint8_t>((word >> 6) & 0x1FU);
    uint8_t cmd = static_cast<uint8_t>(word & 0x3FU);
    if (!s2) cmd |= 0x40U;  // Extended RC5 command bit6

    IrFrame f;
    f.protocol = IrProtocol::RC5;
    f.bits = 14;
    f.raw_value = word;
    f.address = addr;
    f.command = cmd;
    f.toggle = toggle;
    f.carrier_hz = 36000;
    return f;
}

std::optional<IrFrame> IrCodec::try_decode_rc6(const std::vector<IrSymbol>& s, uint8_t tol) {
    if (s.size() < 12 || s.size() > 26) return std::nullopt;
    if (!match_us(s[0].mark_us, 2666, tol) || !match_us(s[0].space_us, 889, tol)) return std::nullopt;

    auto units = expand_manchester_halfbits(s, 444, 64);
    if (units.size() < 52) return std::nullopt;

    // Leader must be 6 marks + 2 spaces
    for (int i = 0; i < 6; ++i) {
        if (units[i] != 1) return std::nullopt;
    }
    if (units[6] != 0 || units[7] != 0) return std::nullopt;

    size_t pos = 8;
    auto read_rc6_bit = [&](int w, bool& out_bit) -> bool {
        if (pos + static_cast<size_t>(2 * w) > units.size()) return false;
        uint8_t first = units[pos];
        for (int i = 0; i < w; ++i) {
            if (units[pos + i] != first) return false;
        }
        for (int i = 0; i < w; ++i) {
            if (units[pos + w + i] == first) return false;
        }
        out_bit = (first == 1);
        pos += static_cast<size_t>(2 * w);
        return true;
    };

    bool start_bit = false;
    if (!read_rc6_bit(1, start_bit) || !start_bit) return std::nullopt;

    uint8_t mode = 0;
    for (int i = 0; i < 3; ++i) {
        bool mb = false;
        if (!read_rc6_bit(1, mb)) return std::nullopt;
        mode = static_cast<uint8_t>((mode << 1) | (mb ? 1U : 0U));
    }
    if (mode != 0) return std::nullopt;

    bool toggle = false;
    if (!read_rc6_bit(2, toggle)) return std::nullopt;

    uint16_t payload = 0;
    for (int i = 0; i < 16; ++i) {
        bool b = false;
        if (!read_rc6_bit(1, b)) return std::nullopt;
        payload = static_cast<uint16_t>((payload << 1) | (b ? 1U : 0U));
    }

    IrFrame f;
    f.protocol = IrProtocol::RC6;
    f.bits = 20;
    f.raw_value = payload;
    f.address = (payload >> 8) & 0xFFU;
    f.command = payload & 0xFFU;
    f.toggle = toggle;
    f.carrier_hz = 36000;
    return f;
}

IrFrame IrCodec::decode(const std::vector<IrSymbol>& raw_symbols, uint8_t tolerance_pct) {
    auto s = filter_glitches(raw_symbols);
    if (s.empty()) return {};

    if (auto f = try_decode_nec(s, tolerance_pct)) return *f;
    if (auto f = try_decode_samsung32(s, tolerance_pct)) return *f;
    if (auto f = try_decode_sony(s, tolerance_pct)) return *f;
    if (auto f = try_decode_rc6(s, tolerance_pct)) return *f;
    if (auto f = try_decode_rc5(s, tolerance_pct)) return *f;

    // Fallback for long AC frames (Gree, Daikin, Midea, Haier, Panasonic, etc. >= 36 pulses)
    if (s.size() >= 36) {
        IrFrame ac;
        ac.protocol = IrProtocol::AC_RAW;
        ac.bits = static_cast<uint8_t>(std::min<size_t>(s.size(), 255));
        ac.carrier_hz = 38000;
        ac.raw_symbols = std::move(s);
        return ac;
    }

    return {};
}

std::string IrCodec::encode_raw_compact(const std::vector<IrSymbol>& symbols, uint32_t carrier_hz) {
    // Format: "RAW:<carrier_hz>:<q10_mark>,<q10_space>[*repeat];..." (10us resolution + RLE)
    std::ostringstream oss;
    oss << "RAW:" << carrier_hz << ":";
    size_t i = 0;
    bool first = true;
    while (i < symbols.size()) {
        uint16_t m = static_cast<uint16_t>((symbols[i].mark_us + 5) / 10);
        uint16_t sp = static_cast<uint16_t>((symbols[i].space_us + 5) / 10);
        size_t run = 1;
        while (i + run < symbols.size()) {
            uint16_t m2 = static_cast<uint16_t>((symbols[i + run].mark_us + 5) / 10);
            uint16_t sp2 = static_cast<uint16_t>((symbols[i + run].space_us + 5) / 10);
            if (m2 != m || sp2 != sp) break;
            ++run;
        }
        if (!first) oss << ';';
        first = false;
        oss << m << ',' << sp;
        if (run > 1) oss << '*' << run;
        i += run;
    }
    return oss.str();
}

std::optional<IrFrame> IrCodec::decode_raw_compact(const std::string& compact) {
    if (compact.rfind("RAW:", 0) != 0) return std::nullopt;
    size_t p1 = compact.find(':', 4);
    if (p1 == std::string::npos) return std::nullopt;

    IrFrame f;
    f.protocol = IrProtocol::AC_RAW;
    try {
        f.carrier_hz = static_cast<uint32_t>(std::stoul(compact.substr(4, p1 - 4)));
    } catch (...) {
        return std::nullopt;
    }

    std::string body = compact.substr(p1 + 1);
    if (body.empty()) return std::nullopt;

    std::stringstream ss(body);
    std::string token;
    while (std::getline(ss, token, ';')) {
        if (token.empty()) continue;
        size_t comma = token.find(',');
        if (comma == std::string::npos) return std::nullopt;
        size_t star = token.find('*', comma + 1);
        try {
            uint32_t m = static_cast<uint32_t>(std::stoul(token.substr(0, comma))) * 10U;
            uint32_t sp = static_cast<uint32_t>(std::stoul(
                              star == std::string::npos ? token.substr(comma + 1)
                                                        : token.substr(comma + 1, star - comma - 1))) *
                          10U;
            size_t run = star == std::string::npos ? 1U : static_cast<size_t>(std::stoul(token.substr(star + 1)));
            if (run == 0 || run > 1000) return std::nullopt;
            for (size_t k = 0; k < run; ++k) {
                f.raw_symbols.push_back({static_cast<uint16_t>(std::min<uint32_t>(m, 65000)),
                                         static_cast<uint16_t>(std::min<uint32_t>(sp, 65000))});
            }
        } catch (...) {
            return std::nullopt;
        }
    }
    f.bits = static_cast<uint8_t>(std::min<size_t>(f.raw_symbols.size(), 255));
    return f;
}

uint8_t IrCodec::sht40_crc8(uint8_t msb, uint8_t lsb) {
    uint8_t crc = 0xFF;
    const uint8_t bytes[2] = {msb, lsb};
    for (uint8_t b : bytes) {
        crc ^= b;
        for (int i = 0; i < 8; ++i) {
            crc = (crc & 0x80U) ? static_cast<uint8_t>((crc << 1) ^ 0x31U) : static_cast<uint8_t>(crc << 1);
        }
    }
    return crc;
}

Sht40Reading IrCodec::decode_sht40_bytes(const uint8_t data[6]) {
    Sht40Reading r;
    if (sht40_crc8(data[0], data[1]) != data[2] || sht40_crc8(data[3], data[4]) != data[5]) {
        r.crc_ok = false;
        return r;
    }
    uint16_t raw_t = static_cast<uint16_t>((static_cast<uint16_t>(data[0]) << 8) | data[1]);
    uint16_t raw_rh = static_cast<uint16_t>((static_cast<uint16_t>(data[3]) << 8) | data[4]);
    r.crc_ok = true;
    r.temperature_c = -45.0f + 175.0f * (static_cast<float>(raw_t) / 65535.0f);
    r.humidity_rh = std::clamp(-6.0f + 125.0f * (static_cast<float>(raw_rh) / 65535.0f), 0.0f, 100.0f);
    return r;
}

}  // namespace irhub
