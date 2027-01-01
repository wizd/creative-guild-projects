#pragma once

#include "core/orientation.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace studyfocus {

constexpr size_t kMaxStoredSessions = 200;
constexpr uint32_t kStoreMagic = 0x53464C50u;  // "SFLP"
constexpr uint16_t kStoreVersion = 1;

struct SessionRecord {
    uint64_t end_epoch_sec{0};
    uint32_t elapsed_seconds{0};
    uint16_t planned_minutes{0};
    uint8_t face_index{0};
    uint8_t completed{0};
};

uint32_t computeCrc32(const uint8_t* data, size_t len);

/**
 * Flash-backed 200-session ring buffer with CRC32 integrity protection.
 * Serializes deterministically into a fixed 4096-byte Flash sector image
 * (header 24B + 200 * 16B = 3224B < 4096B W25Q16 erase sector).
 */
class SessionStore {
public:
    static constexpr size_t kFlashSectorBytes = 4096;

    SessionStore();

    void clear();
    void append(const SessionRecord& rec);

    size_t count() const { return count_; }
    uint32_t totalWritten() const { return total_written_; }
    std::vector<SessionRecord> listChronological() const;

    std::array<uint8_t, kFlashSectorBytes> serializeToFlash() const;
    bool loadFromFlash(const uint8_t* buffer, size_t len);

    std::string toJson() const;

private:
    std::array<SessionRecord, kMaxStoredSessions> ring_{};
    size_t head_{0};           // Next write slot
    size_t count_{0};          // Valid entries [0..200]
    uint32_t total_written_{0};
};

}  // namespace studyfocus
