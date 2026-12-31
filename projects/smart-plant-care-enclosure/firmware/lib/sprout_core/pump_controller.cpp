#include "pump_controller.h"

#include <algorithm>

namespace sprout {

PumpController::PumpController(const DeviceConfig& cfg) : cfg_(cfg) {
  sanitizeConfig(cfg_);
}

void PumpController::updateConfig(const DeviceConfig& cfg) {
  cfg_ = cfg;
  sanitizeConfig(cfg_);
}

void PumpController::restoreLastWateredEpoch(uint64_t epochSec) {
  if (epochSec > 0) {
    lastWateredEpoch_ = epochSec;
    hasEverWatered_ = true;
  }
}

uint32_t PumpController::effectiveMaxContinuousMs() const {
  const uint32_t cfgMs = static_cast<uint32_t>(cfg_.maxContinuousRunSec) * 1000UL;
  return std::min(cfgMs, kHardMaxContinuousRunMs);
}

bool PumpController::startManual(uint32_t durationSec, uint32_t nowMs, uint64_t epochSec,
                                 bool waterLevelLow) {
  if (state_ == PumpState::kLockoutDryRun) {
    return false;
  }
  if (cfg_.useWaterLevelSwitch && waterLevelLow) {
    enterLockout(LockoutReason::kWaterLevelLow, nowMs, epochSec);
    return false;
  }

  // If pump rested long enough, reset continuous runtime budget.
  if (!pumpOn_ && hasStoppedOnce_ && (nowMs - lastStopMs_) >= kRestResetContinuousMs) {
    accumulatedContinuousMs_ = 0;
  }

  const uint32_t maxMs = effectiveMaxContinuousMs();
  if (accumulatedContinuousMs_ >= maxMs) {
    enterLockout(LockoutReason::kContinuousMax60s, nowMs, epochSec);
    return false;
  }

  const uint32_t clampedSec =
      clampVal<uint32_t>(durationSec, 1, std::min<uint32_t>(cfg_.maxContinuousRunSec,
                                                            kHardMaxContinuousRunSec));
  const uint32_t requestedMs = clampedSec * 1000UL;

  if (pumpOn_) {
    // Update target without resetting runStartMs_ so continuous 60s limit cannot be bypassed!
    const uint32_t elapsed = nowMs - runStartMs_;
    const uint32_t remainingBudget =
        (accumulatedContinuousMs_ + elapsed < maxMs) ? (maxMs - accumulatedContinuousMs_ - elapsed)
                                                     : 0;
    targetRunMs_ = elapsed + std::min(requestedMs, remainingBudget);
    state_ = PumpState::kRunningManual;
    return true;
  }

  pumpOn_ = true;
  runStartMs_ = nowMs;
  targetRunMs_ = requestedMs;
  state_ = PumpState::kRunningManual;
  awaitingMoistureCheck_ = false;
  return true;
}

void PumpController::stop(uint32_t nowMs, uint64_t epochSec) {
  if (!pumpOn_) {
    return;
  }
  finishRunNormal(nowMs, epochSec);
}

bool PumpController::resetLockout(uint32_t nowMs) {
  if (state_ != PumpState::kLockoutDryRun) {
    return false;
  }
  pumpOn_ = false;
  state_ = PumpState::kIdle;
  lockoutReason_ = LockoutReason::kNone;
  accumulatedContinuousMs_ = 0;
  consecutiveDryCycles_ = 0;
  awaitingMoistureCheck_ = false;
  lastStopMs_ = nowMs;
  hasStoppedOnce_ = true;
  return true;
}

bool PumpController::onSoilSample(const SoilReading& reading, bool waterLevelLow, uint32_t nowMs,
                                  uint64_t epochSec) {
  if (cfg_.useWaterLevelSwitch && waterLevelLow) {
    enterLockout(LockoutReason::kWaterLevelLow, nowMs, epochSec);
    return false;
  }

  if (reading.sensorFault) {
    return false;
  }

  // Evaluate whether the previous auto-watering cycle raised soil moisture.
  if (!pumpOn_ && awaitingMoistureCheck_) {
    awaitingMoistureCheck_ = false;
    const float delta = reading.moisturePct - preWaterMoisturePct_;
    if (delta < kMinMoistureRisePct && reading.moisturePct < static_cast<float>(cfg_.moistureThresholdPct)) {
      ++consecutiveDryCycles_;
      if (consecutiveDryCycles_ >= cfg_.dryRunMaxCycles) {
        enterLockout(LockoutReason::kNoMoistureRise, nowMs, epochSec);
        return false;
      }
    } else {
      consecutiveDryCycles_ = 0;
    }
  }

  if (!cfg_.autoWaterEnabled || pumpOn_ || state_ == PumpState::kLockoutDryRun) {
    return false;
  }

  // Cooldown guard
  if (hasStoppedOnce_ && state_ == PumpState::kCooldown) {
    const uint32_t cooldownMs = static_cast<uint32_t>(cfg_.cooldownSec) * 1000UL;
    if ((nowMs - lastStopMs_) < cooldownMs) {
      return false;
    }
    state_ = PumpState::kIdle;
  }

  if (reading.moisturePct >= static_cast<float>(cfg_.moistureThresholdPct)) {
    consecutiveDryCycles_ = 0;
    return false;
  }

  if (hasStoppedOnce_ && (nowMs - lastStopMs_) >= kRestResetContinuousMs) {
    accumulatedContinuousMs_ = 0;
  }

  const uint32_t maxMs = effectiveMaxContinuousMs();
  const uint32_t durMs = std::min<uint32_t>(
      static_cast<uint32_t>(cfg_.pumpDurationSec) * 1000UL, maxMs);

  pumpOn_ = true;
  runStartMs_ = nowMs;
  targetRunMs_ = durMs;
  state_ = PumpState::kRunningAuto;
  preWaterMoisturePct_ = reading.moisturePct;
  awaitingMoistureCheck_ = true;
  return true;
}

bool PumpController::tick(uint32_t nowMs, uint64_t epochSec, bool waterLevelLow) {
  if (cfg_.useWaterLevelSwitch && waterLevelLow && pumpOn_) {
    enterLockout(LockoutReason::kWaterLevelLow, nowMs, epochSec);
    return false;
  }

  if (pumpOn_) {
    const uint32_t elapsed = nowMs - runStartMs_;
    const uint32_t totalContinuous = accumulatedContinuousMs_ + elapsed;
    const uint32_t hardLimit = effectiveMaxContinuousMs();

    // Anti-dry-run protection: continuous runtime hard ceiling (<= 60s).
    if (totalContinuous >= hardLimit) {
      accumulatedContinuousMs_ = hardLimit;
      enterLockout(LockoutReason::kContinuousMax60s, nowMs, epochSec);
      return false;
    }

    if (elapsed >= targetRunMs_) {
      finishRunNormal(nowMs, epochSec);
      return false;
    }
    return true;
  }

  // Transition COOLDOWN -> IDLE once cooldown expires.
  if (state_ == PumpState::kCooldown && hasStoppedOnce_) {
    const uint32_t cooldownMs = static_cast<uint32_t>(cfg_.cooldownSec) * 1000UL;
    if ((nowMs - lastStopMs_) >= cooldownMs) {
      state_ = PumpState::kIdle;
    }
  }
  return false;
}

void PumpController::finishRunNormal(uint32_t nowMs, uint64_t epochSec) {
  const uint32_t elapsed = nowMs - runStartMs_;
  accumulatedContinuousMs_ += elapsed;
  pumpOn_ = false;
  lastStopMs_ = nowMs;
  hasStoppedOnce_ = true;
  lastWateredMs_ = nowMs;
  if (epochSec > 0) {
    lastWateredEpoch_ = epochSec;
  }
  hasEverWatered_ = true;
  ++totalWateringCount_;
  wateredEventPending_ = true;
  state_ = PumpState::kCooldown;
}

void PumpController::enterLockout(LockoutReason reason, uint32_t nowMs, uint64_t epochSec) {
  const bool wasRunning = pumpOn_;
  pumpOn_ = false;
  state_ = PumpState::kLockoutDryRun;
  lockoutReason_ = reason;
  lastStopMs_ = nowMs;
  hasStoppedOnce_ = true;
  if (wasRunning) {
    lastWateredMs_ = nowMs;
    if (epochSec > 0) {
      lastWateredEpoch_ = epochSec;
    }
    hasEverWatered_ = true;
    ++totalWateringCount_;
    wateredEventPending_ = true;
  }
}

PumpStatus PumpController::status(uint32_t nowMs) const {
  PumpStatus st{};
  st.state = state_;
  st.lockoutReason = lockoutReason_;
  st.pumpOn = pumpOn_;
  st.totalWateringCount = totalWateringCount_;
  st.consecutiveDryCycles = consecutiveDryCycles_;
  st.hasEverWatered = hasEverWatered_;
  st.lastWateredEpoch = lastWateredEpoch_;

  if (pumpOn_) {
    const uint32_t elapsed = nowMs - runStartMs_;
    const uint32_t hardLimit = effectiveMaxContinuousMs();
    const uint32_t effectiveTarget =
        std::min(targetRunMs_,
                 (accumulatedContinuousMs_ < hardLimit) ? (hardLimit - accumulatedContinuousMs_) : 0);
    st.remainingRunSec =
        (elapsed < effectiveTarget) ? ((effectiveTarget - elapsed + 999UL) / 1000UL) : 0;
    st.continuousRunMs = accumulatedContinuousMs_ + elapsed;
  } else {
    st.continuousRunMs =
        (hasStoppedOnce_ && (nowMs - lastStopMs_) < kRestResetContinuousMs) ? accumulatedContinuousMs_
                                                                            : 0;
    if (state_ == PumpState::kCooldown && hasStoppedOnce_) {
      const uint32_t cooldownMs = static_cast<uint32_t>(cfg_.cooldownSec) * 1000UL;
      const uint32_t elapsed = nowMs - lastStopMs_;
      st.cooldownRemainingSec =
          (elapsed < cooldownMs) ? ((cooldownMs - elapsed + 999UL) / 1000UL) : 0;
    }
  }

  if (hasEverWatered_ && hasStoppedOnce_) {
    st.lastWateredAgoSec = (nowMs - lastWateredMs_) / 1000UL;
  }
  return st;
}

const char* PumpController::stateToString(PumpState st) {
  switch (st) {
    case PumpState::kIdle:
      return "IDLE";
    case PumpState::kRunningAuto:
      return "RUNNING_AUTO";
    case PumpState::kRunningManual:
      return "RUNNING_MANUAL";
    case PumpState::kCooldown:
      return "COOLDOWN";
    case PumpState::kLockoutDryRun:
      return "LOCKOUT_DRY_RUN";
  }
  return "UNKNOWN";
}

const char* PumpController::lockoutReasonToString(LockoutReason reason) {
  switch (reason) {
    case LockoutReason::kNone:
      return "NONE";
    case LockoutReason::kContinuousMax60s:
      return "CONTINUOUS_MAX_60S";
    case LockoutReason::kWaterLevelLow:
      return "WATER_LEVEL_LOW";
    case LockoutReason::kNoMoistureRise:
      return "NO_MOISTURE_RISE";
  }
  return "UNKNOWN";
}

}  // namespace sprout
