#include "core/session_store.hpp"

#include <cstring>
#include <sstream>

namespace studyfocus {

namespace {

void writeU16LE(uint8_t* dst, uint16_t v) {
    dst[0] = static_cast<uint8_t>(v & 0xFFu);
    dst[1] = static_cast<uint8_t>((v >> 8) & 0xFFu);
}

void writeU32LE(uint8_t* dst, uint32_t v) {
    dst[0] = static_cast<uint8_t>(v & 0xFFu);
    dst[1] = static_cast<uint8_t>((v >> 8) & 0xFFu);
    dst[2] = static_cast<uint8_t>((v >> 16) & 0xFFu);
    dst[3] = static_cast<uint8_t>((v >> 24) & 0xFFu);
}

void writeU64LE(uint8_t* dst, uint64_t v) {
    for (int i = 0; i < 8; ++i) {
        dst[i] = static_cast<uint8_t>((v >> (8 * i)) & 0xFFu);
    }
}

uint16_t readU16LE(const uint8_t* src) {
    return static_cast<uint16_t>(src[0]) | (static_cast<uint16_t>(src[1]) << 8);
}

uint32_t readU32LE(const uint8_t* src) {
    return static_cast<uint32_t>(src[0]) |
           (static_cast<uint32_t>(src[1]) << 8) |
           (static_cast<uint32_t>(src[2]) << 16) |
           (static_cast<uint32_t>(src[3]) << 24);
}

uint64_t readU64LE(const uint8_t* src) {
    uint64_t v = 0;
    for (int i = 0; i < 8; ++i) {
        v |= (static_cast<uint64_t>(src[i]) << (8 * i));
    }
    return v;
}

}  // namespace

uint32_t computeCrc32(const uint8_t* data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= static_cast<uint32_t>(data[i]);
        for (int b = 0; b < 8; ++b) {
            const uint32_t mask = -(crc & 1u);
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

SessionStore::SessionStore() {
    clear();
}

void SessionStore::clear() {
    ring_.fill(SessionRecord{});
    head_ = 0;
    count_ = 0;
    total_written_ = 0;
}

void SessionStore::append(const SessionRecord& rec) {
    ring_[head_] = rec;
    head_ = (head_ + 1) % kMaxStoredSessions;
    if (count_ < kMaxStoredSessions) {
        ++count_;
    }
    ++total_written_;
}

std::vector<SessionRecord> SessionStore::listChronological() const {
    std::vector<SessionRecord> out;
    out.reserve(count_);
    if (count_ == 0) {
        return out;
    }
    const size_t start = (count_ == kMaxStoredSessions) ? head_ : 0;
    for (size_t i = 0; i < count_; ++i) {
        out.push_back(ring_[(start + i) % kMaxStoredSessions]);
    }
    return out;
}

std::array<uint8_t, SessionStore::kFlashSectorBytes> SessionStore::serializeToFlash() const {
    std::array<uint8_t, kFlashSectorBytes> buf{};
    buf.fill(0xFFu);

    // Header (24 bytes): magic(4), version(2), count(2), head(2), reserved(2), total_written(4), payload_crc32(4), header_crc32(4)
    writeU32LE(buf.data() + 0, kStoreMagic);
    writeU16LE(buf.data() + 4, kStoreVersion);
    writeU16LE(buf.data() + 6, static_cast<uint16_t>(count_));
    writeU16LE(buf.data() + 8, static_cast<uint16_t>(head_));
    writeU16LE(buf.data() + 10, 0);
    writeU32LE(buf.data() + 12, total_written_);

    constexpr size_t kHeaderSize = 24;
    constexpr size_t kRecordBytes = 16;
    for (size_t i = 0; i < kMaxStoredSessions; ++i) {
        uint8_t* p = buf.data() + kHeaderSize + i * kRecordBytes;
        writeU64LE(p + 0, ring_[i].end_epoch_sec);
        writeU32LE(p + 8, ring_[i].elapsed_seconds);
        writeU16LE(p + 12, ring_[i].planned_minutes);
        p[14] = ring_[i].face_index;
        p[15] = ring_[i].completed;
    }

    const uint32_t payload_crc = computeCrc32(buf.data() + kHeaderSize, kMaxStoredSessions * kRecordBytes);
    writeU32LE(buf.data() + 16, payload_crc);
    const uint32_t header_crc = computeCrc32(buf.data(), 20);
    writeU32LE(buf.data() + 20, header_crc);

    return buf;
}

bool SessionStore::loadFromFlash(const uint8_t* buffer, size_t len) {
    constexpr size_t kHeaderSize = 24;
    constexpr size_t kRecordBytes = 16;
    if (!buffer || len < kHeaderSize + kMaxStoredSessions * kRecordBytes) {
        return false;
    }

    const uint32_t magic = readU32LE(buffer + 0);
    const uint16_t ver = readU16LE(buffer + 4);
    const uint16_t cnt = readU16LE(buffer + 6);
    const uint16_t hd = readU16LE(buffer + 8);
    const uint32_t total = readU32LE(buffer + 12);
    const uint32_t payload_crc = readU32LE(buffer + 16);
    const uint32_t header_crc = readU32LE(buffer + 20);

    if (magic != kStoreMagic || ver != kStoreVersion) {
        return false;
    }
    if (cnt > kMaxStoredSessions || hd >= kMaxStoredSessions) {
        return false;
    }
    if (computeCrc32(buffer, 20) != header_crc) {
        return false;
    }
    if (computeCrc32(buffer + kHeaderSize, kMaxStoredSessions * kRecordBytes) != payload_crc) {
        return false;
    }

    for (size_t i = 0; i < kMaxStoredSessions; ++i) {
        const uint8_t* p = buffer + kHeaderSize + i * kRecordBytes;
        ring_[i].end_epoch_sec = readU64LE(p + 0);
        ring_[i].elapsed_seconds = readU32LE(p + 8);
        ring_[i].planned_minutes = readU16LE(p + 12);
        ring_[i].face_index = p[14];
        ring_[i].completed = p[15];
    }
    count_ = cnt;
    head_ = hd;
    total_written_ = total;
    return true;
}

std::string SessionStore::toJson() const {
    const auto items = listChronological();
    std::ostringstream oss;
    oss << "{\"version\":1,\"capacity\":" << kMaxStoredSessions
        << ",\"count\":" << items.size()
        << ",\"totalWritten\":" << total_written_
        << ",\"sessions\":[";
    for (size_t i = 0; i < items.size(); ++i) {
        if (i > 0) oss << ",";
        const auto& s = items[i];
        oss << "{\"endEpochSec\":" << s.end_epoch_sec
            << ",\"elapsedSeconds\":" << s.elapsed_seconds
            << ",\"plannedMinutes\":" << s.planned_minutes
            << ",\"faceIndex\":" << static_cast<int>(s.face_index)
            << ",\"completed\":" << (s.completed ? "true" : "false") << "}";
    }
    oss << "]}";
    return oss.str();
}

}  // namespace studyfocus
