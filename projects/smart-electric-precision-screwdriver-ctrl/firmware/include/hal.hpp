#pragma once

#include <cstdint>

#include "torque_fsm.hpp"

namespace spindrive {

class HalInterface {
 public:
  virtual ~HalInterface() = default;
  virtual void init() = 0;
  virtual ControlInputs readInputs() = 0;
  virtual void applyMotorOutput(const MotorOutput& out) = 0;
  virtual void applyLedOutput(const LedOutput& out) = 0;
  virtual bool pollUsbLine(char* buf, uint32_t max_len) = 0;
  virtual void writeUsbLine(const char* line) = 0;
  virtual void sleepUntilNextMs() = 0;
};

}  // namespace spindrive
