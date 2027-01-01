#pragma once

#include "ir_protocols.hpp"
#include "driver/gpio.h"
#include "esp_err.h"

#include <cstdint>
#include <optional>

namespace irhub {

constexpr gpio_num_t kPinIrTxPwm = GPIO_NUM_4;
constexpr gpio_num_t kPinIrRxIn  = GPIO_NUM_5;
constexpr gpio_num_t kPinI2cSda  = GPIO_NUM_6;
constexpr gpio_num_t kPinI2cScl  = GPIO_NUM_7;
constexpr gpio_num_t kPinStatusLed = GPIO_NUM_8;
constexpr gpio_num_t kPinBootBtn = GPIO_NUM_9;

class IrRmtDriver {
public:
    esp_err_t init();
    esp_err_t transmit(const IrFrame& frame, uint8_t repeat_count = 0);
    std::optional<IrFrame> learn_blocking(uint32_t timeout_ms = 10000);
};

}  // namespace irhub
