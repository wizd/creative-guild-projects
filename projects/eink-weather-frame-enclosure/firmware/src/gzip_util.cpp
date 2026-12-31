#include "gzip_util.h"
#include <cstring>
#include <vector>

#ifdef ARDUINO
#include <rom/miniz.h>
#else
#include <zlib.h>
#endif

namespace {

uint32_t readLE32(const uint8_t* p) {
  return static_cast<uint32_t>(p[0]) |
         (static_cast<uint32_t>(p[1]) << 8) |
         (static_cast<uint32_t>(p[2]) << 16) |
         (static_cast<uint32_t>(p[3]) << 24);
}

// Parse RFC 1952 GZIP header and locate raw DEFLATE payload start & length
bool locateDeflatePayload(const uint8_t* data, size_t len, size_t& payloadOffset, size_t& payloadLen, uint32_t& expectedSize) {
  if (!data || len < 18) return false;
  if (data[0] != 0x1F || data[1] != 0x8B || data[2] != 0x08) return false;

  uint8_t flg = data[3];
  size_t pos = 10;

  if (flg & 0x04) { // FEXTRA
    if (pos + 2 > len - 8) return false;
    uint16_t xlen = static_cast<uint16_t>(data[pos] | (data[pos + 1] << 8));
    pos += 2 + xlen;
  }
  if (flg & 0x08) { // FNAME
    while (pos < len - 8 && data[pos] != 0) ++pos;
    if (pos >= len - 8) return false;
    ++pos;
  }
  if (flg & 0x10) { // FCOMMENT
    while (pos < len - 8 && data[pos] != 0) ++pos;
    if (pos >= len - 8) return false;
    ++pos;
  }
  if (flg & 0x02) { // FHCRC
    pos += 2;
  }

  if (pos >= len - 8) return false;
  payloadOffset = pos;
  payloadLen = (len - 8) - pos;
  expectedSize = readLE32(data + len - 4);
  return true;
}

} // namespace

bool isGzipData(const uint8_t* data, size_t len) {
  return data != nullptr && len >= 2 && data[0] == 0x1F && data[1] == 0x8B;
}

bool decompressIfGzip(const uint8_t* data, size_t len, std::string& outText, size_t maxOutBytes) {
  outText.clear();
  if (!data || len == 0) return false;

  if (!isGzipData(data, len)) {
    if (len > maxOutBytes) return false;
    outText.assign(reinterpret_cast<const char*>(data), len);
    return true;
  }

  size_t offset = 0;
  size_t deflateLen = 0;
  uint32_t expectedSize = 0;
  if (!locateDeflatePayload(data, len, offset, deflateLen, expectedSize)) {
    return false;
  }

  size_t allocSize = expectedSize;
  if (allocSize == 0 || allocSize > maxOutBytes) {
    // Reject absurd ISIZE or fall back to bounded cap
    if (expectedSize > maxOutBytes) return false;
    allocSize = maxOutBytes;
  }

  std::vector<uint8_t> outBuf(allocSize);

#ifdef ARDUINO
  // Use ESP32-C3 ROM miniz raw deflate decompressor (zero flash overhead)
  size_t decompLen = tinfl_decompress_mem_to_mem(
      outBuf.data(), outBuf.size(),
      data + offset, deflateLen,
      0); // 0 = raw deflate stream (no zlib header)
  if (decompLen == TINFL_DECOMPRESS_MEM_TO_MEM_FAILED) {
    return false;
  }
  outText.assign(reinterpret_cast<const char*>(outBuf.data()), decompLen);
  return true;
#else
  z_stream strm{};
  strm.next_in = const_cast<Bytef*>(data + offset);
  strm.avail_in = static_cast<uInt>(deflateLen);
  strm.next_out = outBuf.data();
  strm.avail_out = static_cast<uInt>(outBuf.size());

  // -MAX_WBITS tells zlib to decode raw DEFLATE payload directly
  if (inflateInit2(&strm, -MAX_WBITS) != Z_OK) {
    return false;
  }
  int ret = inflate(&strm, Z_FINISH);
  size_t produced = strm.total_out;
  inflateEnd(&strm);

  if (ret != Z_STREAM_END) {
    return false;
  }
  outText.assign(reinterpret_cast<const char*>(outBuf.data()), produced);
  return true;
#endif
}
