#pragma once

#include "ir_protocols.hpp"
#include "esp_err.h"

namespace irhub {

class Sht40Driver {
public:
    esp_err_t init();
    Sht40Reading read_high_precision();
};

}  // namespace irhub
