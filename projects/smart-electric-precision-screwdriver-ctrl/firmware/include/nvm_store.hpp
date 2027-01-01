#pragma once

#include <cstddef>
#include <cstdint>

namespace spindrive {

inline constexpr uint32_t kNvmMagic = 0x53504456U;  // "SPDV"
inline constexpr uint16_t kNvmVersion = 1U;

struct NvmRecord {
  uint32_t magic;
  uint16_t version;
  uint8_t active_level;       // 1, 2, or 3
  uint8_t reserved;
  uint16_t thresh_ma[3];      // Monotonic ascending mA thresholds for Tier 1/2/3
  uint16_t soft_start_ms;     // 20..300 ms
  uint16_t stall_debounce_ms; // 5..150 ms
  uint16_t relief_ms;         // 0..80 ms
  uint16_t padding;
  uint32_t total_screws;
  uint32_t tier_screws[3];
  uint32_t stall_trips;
  uint32_t oc_faults;
  uint32_t crc32;
};

class NvmBackend {
 public:
  virtual ~NvmBackend() = default;
  virtual bool read(uint8_t* dst, size_t len) = 0;
  virtual bool write(const uint8_t* src, size_t len) = 0;
};

class RamNvmBackend : public NvmBackend {
 public:
  RamNvmBackend();
  bool read(uint8_t* dst, size_t len) override;
  bool write(const uint8_t* src, size_t len) override;
  void corruptByte(size_t offset);
  uint32_t writeCount() const { return write_count_; }

 private:
  uint8_t buf_[sizeof(NvmRecord)];
  bool initialized_;
  uint32_t write_count_;
};

uint32_t computeCrc32(const uint8_t* data, size_t len);
NvmRecord makeDefaultNvmRecord();
bool validateNvmRecord(const NvmRecord& rec);
bool validateThresholds(uint16_t t1, uint16_t t2, uint16_t t3);

class NvmStore {
 public:
  explicit NvmStore(NvmBackend& backend);
  bool load(NvmRecord& out_record);
  bool save(NvmRecord& record);

 private:
  NvmBackend& backend_;
};

}  // namespace spindrive
