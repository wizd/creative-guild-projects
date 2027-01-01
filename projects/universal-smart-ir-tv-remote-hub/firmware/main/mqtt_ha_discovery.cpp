#include "mqtt_ha_discovery.hpp"

#include "esp_log.h"
#include "mqtt_client.h"

#include <cstdio>

namespace irhub {

namespace {
constexpr const char* TAG = "mqtt_ha";
esp_mqtt_client_handle_t g_client = nullptr;
MacroScheduler* g_sched = nullptr;

void mqtt_event_handler(void*, esp_event_base_t, int32_t event_id, void* event_data) {
    auto* ev = static_cast<esp_mqtt_event_handle_t>(event_data);
    if (event_id == MQTT_EVENT_CONNECTED) {
        ESP_LOGI(TAG, "Connected to MQTT broker, subscribing to irhub command topics");
        esp_mqtt_client_subscribe(g_client, "irhub/+/macro/+/run", 1);
        esp_mqtt_client_subscribe(g_client, "irhub/+/ir/button/+", 1);
    } else if (event_id == MQTT_EVENT_DATA && g_sched != nullptr) {
        std::string topic(ev->topic, ev->topic_len);
        size_t pos = topic.find("/macro/");
        if (pos != std::string::npos) {
            size_t end = topic.find("/run", pos + 7);
            if (end != std::string::npos) {
                std::string macro_id = topic.substr(pos + 7, end - (pos + 7));
                g_sched->trigger_macro(macro_id, static_cast<uint64_t>(xTaskGetTickCount()) * portTICK_PERIOD_MS);
            }
        }
    }
}
}  // namespace

esp_err_t MqttHaClient::start(const std::string& broker_uri, const std::string& device_id, MacroScheduler* scheduler) {
    device_id_ = device_id;
    g_sched = scheduler;

    esp_mqtt_client_config_t cfg = {};
    cfg.broker.address.uri = broker_uri.c_str();
    g_client = esp_mqtt_client_init(&cfg);
    esp_mqtt_client_register_event(g_client, static_cast<esp_mqtt_event_id_t>(ESP_EVENT_ANY_ID), mqtt_event_handler, nullptr);
    return esp_mqtt_client_start(g_client);
}

void MqttHaClient::publish_discovery(const std::vector<std::string>& button_ids, const std::vector<SceneMacro>& macros) {
    if (!g_client) return;
    auto msgs = HaDiscoveryBuilder::build_all(device_id_, "IR-Blaster Hub 360", "1.0.0", button_ids, macros);
    for (const auto& m : msgs) {
        esp_mqtt_client_publish(g_client, m.topic.c_str(), m.payload_json.c_str(), 0, 1, 1);
    }
    std::string status_topic = "irhub/" + device_id_ + "/status";
    esp_mqtt_client_publish(g_client, status_topic.c_str(), "online", 0, 1, 1);
}

void MqttHaClient::publish_sensors(float temp_c, float rh) {
    if (!g_client) return;
    char buf[96];
    std::snprintf(buf, sizeof(buf), "{\"temperature_c\":%.2f,\"humidity_rh\":%.1f}", temp_c, rh);
    std::string topic = "irhub/" + device_id_ + "/sensors";
    esp_mqtt_client_publish(g_client, topic.c_str(), buf, 0, 0, 0);
}

}  // namespace irhub
