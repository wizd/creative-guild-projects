#ifndef DAYBREAK_GZIP_UTIL_H
#define DAYBREAK_GZIP_UTIL_H

#include <stddef.h>
#include <stdint.h>
#include <string>

// Returns true if buffer starts with RFC 1952 GZIP magic (0x1F 0x8B)
bool isGzipData(const uint8_t* data, size_t len);

// Decompresses a GZIP buffer into outText (or copies verbatim if not GZIP).
// Limits decompressed output to maxOutBytes to guard against zip bombs.
bool decompressIfGzip(const uint8_t* data, size_t len, std::string& outText, size_t maxOutBytes = 65536);

#endif // DAYBREAK_GZIP_UTIL_H
