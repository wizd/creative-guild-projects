#include "nvm_store.hpp"

#include <cstring>

#include "spindrive_config.hpp"

namespace spindrive {

uint32_t computeCrc32(const uint8_t* data, size_t len) {
  uint32_t crc = 0xFFFFFFFFU;
  for (size_t i = 0; i < len; ++i) {
    crc ^= data[i];
    for (int bit = 0; bit < 8; ++bit) {
      uint32_t mask = (crc & 1U) ? 0xEDB88320U : 0U;
      crc = (crc >> 1U) ^ mask;
    }
  }
  return ~crc;
}

bool validateThresholds(uint16_t t1, uint16_t t2, uint16_t t3) {
  if (t1 < kMinThreshMa || t3 > kMaxThreshMa) {
    return false;
  }
  return (t1 < t2) && (t2 < t3);
}

NvmRecord makeDefaultNvmRecord() {
  NvmRecord rec{};
  rec.magic = kNvmMagic;
  rec.version = kNvmVersion;
  rec.active_level = 1U;
  rec.reserved = 0U;
  rec.thresh_ma[0] = kDefaultThreshMa[0];
  rec.thresh_ma[1] = kDefaultThreshMa[1];
  rec.thresh_ma[2] = kDefaultThreshMa[2];
  rec.soft_start_ms = kDefaultSoftStartMs;
  rec.stall_debounce_ms = kDefaultStallDebounceMs;
  rec.relief_ms = kDefaultReliefPulseMs;
  rec.padding = 0U;
  rec.total_screws = 0U;
  rec.tier_screws[0] = 0U;
  rec.tier_screws[1] = 0U;
  rec.tier_screws[2] = 0U;
  rec.stall_trips = 0U;
  rec.oc_faults = 0U;
  rec.crc32 = computeCrc32(reinterpret_cast<const uint8_t*>(&rec),
                           sizeof(NvmRecord) - sizeof(rec.crc32));
  return rec;
}

bool validateNvmRecord(const NvmRecord& rec) {
  if (rec.magic != kNvmMagic || rec.version != kNvmVersion) {
    return false;
  }
  if (rec.active_level < 1U || rec.active_level > 3U) {
    return false;
  }
  if (!validateThresholds(rec.thresh_ma[0], rec.thresh_ma[1], rec.thresh_ma[2])) {
    return false;
  }
  if (rec.soft_start_ms < 20U || rec.soft_start_ms > 300U) {
    return false;
  }
  if (rec.stall_debounce_ms < 5U || rec.stall_debounce_ms > 150U) {
    return false;
  }
  if (rec.relief_ms > 80U) {
    return false;
  }
  uint32_t expected_crc = computeCrc32(reinterpret_cast<const uint8_t*>(&rec),
                                       sizeof(NvmRecord) - sizeof(rec.crc32));
  return expected_crc == rec.crc32;
}

RamNvmBackend::RamNvmBackend() : buf_{}, initialized_(false), write_count_(0U) {}

bool RamNvmBackend::read(uint8_t* dst, size_t len) {
  if (!initialized_ || len != sizeof(NvmRecord)) {
    return false;
  }
  std::memcpy(dst, buf_, len);
  return true;
}

bool RamNvmBackend::write(const uint8_t* src, size_t len) {
  if (len != sizeof(NvmRecord)) {
    return false;
  }
  std::memcpy(buf_, src, len);
  initialized_ = true;
  ++write_count_;
  return true;
}

void RamNvmBackend::corruptByte(size_t offset) {
  if (offset < sizeof(NvmRecord)) {
    buf_[offset] ^= 0xA5U;
  }
}

NvmStore::NvmStore(NvmBackend& backend) : backend_(backend) {}

bool NvmStore::load(NvmRecord& out_record) {
  NvmRecord tmp{};
  if (backend_.read(reinterpret_cast<uint8_t*>(&tmp), sizeof(NvmRecord)) &&
      validateNvmRecord(tmp)) {
    out_record = tmp;
    return true;
  }
  out_record = makeDefaultNvmRecord();
  return false;
}

bool NvmStore::save(NvmRecord& record) {
  record.magic = kNvmMagic;
  record.version = kNvmVersion;
  record.crc32 = computeCrc32(reinterpret_cast<const uint8_t*>(&record),
                              sizeof(NvmRecord) - sizeof(record.crc32));
  return backend_.write(reinterpret_cast<const uint8_t*>(&record), sizeof(NvmRecord));
}

}  // namespace spindrive
