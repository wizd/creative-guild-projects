#include "pipo/osc_codec.hpp"

#include <cstring>

namespace pipo {

namespace {

void appendPaddedString(std::vector<uint8_t>& buf, const std::string& s) {
    buf.insert(buf.end(), s.begin(), s.end());
    buf.push_back(0);
    while (buf.size() % 4 != 0) {
        buf.push_back(0);
    }
}

void appendBe32(std::vector<uint8_t>& buf, uint32_t v) {
    buf.push_back(static_cast<uint8_t>((v >> 24) & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 16) & 0xFFu));
    buf.push_back(static_cast<uint8_t>((v >> 8) & 0xFFu));
    buf.push_back(static_cast<uint8_t>(v & 0xFFu));
}

void appendBe64(std::vector<uint8_t>& buf, uint64_t v) {
    appendBe32(buf, static_cast<uint32_t>((v >> 32) & 0xFFFFFFFFu));
    appendBe32(buf, static_cast<uint32_t>(v & 0xFFFFFFFFu));
}

bool readPaddedString(const std::vector<uint8_t>& data, size_t& offset, std::string& out) {
    if (offset >= data.size()) return false;
    size_t nul = offset;
    while (nul < data.size() && data[nul] != 0) {
        ++nul;
    }
    if (nul >= data.size()) return false;
    out.assign(reinterpret_cast<const char*>(data.data() + offset), nul - offset);
    offset = nul + 1;
    while (offset % 4 != 0) {
        if (offset >= data.size() || data[offset] != 0) return false;
        ++offset;
    }
    return true;
}

bool readBe32(const std::vector<uint8_t>& data, size_t& offset, uint32_t& out) {
    if (offset + 4 > data.size()) return false;
    out = (static_cast<uint32_t>(data[offset]) << 24) |
          (static_cast<uint32_t>(data[offset + 1]) << 16) |
          (static_cast<uint32_t>(data[offset + 2]) << 8) |
          static_cast<uint32_t>(data[offset + 3]);
    offset += 4;
    return true;
}

}  // namespace

std::vector<uint8_t> encodeOscMessage(const OscMessage& msg) {
    std::vector<uint8_t> out;
    if (msg.address.empty() || msg.address[0] != '/') {
        return out;
    }
    appendPaddedString(out, msg.address);

    std::string tags = ",";
    for (const auto& arg : msg.args) {
        if (std::holds_alternative<float>(arg)) tags.push_back('f');
        else if (std::holds_alternative<int32_t>(arg)) tags.push_back('i');
        else if (std::holds_alternative<std::string>(arg)) tags.push_back('s');
    }
    appendPaddedString(out, tags);

    for (const auto& arg : msg.args) {
        if (const auto* f = std::get_if<float>(&arg)) {
            uint32_t bits = 0;
            std::memcpy(&bits, f, sizeof(bits));
            appendBe32(out, bits);
        } else if (const auto* i = std::get_if<int32_t>(&arg)) {
            appendBe32(out, static_cast<uint32_t>(*i));
        } else if (const auto* s = std::get_if<std::string>(&arg)) {
            appendPaddedString(out, *s);
        }
    }
    return out;
}

bool decodeOscMessage(const std::vector<uint8_t>& data, OscMessage& out_msg) {
    out_msg = OscMessage{};
    if (data.size() < 8 || (data.size() % 4) != 0) {
        return false;
    }
    size_t offset = 0;
    if (!readPaddedString(data, offset, out_msg.address)) return false;
    if (out_msg.address.empty() || out_msg.address[0] != '/') return false;

    std::string tags;
    if (!readPaddedString(data, offset, tags)) return false;
    if (tags.empty() || tags[0] != ',') return false;

    for (size_t idx = 1; idx < tags.size(); ++idx) {
        const char t = tags[idx];
        if (t == 'f') {
            uint32_t bits = 0;
            if (!readBe32(data, offset, bits)) return false;
            float f = 0.0f;
            std::memcpy(&f, &bits, sizeof(f));
            out_msg.args.emplace_back(f);
        } else if (t == 'i') {
            uint32_t bits = 0;
            if (!readBe32(data, offset, bits)) return false;
            out_msg.args.emplace_back(static_cast<int32_t>(bits));
        } else if (t == 's') {
            std::string s;
            if (!readPaddedString(data, offset, s)) return false;
            out_msg.args.emplace_back(std::move(s));
        } else {
            return false;
        }
    }
    return offset == data.size();
}

std::vector<uint8_t> encodeOscBundle(const std::vector<OscMessage>& msgs, uint64_t ntp_timetag) {
    std::vector<uint8_t> out;
    appendPaddedString(out, "#bundle");
    appendBe64(out, ntp_timetag);
    for (const auto& m : msgs) {
        const auto payload = encodeOscMessage(m);
        appendBe32(out, static_cast<uint32_t>(payload.size()));
        out.insert(out.end(), payload.begin(), payload.end());
    }
    return out;
}

}  // namespace pipo
