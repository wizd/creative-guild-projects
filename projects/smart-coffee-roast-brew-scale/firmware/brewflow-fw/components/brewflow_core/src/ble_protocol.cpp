#include "brewflow/ble_protocol.hpp"

#include <algorithm>
#include <cmath>

namespace brewflow {

namespace {
uint8_t xor_checksum(const uint8_t* data, size_t len) {
  uint8_t acc = 0;
  for (size_t i = 0; i < len; ++i) {
    acc ^= data[i];
  }
  return acc;
}
}  // namespace

std::array<uint8_t, kBleTelemetryFrameLen> encode_ble_telemetry(const TelemetrySample& sample) {
  std::array<uint8_t, kBleTelemetryFrameLen> pkt{};
  pkt[0] = 0x03;  // OpenScale / Decent coffee scale header
  pkt[1] = 0xCE;  // Telemetry frame type

  const int32_t w_tenths = std::clamp<int32_t>(
      static_cast<int32_t>(std::lround(sample.display_weight_g * 10.0)), -32768, 32767);
  const int16_t w16 = static_cast<int16_t>(w_tenths);
  pkt[2] = static_cast<uint8_t>((static_cast<uint16_t>(w16) >> 8) & 0xFF);
  pkt[3] = static_cast<uint8_t>(static_cast<uint16_t>(w16) & 0xFF);

  const int32_t f_tenths = std::clamp<int32_t>(
      static_cast<int32_t>(std::lround(sample.flow_rate_gps * 10.0)), -32768, 32767);
  const int16_t f16 = static_cast<int16_t>(f_tenths);
  pkt[4] = static_cast<uint8_t>((static_cast<uint16_t>(f16) >> 8) & 0xFF);
  pkt[5] = static_cast<uint8_t>(static_cast<uint16_t>(f16) & 0xFF);

  pkt[6] = static_cast<uint8_t>((sample.timer_ms >> 24) & 0xFF);
  pkt[7] = static_cast<uint8_t>((sample.timer_ms >> 16) & 0xFF);
  pkt[8] = static_cast<uint8_t>((sample.timer_ms >> 8) & 0xFF);
  pkt[9] = static_cast<uint8_t>(sample.timer_ms & 0xFF);

  pkt[10] = static_cast<uint8_t>(sample.state);
  pkt[11] = sample.battery_pct;

  uint8_t flags = 0;
  if (sample.stable) flags |= 0x01;
  if (sample.charging) flags |= 0x02;
  if (sample.overload) flags |= 0x04;
  pkt[12] = flags;

  pkt[19] = xor_checksum(pkt.data(), kBleTelemetryFrameLen - 1);
  return pkt;
}

bool decode_ble_telemetry(const uint8_t* data, size_t len, TelemetrySample& out) {
  if (!data || len != kBleTelemetryFrameLen) {
    return false;
  }
  if (data[0] != 0x03 || data[1] != 0xCE) {
    return false;
  }
  if (xor_checksum(data, kBleTelemetryFrameLen - 1) != data[19]) {
    return false;
  }

  const int16_t w16 = static_cast<int16_t>((static_cast<uint16_t>(data[2]) << 8) | data[3]);
  const int16_t f16 = static_cast<int16_t>((static_cast<uint16_t>(data[4]) << 8) | data[5]);
  const uint32_t tms = (static_cast<uint32_t>(data[6]) << 24) |
                       (static_cast<uint32_t>(data[7]) << 16) |
                       (static_cast<uint32_t>(data[8]) << 8) |
                       static_cast<uint32_t>(data[9]);

  out.display_weight_g = static_cast<double>(w16) * 0.1;
  out.filtered_weight_g = out.display_weight_g;
  out.flow_rate_gps = static_cast<double>(f16) * 0.1;
  out.timer_ms = tms;
  out.state = (data[10] <= static_cast<uint8_t>(BrewState::FINISHED))
                  ? static_cast<BrewState>(data[10])
                  : BrewState::IDLE;
  out.battery_pct = data[11];
  out.stable = (data[12] & 0x01) != 0;
  out.charging = (data[12] & 0x02) != 0;
  out.overload = (data[12] & 0x04) != 0;
  return true;
}

CommandAction parse_ble_command(const uint8_t* data, size_t len) {
  if (!data || len < 7 || data[0] != 0x03) {
    return CommandAction::NONE;
  }
  if (xor_checksum(data, len - 1) != data[len - 1]) {
    return CommandAction::NONE;
  }
  if (data[1] == 0x0F) {
    return CommandAction::TARE;
  }
  if (data[1] == 0x0B) {
    if (data[2] == 0x03) return CommandAction::TIMER_TOGGLE;
    if (data[2] == 0x02) return CommandAction::TIMER_RESET;
    if (data[2] == 0x04) return CommandAction::ARM_AUTO;
  }
  return CommandAction::NONE;
}

}  // namespace brewflow
