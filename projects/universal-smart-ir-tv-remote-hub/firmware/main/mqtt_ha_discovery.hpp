#pragma once

#include "ir_hub_core.hpp"
#include "esp_err.h"

#include <string>

namespace irhub {

class MqttHaClient {
public:
    esp_err_t start(const std::string& broker_uri, const std::string& device_id, MacroScheduler* scheduler);
    void publish_sensors(float temp_c, float rh);
    void publish_discovery(const std::vector<std::string>& button_ids, const std::vector<SceneMacro>& macros);

private:
    std::string device_id_;
};

}  // namespace irhub
