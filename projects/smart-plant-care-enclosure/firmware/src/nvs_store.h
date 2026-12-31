#pragma once

#include <cstdint>

#include "config_model.h"

namespace sprout {

class NvsStore {
 public:
  bool load(DeviceConfig& cfg);
  bool save(const DeviceConfig& cfg);
  uint64_t loadLastWateredEpoch();
  bool saveLastWateredEpoch(uint64_t epochSec);
  bool factoryReset();
};

}  // namespace sprout
