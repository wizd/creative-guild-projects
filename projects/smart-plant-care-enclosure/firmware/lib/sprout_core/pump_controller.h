#pragma once

#include <cstdint>

#include "config_model.h"
#include "soil_sensor.h"

namespace sprout {

enum class PumpState : uint8_t {
  kIdle = 0,
  kRunningAuto = 1,
  kRunningManual = 2,
  kCooldown = 3,
  kLockoutDryRun = 4,
};

enum class LockoutReason : uint8_t {
  kNone = 0,
  kContinuousMax60s = 1,
  kWaterLevelLow = 2,
  kNoMoistureRise = 3,
};

struct PumpStatus {
  PumpState state = PumpState::kIdle;
  LockoutReason lockoutReason = LockoutReason::kNone;
  bool pumpOn = false;
  uint32_t remainingRunSec = 0;
  uint32_t cooldownRemainingSec = 0;
  uint32_t continuousRunMs = 0;
  uint32_t totalWateringCount = 0;
  uint8_t consecutiveDryCycles = 0;
  bool hasEverWatered = false;
  uint64_t lastWateredEpoch = 0;
  uint32_t lastWateredAgoSec = 0;
};

class PumpController {
 public:
  static constexpr uint32_t kHardMaxContinuousRunMs =
      static_cast<uint32_t>(kHardMaxContinuousRunSec) * 1000UL;
  static constexpr uint32_t kRestResetContinuousMs = 5000UL;
  static constexpr float kMinMoistureRisePct = 2.0f;

  explicit PumpController(const DeviceConfig& cfg);

  void updateConfig(const DeviceConfig& cfg);
  void restoreLastWateredEpoch(uint64_t epochSec);

  bool startManual(uint32_t durationSec, uint32_t nowMs, uint64_t epochSec,
                   bool waterLevelLow = false);
  void stop(uint32_t nowMs, uint64_t epochSec);
  bool resetLockout(uint32_t nowMs);

  // Evaluate periodic soil sample; may trigger auto-watering or dry-run lockout.
  bool onSoilSample(const SoilReading& reading, bool waterLevelLow, uint32_t nowMs,
                    uint64_t epochSec);

  // Must be called frequently in loop(); returns desired GPIO level (true = pump ON).
  bool tick(uint32_t nowMs, uint64_t epochSec, bool waterLevelLow = false);

  PumpStatus status(uint32_t nowMs) const;
  bool isPumpOn() const { return pumpOn_; }
  bool isLockedOut() const { return state_ == PumpState::kLockoutDryRun; }
  bool consumeWateredEvent() {
    const bool v = wateredEventPending_;
    wateredEventPending_ = false;
    return v;
  }

  static const char* stateToString(PumpState st);
  static const char* lockoutReasonToString(LockoutReason reason);

 private:
  void enterLockout(LockoutReason reason, uint32_t nowMs, uint64_t epochSec);
  void finishRunNormal(uint32_t nowMs, uint64_t epochSec);
  uint32_t effectiveMaxContinuousMs() const;

  DeviceConfig cfg_;
  PumpState state_ = PumpState::kIdle;
  LockoutReason lockoutReason_ = LockoutReason::kNone;

  bool pumpOn_ = false;
  uint32_t runStartMs_ = 0;
  uint32_t targetRunMs_ = 0;
  uint32_t accumulatedContinuousMs_ = 0;
  uint32_t lastStopMs_ = 0;
  bool hasStoppedOnce_ = false;

  uint32_t lastWateredMs_ = 0;
  uint64_t lastWateredEpoch_ = 0;
  bool hasEverWatered_ = false;
  uint32_t totalWateringCount_ = 0;
  bool wateredEventPending_ = false;

  bool awaitingMoistureCheck_ = false;
  float preWaterMoisturePct_ = 0.0f;
  uint8_t consecutiveDryCycles_ = 0;
};

}  // namespace sprout
