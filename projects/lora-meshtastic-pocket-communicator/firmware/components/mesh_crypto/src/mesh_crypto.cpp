#include "mesh_crypto.hpp"

#include <algorithm>
#include <cstring>

namespace meshdeck::crypto {

namespace {

constexpr uint32_t kSha256K[64] = {
    0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U, 0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
    0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U, 0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
    0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU, 0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
    0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U, 0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
    0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U, 0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
    0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U, 0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
    0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U, 0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
    0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U, 0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U,
};

constexpr uint8_t kAesSbox[256] = {
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16,
};

constexpr uint8_t kAesRcon[11] = {0x00, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36};

inline uint32_t rotr32(uint32_t v, unsigned n) {
  return (v >> n) | (v << (32U - n));
}

inline uint8_t xtime(uint8_t x) {
  return static_cast<uint8_t>((x << 1U) ^ ((x & 0x80U) ? 0x1bU : 0x00U));
}

void aes256_expand_key(const std::array<uint8_t, kAes256KeySize>& key, uint8_t rk[240]) {
  std::memcpy(rk, key.data(), 32);
  std::size_t bytes = 32;
  std::size_t rcon_i = 1;
  uint8_t temp[4];
  while (bytes < 240) {
    std::memcpy(temp, rk + bytes - 4, 4);
    if (bytes % 32 == 0) {
      uint8_t t = temp[0];
      temp[0] = static_cast<uint8_t>(kAesSbox[temp[1]] ^ kAesRcon[rcon_i++]);
      temp[1] = kAesSbox[temp[2]];
      temp[2] = kAesSbox[temp[3]];
      temp[3] = kAesSbox[t];
    } else if (bytes % 32 == 16) {
      for (int i = 0; i < 4; ++i) temp[i] = kAesSbox[temp[i]];
    }
    for (int i = 0; i < 4; ++i) {
      rk[bytes] = static_cast<uint8_t>(rk[bytes - 32] ^ temp[i]);
      ++bytes;
    }
  }
}

void add_round_key(uint8_t s[16], const uint8_t* rk) {
  for (int i = 0; i < 16; ++i) s[i] ^= rk[i];
}

void sub_bytes(uint8_t s[16]) {
  for (int i = 0; i < 16; ++i) s[i] = kAesSbox[s[i]];
}

void shift_rows(uint8_t s[16]) {
  uint8_t t = s[1]; s[1] = s[5]; s[5] = s[9]; s[9] = s[13]; s[13] = t;
  std::swap(s[2], s[10]); std::swap(s[6], s[14]);
  t = s[15]; s[15] = s[11]; s[11] = s[7]; s[7] = s[3]; s[3] = t;
}

void mix_columns(uint8_t s[16]) {
  for (int c = 0; c < 4; ++c) {
    int i = c * 4;
    uint8_t a0 = s[i], a1 = s[i + 1], a2 = s[i + 2], a3 = s[i + 3];
    uint8_t t = static_cast<uint8_t>(a0 ^ a1 ^ a2 ^ a3);
    s[i] ^= static_cast<uint8_t>(t ^ xtime(static_cast<uint8_t>(a0 ^ a1)));
    s[i + 1] ^= static_cast<uint8_t>(t ^ xtime(static_cast<uint8_t>(a1 ^ a2)));
    s[i + 2] ^= static_cast<uint8_t>(t ^ xtime(static_cast<uint8_t>(a2 ^ a3)));
    s[i + 3] ^= static_cast<uint8_t>(t ^ xtime(static_cast<uint8_t>(a3 ^ a0)));
  }
}

void increment_ctr_be(std::array<uint8_t, kAesBlockSize>& ctr) {
  for (int i = 15; i >= 0; --i) {
    if (++ctr[static_cast<std::size_t>(i)] != 0) break;
  }
}

}  // namespace

Sha256::Sha256() {
  state_[0] = 0x6a09e667U;
  state_[1] = 0xbb67ae85U;
  state_[2] = 0x3c6ef372U;
  state_[3] = 0xa54ff53aU;
  state_[4] = 0x510e527fU;
  state_[5] = 0x9b05688cU;
  state_[6] = 0x1f83d9abU;
  state_[7] = 0x5be0cd19U;
}

void Sha256::transform(const uint8_t block[64]) {
  uint32_t w[64];
  for (int i = 0; i < 16; ++i) {
    w[i] = (static_cast<uint32_t>(block[i * 4]) << 24U) |
           (static_cast<uint32_t>(block[i * 4 + 1]) << 16U) |
           (static_cast<uint32_t>(block[i * 4 + 2]) << 8U) |
           static_cast<uint32_t>(block[i * 4 + 3]);
  }
  for (int i = 16; i < 64; ++i) {
    uint32_t s0 = rotr32(w[i - 15], 7) ^ rotr32(w[i - 15], 18) ^ (w[i - 15] >> 3U);
    uint32_t s1 = rotr32(w[i - 2], 17) ^ rotr32(w[i - 2], 19) ^ (w[i - 2] >> 10U);
    w[i] = w[i - 16] + s0 + w[i - 7] + s1;
  }
  uint32_t a = state_[0], b = state_[1], c = state_[2], d = state_[3];
  uint32_t e = state_[4], f = state_[5], g = state_[6], h = state_[7];
  for (int i = 0; i < 64; ++i) {
    uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
    uint32_t ch = (e & f) ^ ((~e) & g);
    uint32_t temp1 = h + S1 + ch + kSha256K[i] + w[i];
    uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
    uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
    uint32_t temp2 = S0 + maj;
    h = g; g = f; f = e; e = d + temp1;
    d = c; c = b; b = a; a = temp1 + temp2;
  }
  state_[0] += a; state_[1] += b; state_[2] += c; state_[3] += d;
  state_[4] += e; state_[5] += f; state_[6] += g; state_[7] += h;
}

void Sha256::update(const uint8_t* data, std::size_t len) {
  for (std::size_t i = 0; i < len; ++i) {
    buf_[buf_len_++] = data[i];
    if (buf_len_ == 64) {
      transform(buf_);
      bit_len_ += 512;
      buf_len_ = 0;
    }
  }
}

void Sha256::update(std::string_view text) {
  update(reinterpret_cast<const uint8_t*>(text.data()), text.size());
}

std::array<uint8_t, kSha256Size> Sha256::finalize() {
  uint64_t total_bits = bit_len_ + static_cast<uint64_t>(buf_len_) * 8U;
  buf_[buf_len_++] = 0x80;
  if (buf_len_ > 56) {
    while (buf_len_ < 64) buf_[buf_len_++] = 0;
    transform(buf_);
    buf_len_ = 0;
  }
  while (buf_len_ < 56) buf_[buf_len_++] = 0;
  for (int i = 7; i >= 0; --i) {
    buf_[buf_len_++] = static_cast<uint8_t>((total_bits >> (i * 8)) & 0xffU);
  }
  transform(buf_);
  std::array<uint8_t, kSha256Size> out{};
  for (int i = 0; i < 8; ++i) {
    out[static_cast<std::size_t>(i * 4)] = static_cast<uint8_t>((state_[i] >> 24U) & 0xffU);
    out[static_cast<std::size_t>(i * 4 + 1)] = static_cast<uint8_t>((state_[i] >> 16U) & 0xffU);
    out[static_cast<std::size_t>(i * 4 + 2)] = static_cast<uint8_t>((state_[i] >> 8U) & 0xffU);
    out[static_cast<std::size_t>(i * 4 + 3)] = static_cast<uint8_t>(state_[i] & 0xffU);
  }
  return out;
}

std::array<uint8_t, kSha256Size> Sha256::hash(const uint8_t* data, std::size_t len) {
  Sha256 s;
  s.update(data, len);
  return s.finalize();
}

std::array<uint8_t, kSha256Size> hmac_sha256(
    const uint8_t* key, std::size_t key_len,
    const uint8_t* data, std::size_t data_len) {
  uint8_t k_block[64] = {0};
  if (key_len > 64) {
    auto h = Sha256::hash(key, key_len);
    std::memcpy(k_block, h.data(), kSha256Size);
  } else {
    std::memcpy(k_block, key, key_len);
  }
  uint8_t ipad[64], opad[64];
  for (int i = 0; i < 64; ++i) {
    ipad[i] = static_cast<uint8_t>(k_block[i] ^ 0x36U);
    opad[i] = static_cast<uint8_t>(k_block[i] ^ 0x5cU);
  }
  Sha256 inner;
  inner.update(ipad, 64);
  inner.update(data, data_len);
  auto inner_hash = inner.finalize();

  Sha256 outer;
  outer.update(opad, 64);
  outer.update(inner_hash.data(), inner_hash.size());
  return outer.finalize();
}

std::array<uint8_t, kSha256Size> hkdf_sha256_32(
    const uint8_t* ikm, std::size_t ikm_len,
    std::string_view salt, std::string_view info) {
  auto prk = hmac_sha256(
      reinterpret_cast<const uint8_t*>(salt.data()), salt.size(), ikm, ikm_len);
  uint8_t buf[128];
  std::size_t n = std::min<std::size_t>(info.size(), sizeof(buf) - 1);
  std::memcpy(buf, info.data(), n);
  buf[n] = 0x01;
  return hmac_sha256(prk.data(), prk.size(), buf, n + 1);
}

ChannelKeys derive_channel_keys(
    const std::array<uint8_t, kAes256KeySize>& psk,
    std::string_view channel_name) {
  ChannelKeys out{};
  out.enc_key = hkdf_sha256_32(psk.data(), psk.size(), channel_name, "meshdeck-enc-v1");
  out.mac_key = hkdf_sha256_32(psk.data(), psk.size(), channel_name, "meshdeck-mac-v1");
  Sha256 h;
  h.update(channel_name);
  h.update(psk.data(), psk.size());
  auto dig = h.finalize();
  out.channel_hash = static_cast<uint16_t>(dig[0] | (static_cast<uint16_t>(dig[1]) << 8U));
  return out;
}

void aes256_encrypt_block(
    const std::array<uint8_t, kAes256KeySize>& key,
    const uint8_t in[kAesBlockSize],
    uint8_t out[kAesBlockSize]) {
  uint8_t rk[240];
  aes256_expand_key(key, rk);
  uint8_t state[16];
  std::memcpy(state, in, 16);
  add_round_key(state, rk);
  for (int r = 1; r <= 13; ++r) {
    sub_bytes(state);
    shift_rows(state);
    mix_columns(state);
    add_round_key(state, rk + r * 16);
  }
  sub_bytes(state);
  shift_rows(state);
  add_round_key(state, rk + 14 * 16);
  std::memcpy(out, state, 16);
}

void aes256_ctr_xcrypt(
    const std::array<uint8_t, kAes256KeySize>& key,
    const std::array<uint8_t, kAesBlockSize>& initial_counter,
    const uint8_t* in,
    uint8_t* out,
    std::size_t len) {
  auto ctr = initial_counter;
  uint8_t keystream[kAesBlockSize];
  std::size_t offset = 0;
  while (offset < len) {
    aes256_encrypt_block(key, ctr.data(), keystream);
    std::size_t chunk = std::min<std::size_t>(kAesBlockSize, len - offset);
    for (std::size_t i = 0; i < chunk; ++i) {
      out[offset + i] = static_cast<uint8_t>(in[offset + i] ^ keystream[i]);
    }
    offset += chunk;
    increment_ctr_be(ctr);
  }
}

bool ct_equal(const uint8_t* a, const uint8_t* b, std::size_t len) {
  uint8_t diff = 0;
  for (std::size_t i = 0; i < len; ++i) {
    diff |= static_cast<uint8_t>(a[i] ^ b[i]);
  }
  return diff == 0;
}

bool ReplayWindow::accept(uint32_t seq) {
  if (!initialized_) {
    initialized_ = true;
    highest_ = seq;
    bitmap_ = 1ULL;
    return true;
  }
  if (seq > highest_) {
    uint32_t shift = seq - highest_;
    if (shift >= 64) {
      bitmap_ = 1ULL;
    } else {
      bitmap_ = (bitmap_ << shift) | 1ULL;
    }
    highest_ = seq;
    return true;
  }
  uint32_t delta = highest_ - seq;
  if (delta >= 64) return false;
  uint64_t mask = 1ULL << delta;
  if ((bitmap_ & mask) != 0) return false;
  bitmap_ |= mask;
  return true;
}

void ReplayWindow::reset() {
  initialized_ = false;
  highest_ = 0;
  bitmap_ = 0;
}

}  // namespace meshdeck::crypto
