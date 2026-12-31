#include "ws_telemetry.hpp"

#include "brewflow/ws_protocol.hpp"
#include "esp_log.h"
#include "esp_websocket_client.h"

namespace brewflow {

namespace {
constexpr const char* kTag = "bf_ws";
std::function<void(CommandAction)> g_ws_cmd_cb;
bool g_ws_connected = false;

void ws_event_handler(void*, esp_event_base_t, int32_t event_id, void* event_data) {
  auto* data = static_cast<esp_websocket_event_data_t*>(event_data);
  if (event_id == WEBSOCKET_EVENT_CONNECTED) {
    g_ws_connected = true;
    ESP_LOGI(kTag, "Connected to BrewFlow server");
  } else if (event_id == WEBSOCKET_EVENT_DISCONNECTED) {
    g_ws_connected = false;
  } else if (event_id == WEBSOCKET_EVENT_DATA && data && data->data_ptr && data->data_len > 0) {
    char msg[256]{};
    const int n = data->data_len < 255 ? data->data_len : 255;
    std::memcpy(msg, data->data_ptr, static_cast<size_t>(n));
    const CommandAction act = parse_ws_command_json(msg);
    if (act != CommandAction::NONE && g_ws_cmd_cb) {
      g_ws_cmd_cb(act);
    }
  }
}
}  // namespace

void WsTelemetryClient::init(const char* ws_uri, const char* device_id,
                             std::function<void(CommandAction)> on_cmd) {
  device_id_ = device_id;
  g_ws_cmd_cb = std::move(on_cmd);
  esp_websocket_client_config_t cfg{};
  cfg.uri = ws_uri;
  cfg.reconnect_timeout_ms = 3000;
  auto handle = esp_websocket_client_init(&cfg);
  client_ = handle;
  esp_websocket_register_events(handle, WEBSOCKET_EVENT_ANY, ws_event_handler, nullptr);
  esp_websocket_client_start(handle);
}

void WsTelemetryClient::publish(const TelemetrySample& sample) {
  connected_ = g_ws_connected;
  if (!client_ || !g_ws_connected) return;
  char payload[256]{};
  const size_t len = format_ws_telemetry_json(device_id_, sample, payload, sizeof(payload));
  if (len > 0) {
    esp_websocket_client_send_text(static_cast<esp_websocket_client_handle_t>(client_),
                                   payload, static_cast<int>(len), pdMS_TO_TICKS(20));
  }
}

}  // namespace brewflow
