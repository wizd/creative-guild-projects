#pragma once

#include <cstddef>
#include <cstdint>
#include "roast_presets.hpp"
#include "sensor_frontend.hpp"
#include "thermal_predictor.hpp"

namespace roast {

constexpr size_t kTelemetryFrameBytes = 20;
constexpr int16_t kFaultTempSentinel = -32768;

struct TelemetryPacket {
    float core_temp_c = 0.0f;
    float ambient_temp_c = 0.0f;
    float target_temp_c = 57.0f;
    float carryover_pull_temp_c = 54.0f;
    int32_t eta_seconds = -1;
    float slope_c_per_min = 0.0f;
    PresetId preset_id = PresetId::STEAK_MEDIUM_RARE;
    CookState cook_state = CookState::IDLE;
    ProbeFault probe_a_fault = ProbeFault::OK;
    ProbeFault probe_b_fault = ProbeFault::OK;
    bool buzzer_muted = false;
    bool sensor_ktype = false;
    bool usb_powered = true;
};

/// CRC-8/SMBUS (poly 0x07, init 0x00)
uint8_t compute_crc8(const uint8_t* data, size_t len);

/// Encode TelemetryPacket into 20-byte packed little-endian BLE GATT frame.
void encode_telemetry_frame(const TelemetryPacket& pkt, uint8_t out[kTelemetryFrameBytes]);

/// Decode 20-byte BLE GATT frame; returns false if CRC-8 fails.
bool decode_telemetry_frame(const uint8_t in[kTelemetryFrameBytes], TelemetryPacket& out);

}  // namespace roast
