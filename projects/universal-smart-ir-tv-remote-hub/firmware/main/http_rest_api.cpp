#include "http_rest_api.hpp"

#include "cJSON.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_timer.h"

#include <cstdio>
#include <cstring>
#include <string>

namespace irhub {

namespace {

constexpr const char* TAG = "rest_api";

void set_cors(httpd_req_t* req) {
    httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS");
    httpd_resp_set_hdr(req, "Access-Control-Allow-Headers", "Content-Type");
}

esp_err_t handle_options(httpd_req_t* req) {
    set_cors(req);
    httpd_resp_send(req, nullptr, 0);
    return ESP_OK;
}

esp_err_t handle_status(httpd_req_t* req) {
    auto* st = static_cast<HubRuntimeState*>(req->user_ctx);
    set_cors(req);
    httpd_resp_set_type(req, "application/json");
    char out[256];
    uint64_t up_s = static_cast<uint64_t>(esp_timer_get_time() / 1000000ULL);
    std::snprintf(out, sizeof(out),
                  "{\"model\":\"IR-Blaster Hub 360\",\"fw\":\"1.0.0\",\"uptime_s\":%llu,"
                  "\"temperature_c\":%.2f,\"humidity_rh\":%.1f,\"ac_cooling\":%s}",
                  static_cast<unsigned long long>(up_s), st->last_temp_c, st->last_rh,
                  st->climate->ac_is_cooling() ? "true" : "false");
    httpd_resp_sendstr(req, out);
    return ESP_OK;
}

esp_err_t handle_ir_send(httpd_req_t* req) {
    auto* st = static_cast<HubRuntimeState*>(req->user_ctx);
    set_cors(req);
    char body[2048] = {};
    int len = httpd_req_recv(req, body, sizeof(body) - 1);
    if (len <= 0) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Empty JSON body");
        return ESP_FAIL;
    }

    cJSON* root = cJSON_Parse(body);
    if (!root) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid JSON");
        return ESP_FAIL;
    }

    IrFrame frame;
    const cJSON* proto = cJSON_GetObjectItem(root, "protocol");
    const cJSON* addr = cJSON_GetObjectItem(root, "address");
    const cJSON* cmd = cJSON_GetObjectItem(root, "command");
    const cJSON* raw = cJSON_GetObjectItem(root, "raw_compact");
    const cJSON* bits = cJSON_GetObjectItem(root, "bits");

    if (proto && cJSON_IsString(proto)) {
        std::string p(proto->valuestring);
        if (p == "NEC") frame.protocol = IrProtocol::NEC;
        else if (p == "SONY_SIRC") frame.protocol = IrProtocol::SONY_SIRC;
        else if (p == "RC5") frame.protocol = IrProtocol::RC5;
        else if (p == "RC6") frame.protocol = IrProtocol::RC6;
        else if (p == "SAMSUNG32") frame.protocol = IrProtocol::SAMSUNG32;
        else if (p == "AC_RAW" && raw && cJSON_IsString(raw)) {
            if (auto dec = IrCodec::decode_raw_compact(raw->valuestring)) {
                frame = *dec;
            }
        }
    }
    if (addr && cJSON_IsNumber(addr)) frame.address = static_cast<uint32_t>(addr->valueint);
    if (cmd && cJSON_IsNumber(cmd)) frame.command = static_cast<uint32_t>(cmd->valueint);
    if (bits && cJSON_IsNumber(bits)) frame.bits = static_cast<uint8_t>(bits->valueint);
    frame.carrier_hz = IrCodec::default_carrier_hz(frame.protocol);

    cJSON_Delete(root);

    esp_err_t err = st->rmt->transmit(frame);
    httpd_resp_set_type(req, "application/json");
    if (err == ESP_OK) {
        httpd_resp_sendstr(req, "{\"ok\":true}");
    } else {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Transmit failed");
    }
    return err;
}

esp_err_t handle_ir_learn(httpd_req_t* req) {
    auto* st = static_cast<HubRuntimeState*>(req->user_ctx);
    set_cors(req);
    httpd_resp_set_type(req, "application/json");
    auto captured = st->rmt->learn_blocking(8000);
    if (!captured) {
        httpd_resp_sendstr(req, "{\"ok\":false,\"error\":\"timeout\"}");
        return ESP_OK;
    }

    std::string raw_compact = captured->protocol == IrProtocol::AC_RAW
                                  ? IrCodec::encode_raw_compact(captured->raw_symbols, captured->carrier_hz)
                                  : "";
    char out[1024];
    std::snprintf(out, sizeof(out),
                  "{\"ok\":true,\"protocol\":\"%s\",\"address\":%lu,\"command\":%lu,"
                  "\"bits\":%u,\"carrier_hz\":%lu,\"raw_compact\":\"%s\"}",
                  IrCodec::protocol_name(captured->protocol),
                  static_cast<unsigned long>(captured->address),
                  static_cast<unsigned long>(captured->command),
                  static_cast<unsigned>(captured->bits),
                  static_cast<unsigned long>(captured->carrier_hz),
                  raw_compact.c_str());
    httpd_resp_sendstr(req, out);
    return ESP_OK;
}

}  // namespace

esp_err_t start_rest_api_server(HubRuntimeState* state) {
    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.uri_match_fn = httpd_uri_match_wildcard;
    httpd_handle_t srv = nullptr;
    ESP_ERROR_CHECK(httpd_start(&srv, &cfg));

    const httpd_uri_t routes[] = {
        {"/api/v1/*", HTTP_OPTIONS, handle_options, state},
        {"/api/v1/status", HTTP_GET, handle_status, state},
        {"/api/v1/sensors", HTTP_GET, handle_status, state},
        {"/api/v1/ir/send", HTTP_POST, handle_ir_send, state},
        {"/api/v1/ir/learn/start", HTTP_POST, handle_ir_learn, state},
    };
    for (const auto& r : routes) {
        ESP_ERROR_CHECK(httpd_register_uri_handler(srv, &r));
    }
    ESP_LOGI(TAG, "Local REST API server listening on port %d", cfg.server_port);
    return ESP_OK;
}

}  // namespace irhub
