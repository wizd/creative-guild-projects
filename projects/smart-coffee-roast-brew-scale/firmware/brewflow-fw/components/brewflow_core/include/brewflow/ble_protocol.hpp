#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

#include "brewflow/types.hpp"

namespace brewflow {

// Open-source coffee scale BLE GATT protocol (Decent/OpenScale 0xFFF0 compatible)
// 20-byte telemetry notification frame with trailing XOR checksum.
constexpr uint16_t kBleServiceUuid16 = 0xFFF0;
constexpr uint16_t kBleWeightCharUuid16 = 0xFFF4;
constexpr uint16_t kBleCommandCharUuid16 = 0xFFF5;

constexpr size_t kBleTelemetryFrameLen = 20;

std::array<uint8_t, kBleTelemetryFrameLen> encode_ble_telemetry(const TelemetrySample& sample);

bool decode_ble_telemetry(const uint8_t* data, size_t len, TelemetrySample& out);

CommandAction parse_ble_command(const uint8_t* data, size_t len);

}  // namespace brewflow
