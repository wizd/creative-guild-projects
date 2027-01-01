#include "cartridge.hpp"

#include <algorithm>
#include <cstring>

namespace pb {

uint32_t crc32_ieee(const uint8_t* data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) {
            uint32_t mask = static_cast<uint32_t>(-(static_cast<int32_t>(crc & 1u)));
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

static void push_u16_le(std::vector<uint8_t>& out, uint16_t v) {
    out.push_back(static_cast<uint8_t>(v & 0xFFu));
    out.push_back(static_cast<uint8_t>((v >> 8) & 0xFFu));
}

static void push_u32_le(std::vector<uint8_t>& out, uint32_t v) {
    out.push_back(static_cast<uint8_t>(v & 0xFFu));
    out.push_back(static_cast<uint8_t>((v >> 8) & 0xFFu));
    out.push_back(static_cast<uint8_t>((v >> 16) & 0xFFu));
    out.push_back(static_cast<uint8_t>((v >> 24) & 0xFFu));
}

static uint16_t read_u16_le(const uint8_t* p) {
    return static_cast<uint16_t>(p[0] | (static_cast<uint16_t>(p[1]) << 8));
}

static uint32_t read_u32_le(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) | (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) | (static_cast<uint32_t>(p[3]) << 24);
}

std::vector<uint8_t> serialize_cartridge(const Cartridge& cart) {
    std::vector<uint8_t> out;
    const size_t n_spr = std::min(cart.sprites.size(), PBCART_MAX_SPRITES);
    const size_t n_code = std::min(cart.bytecode.size(), PBCART_MAX_PAYLOAD);
    out.reserve(44 + n_spr * 9 + n_code + 4);

    // Header [0..3] Magic "PBIT"
    out.push_back('P');
    out.push_back('B');
    out.push_back('I');
    out.push_back('T');
    out.push_back(PBCART_VERSION);
    out.push_back(static_cast<uint8_t>(cart.mode));
    push_u16_le(out, cart.flags);

    auto write_fixed_str = [&](const std::string& s) {
        for (size_t i = 0; i < 16; ++i) {
            out.push_back(i < s.size() ? static_cast<uint8_t>(s[i]) : 0u);
        }
    };
    write_fixed_str(cart.title);
    write_fixed_str(cart.author);
    push_u16_le(out, static_cast<uint16_t>(n_spr));
    push_u16_le(out, static_cast<uint16_t>(n_code));

    for (size_t i = 0; i < n_spr; ++i) {
        for (uint8_t b : cart.sprites[i].rows) out.push_back(b);
        out.push_back(cart.sprites[i].palette_idx);
    }
    for (size_t i = 0; i < n_code; ++i) {
        out.push_back(cart.bytecode[i]);
    }

    const uint32_t crc = crc32_ieee(out.data(), out.size());
    push_u32_le(out, crc);
    return out;
}

bool deserialize_cartridge(const uint8_t* data, size_t len, Cartridge& out_cart) {
    if (!data || len < 48) return false;
    if (data[0] != 'P' || data[1] != 'B' || data[2] != 'I' || data[3] != 'T') return false;
    if (data[4] != PBCART_VERSION) return false;

    const uint32_t expected_crc = read_u32_le(data + len - 4);
    const uint32_t actual_crc = crc32_ieee(data, len - 4);
    if (expected_crc != actual_crc) return false;

    const uint16_t n_spr = read_u16_le(data + 40);
    const uint16_t n_code = read_u16_le(data + 42);
    if (n_spr > PBCART_MAX_SPRITES || n_code > PBCART_MAX_PAYLOAD) return false;
    if (44u + static_cast<size_t>(n_spr) * 9u + static_cast<size_t>(n_code) + 4u != len) {
        return false;
    }

    Cartridge c;
    c.mode = static_cast<CartMode>(data[5]);
    c.flags = read_u16_le(data + 6);

    auto read_fixed_str = [](const uint8_t* p) -> std::string {
        size_t n = 0;
        while (n < 16 && p[n] != 0) ++n;
        return std::string(reinterpret_cast<const char*>(p), n);
    };
    c.title = read_fixed_str(data + 8);
    c.author = read_fixed_str(data + 24);

    size_t off = 44;
    c.sprites.resize(n_spr);
    for (uint16_t i = 0; i < n_spr; ++i) {
        for (size_t r = 0; r < 8; ++r) c.sprites[i].rows[r] = data[off + r];
        c.sprites[i].palette_idx = data[off + 8];
        off += 9;
    }
    c.bytecode.assign(data + off, data + off + n_code);

    out_cart = std::move(c);
    return true;
}

}  // namespace pb
