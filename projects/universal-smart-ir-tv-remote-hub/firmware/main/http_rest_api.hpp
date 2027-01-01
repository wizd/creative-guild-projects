#pragma once

#include "ir_hub_core.hpp"
#include "ir_rmt_driver.hpp"
#include "esp_err.h"

namespace irhub {

struct HubRuntimeState {
    IrRmtDriver* rmt{nullptr};
    MacroScheduler* scheduler{nullptr};
    ClimateAutomationEngine* climate{nullptr};
    float last_temp_c{24.0f};
    float last_rh{50.0f};
};

esp_err_t start_rest_api_server(HubRuntimeState* state);

}  // namespace irhub
