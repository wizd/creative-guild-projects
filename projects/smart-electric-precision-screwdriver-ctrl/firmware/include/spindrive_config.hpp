#pragma once

#include <cstdint>

namespace spindrive {

// Firmware identity
inline constexpr const char* kFirmwareVersion = "1.0.0";
inline constexpr const char* kModelName = "SpinDrive-Mini";

// RP2040 Hardware Pinout (matches hardware/kicad/spindrive_mini.kicad_sch)
namespace pins {
inline constexpr uint8_t kDrvIn1 = 2;          // PWM Slice 1A (25 kHz)
inline constexpr uint8_t kDrvIn2 = 3;          // PWM Slice 1B (25 kHz)
inline constexpr uint8_t kDrvNSleep = 4;       // Active-high enable
inline constexpr uint8_t kSwFwd = 10;          // Active-low tactile switch (CW)
inline constexpr uint8_t kSwRev = 11;          // Active-low tactile switch (CCW)
inline constexpr uint8_t kSwMode = 12;         // Active-low torque/light button
inline constexpr uint8_t kLedRingPwm = 15;     // AO3400A gate for 3x 3000K nose LEDs
inline constexpr uint8_t kLedT1 = 16;          // Torque tier 1 / SOC LED
inline constexpr uint8_t kLedT2 = 17;          // Torque tier 2 / SOC LED
inline constexpr uint8_t kLedT3 = 18;          // Torque tier 3 / SOC LED
inline constexpr uint8_t kChgStatN = 19;       // TP4056 CHRG open-drain sense
inline constexpr uint8_t kAdcISense = 26;      // ADC0: INA180A1 output (2.0 V/A)
inline constexpr uint8_t kAdcVbat = 27;        // ADC1: 1:2 VBAT divider
}  // namespace pins

// Electrical sensing & N20 3.7V 150RPM motor constants
inline constexpr float kShuntOhms = 0.10f;
inline constexpr float kAmpGain = 20.0f;            // INA180A1: 20 V/V -> 2.00 V/A
inline constexpr float kVoltsPerAmp = kShuntOhms * kAmpGain;  // 2.00 V/A
inline constexpr uint32_t kAdcVrefMv = 3300U;
inline constexpr uint32_t kAdcMaxCount = 4095U;
inline constexpr float kNoLoadCurrentMa = 80.0f;
inline constexpr float kKtMaPerMnm = 3.85f;         // N20 3.7V 150RPM calibration slope

// Control loop timing & default torque calibration
inline constexpr uint32_t kControlTickHz = 1000U;
inline constexpr uint16_t kDefaultThreshMa[3] = {250U, 650U, 1250U};  // 0.05 / 0.15 / 0.30 N·m
inline constexpr uint16_t kMinThreshMa = 150U;
inline constexpr uint16_t kMaxThreshMa = 1550U;
inline constexpr uint16_t kHardOvercurrentMa = 1650U;
inline constexpr uint8_t kHardOcTicks = 2U;  // 2 ms instantaneous fault trip

inline constexpr uint8_t kSoftStartMinPwmPct = 25U;
inline constexpr uint8_t kMaxPwmPct = 100U;
inline constexpr uint16_t kDefaultSoftStartMs = 80U;
inline constexpr uint16_t kInrushBlankingMs = 60U;
inline constexpr uint16_t kDefaultStallDebounceMs = 25U;
inline constexpr uint16_t kActiveBrakeMs = 40U;
inline constexpr uint16_t kDefaultReliefPulseMs = 22U;
inline constexpr uint8_t kReliefPulsePwmPct = 35U;

// Battery protection & lighting
inline constexpr uint16_t kVbatLvcTripMv = 3150U;
inline constexpr uint16_t kVbatLvcRecoverMv = 3350U;
inline constexpr uint32_t kRingLightAutoOffMs = 10000U;
inline constexpr uint16_t kModeLongPressMs = 600U;

}  // namespace spindrive
