#include "protocol.hpp"

namespace hifidesk {

namespace {
inline std::uint16_t readU16Le(const std::uint8_t* p) {
  return static_cast<std::uint16_t>(p[0]) | (static_cast<std::uint16_t>(p[1]) << 8);
}

inline std::int16_t readI16Le(const std::uint8_t* p) {
  return static_cast<std::int16_t>(readU16Le(p));
}

inline void writeU16Le(std::vector<std::uint8_t>& out, std::uint16_t v) {
  out.push_back(static_cast<std::uint8_t>(v & 0xFFu));
  out.push_back(static_cast<std::uint8_t>((v >> 8) & 0xFFu));
}

inline void writeU32Le(std::vector<std::uint8_t>& out, std::uint32_t v) {
  out.push_back(static_cast<std::uint8_t>(v & 0xFFu));
  out.push_back(static_cast<std::uint8_t>((v >> 8) & 0xFFu));
  out.push_back(static_cast<std::uint8_t>((v >> 16) & 0xFFu));
  out.push_back(static_cast<std::uint8_t>((v >> 24) & 0xFFu));
}
}  // namespace

std::uint16_t crc16Ccitt(const std::uint8_t* data, std::size_t len) {
  std::uint16_t crc = 0xFFFFu;
  for (std::size_t i = 0; i < len; ++i) {
    crc ^= static_cast<std::uint16_t>(data[i]) << 8;
    for (int bit = 0; bit < 8; ++bit) {
      if ((crc & 0x8000u) != 0u) {
        crc = static_cast<std::uint16_t>((crc << 1) ^ 0x1021u);
      } else {
        crc = static_cast<std::uint16_t>(crc << 1);
      }
    }
  }
  return crc;
}

std::vector<std::uint8_t> encodeFrame(CommandId cmd, const std::vector<std::uint8_t>& payload) {
  std::vector<std::uint8_t> out;
  out.reserve(7 + payload.size());
  out.push_back(kFrameSync0);
  out.push_back(kFrameSync1);
  out.push_back(static_cast<std::uint8_t>(cmd));
  writeU16Le(out, static_cast<std::uint16_t>(payload.size()));
  out.insert(out.end(), payload.begin(), payload.end());
  const std::uint16_t crc = crc16Ccitt(out.data() + 2, 3 + payload.size());
  writeU16Le(out, crc);
  return out;
}

bool decodeFrame(const std::vector<std::uint8_t>& raw, ProtocolFrame& out) {
  if (raw.size() < 7) return false;
  if (raw[0] != kFrameSync0 || raw[1] != kFrameSync1) return false;
  const std::uint16_t payload_len = readU16Le(raw.data() + 3);
  if (raw.size() != static_cast<std::size_t>(7u + payload_len)) return false;

  const std::uint16_t expected_crc = readU16Le(raw.data() + 5 + payload_len);
  const std::uint16_t actual_crc = crc16Ccitt(raw.data() + 2, 3 + payload_len);
  if (expected_crc != actual_crc) return false;

  out.cmd = static_cast<CommandId>(raw[2]);
  out.payload.assign(raw.begin() + 5, raw.begin() + 5 + payload_len);
  return true;
}

std::vector<std::uint8_t> handleProtocolFrame(const std::vector<std::uint8_t>& raw, DeviceController& dev) {
  ProtocolFrame frame{};
  if (!decodeFrame(raw, frame)) {
    return encodeFrame(CommandId::AckError, {0x01});  // Bad framing or CRC
  }

  switch (frame.cmd) {
    case CommandId::GetStatus: {
      const DeviceStatus st = dev.status();
      std::vector<std::uint8_t> p;
      writeU32Le(p, st.sample_rate_hz);
      p.push_back(static_cast<std::uint8_t>(st.sr_led));
      p.push_back(static_cast<std::uint8_t>(st.relay));
      p.push_back(static_cast<std::uint8_t>(st.gain));
      p.push_back(static_cast<std::uint8_t>(st.crossfeed));
      p.push_back(static_cast<std::uint8_t>(st.active_preset));
      writeU16Le(p, static_cast<std::uint16_t>(static_cast<std::int16_t>(st.preamp_db * 100.0)));
      writeU32Le(p, static_cast<std::uint32_t>(st.clip_count));
      return encodeFrame(CommandId::AckStatus, p);
    }

    case CommandId::SetBand: {
      // Payload (9 bytes): [idx(1), enabled(1), type(1), freq_x10(u16), gain_x100(i16), q_x1000(u16)]
      if (frame.payload.size() != 9) {
        return encodeFrame(CommandId::AckError, {0x02});
      }
      const std::uint8_t idx = frame.payload[0];
      if (idx >= kNumEqBands) {
        return encodeFrame(CommandId::AckError, {0x03});
      }
      BandConfig cfg{};
      cfg.enabled = frame.payload[1] != 0;
      cfg.type = static_cast<FilterType>(frame.payload[2] <= 4 ? frame.payload[2] : 0);
      cfg.freq_hz = static_cast<double>(readU16Le(frame.payload.data() + 3)) / 10.0;
      cfg.gain_db = static_cast<double>(readI16Le(frame.payload.data() + 5)) / 100.0;
      cfg.q = static_cast<double>(readU16Le(frame.payload.data() + 7)) / 1000.0;
      dev.eq().setBand(idx, cfg);
      return encodeFrame(CommandId::AckOk, {idx});
    }

    case CommandId::SetPreamp: {
      if (frame.payload.size() != 2) {
        return encodeFrame(CommandId::AckError, {0x02});
      }
      const double preamp_db = static_cast<double>(readI16Le(frame.payload.data())) / 100.0;
      dev.eq().setPreampDb(preamp_db);
      return encodeFrame(CommandId::AckOk, {0x03});
    }

    case CommandId::SetCrossfeed: {
      if (frame.payload.size() != 1 || frame.payload[0] > 3) {
        return encodeFrame(CommandId::AckError, {0x02});
      }
      dev.setCrossfeed(static_cast<CrossfeedMode>(frame.payload[0]));
      return encodeFrame(CommandId::AckOk, {frame.payload[0]});
    }

    case CommandId::LoadPreset: {
      if (frame.payload.size() != 1 || frame.payload[0] > 4) {
        return encodeFrame(CommandId::AckError, {0x02});
      }
      dev.loadPreset(static_cast<PresetSlot>(frame.payload[0]));
      return encodeFrame(CommandId::AckOk, {frame.payload[0]});
    }

    case CommandId::ResetFlat: {
      dev.resetFlat();
      return encodeFrame(CommandId::AckOk, {0x00});
    }

    default:
      return encodeFrame(CommandId::AckError, {0x04});
  }
}

}  // namespace hifidesk
