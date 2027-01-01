#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace pb {

constexpr uint8_t PBCART_VERSION = 1;
constexpr size_t PBCART_MAX_SPRITES = 16;
constexpr size_t PBCART_MAX_PAYLOAD = 3584;  // 0x200..0xFFF

enum class CartMode : uint8_t {
    Chip8Rom = 0,
    StarlineSprites = 1,
    CryptSprites = 2,
    NeonPulseSprites = 3,
};

struct CartSprite {
    std::array<uint8_t, 8> rows{};
    uint8_t palette_idx = 0;
};

struct Cartridge {
    CartMode mode = CartMode::Chip8Rom;
    uint16_t flags = 0;
    std::string title;
    std::string author;
    std::vector<CartSprite> sprites;
    std::vector<uint8_t> bytecode;
};

uint32_t crc32_ieee(const uint8_t* data, size_t len);
std::vector<uint8_t> serialize_cartridge(const Cartridge& cart);
bool deserialize_cartridge(const uint8_t* data, size_t len, Cartridge& out_cart);

}  // namespace pb
