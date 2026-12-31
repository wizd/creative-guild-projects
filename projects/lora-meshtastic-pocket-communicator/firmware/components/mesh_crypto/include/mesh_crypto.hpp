#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string_view>

namespace meshdeck::crypto {

constexpr std::size_t kAes256KeySize = 32;
constexpr std::size_t kAesBlockSize = 16;
constexpr std::size_t kSha256Size = 32;
constexpr std::size_t kMacTagSize = 16;

struct ChannelKeys {
  std::array<uint8_t, kAes256KeySize> enc_key{};
  std::array<uint8_t, kSha256Size> mac_key{};
  uint16_t channel_hash = 0;
};

class Sha256 {
 public:
  Sha256();
  void update(const uint8_t* data, std::size_t len);
  void update(std::string_view text);
  std::array<uint8_t, kSha256Size> finalize();

  static std::array<uint8_t, kSha256Size> hash(const uint8_t* data, std::size_t len);

 private:
  void transform(const uint8_t block[64]);
  uint32_t state_[8];
  uint64_t bit_len_ = 0;
  uint8_t buf_[64];
  std::size_t buf_len_ = 0;
};

std::array<uint8_t, kSha256Size> hmac_sha256(
    const uint8_t* key, std::size_t key_len,
    const uint8_t* data, std::size_t data_len);

std::array<uint8_t, kSha256Size> hkdf_sha256_32(
    const uint8_t* ikm, std::size_t ikm_len,
    std::string_view salt, std::string_view info);

ChannelKeys derive_channel_keys(
    const std::array<uint8_t, kAes256KeySize>& psk,
    std::string_view channel_name);

// FIPS-197 AES-256 single block encryption and AES-256-CTR stream cipher
void aes256_encrypt_block(
    const std::array<uint8_t, kAes256KeySize>& key,
    const uint8_t in[kAesBlockSize],
    uint8_t out[kAesBlockSize]);

void aes256_ctr_xcrypt(
    const std::array<uint8_t, kAes256KeySize>& key,
    const std::array<uint8_t, kAesBlockSize>& initial_counter,
    const uint8_t* in,
    uint8_t* out,
    std::size_t len);

// Constant-time memory comparison (returns true if equal)
bool ct_equal(const uint8_t* a, const uint8_t* b, std::size_t len);

// 64-packet sliding replay window per origin node
class ReplayWindow {
 public:
  bool accept(uint32_t seq);
  void reset();
  uint32_t highest() const { return highest_; }

 private:
  bool initialized_ = false;
  uint32_t highest_ = 0;
  uint64_t bitmap_ = 0;
};

}  // namespace meshdeck::crypto
