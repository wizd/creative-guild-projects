#include "morsedot_hal/http_server.hpp"

#include <cstdio>
#include <string>

#include "morsedot/morse_encoder.hpp"
#include "morsedot/webhook_parser.hpp"

namespace morsedot_hal {

namespace {

bool read_body(httpd_req_t* req, std::string& out) {
  if (req->content_len <= 0 || static_cast<size_t>(req->content_len) > morsedot::kMaxWebhookPayloadBytes) {
    return false;
  }
  out.resize(static_cast<size_t>(req->content_len));
  int received = 0;
  while (received < req->content_len) {
    int ret = httpd_req_recv(req, &out[received], req->content_len - received);
    if (ret <= 0) return false;
    received += ret;
  }
  return true;
}

esp_err_t send_json(httpd_req_t* req, const char* status, const std::string& body) {
  httpd_resp_set_status(req, status);
  httpd_resp_set_type(req, "application/json");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  return httpd_resp_send(req, body.c_str(), static_cast<ssize_t>(body.size()));
}

esp_err_t handle_status(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::lock_guard<std::mutex> g(*ctx->lock);
  const auto& dots = ctx->scheduler->dots();
  char buf[512];
  std::snprintf(
      buf, sizeof(buf),
      "{\"ok\":true,\"mode\":\"%s\",\"muted\":%s,\"dnd_active\":%s,\"queue_depth\":%zu,"
      "\"progress_percent\":%u,\"total_flips\":%lu,"
      "\"dots\":[%d,%d,%d,%d,%d,%d,%d]}",
      morsedot::mode_to_string(ctx->scheduler->mode()),
      ctx->scheduler->is_muted() ? "true" : "false",
      ctx->scheduler->is_dnd_active() ? "true" : "false",
      ctx->scheduler->queue_size(),
      static_cast<unsigned>(ctx->scheduler->progress_percent()),
      static_cast<unsigned long>(ctx->scheduler->total_flips()),
      dots[0].lit ? 1 : 0, dots[1].lit ? 1 : 0, dots[2].lit ? 1 : 0,
      dots[3].lit ? 1 : 0, dots[4].lit ? 1 : 0, dots[5].lit ? 1 : 0, dots[6].lit ? 1 : 0);
  return send_json(req, "200 OK", buf);
}

esp_err_t handle_morse(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::string body;
  if (!read_body(req, body)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"invalid body\"}");
  }
  std::string text;
  if (!morsedot::json_extract_string(body, "text", text) || text.empty()) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"missing text\"}");
  }
  bool sound = true;
  morsedot::json_extract_bool(body, "sound", sound);
  morsedot::NotificationItem item;
  item.source = "api";
  item.event_type = "morse";
  item.text = text;
  item.sound = sound;
  std::lock_guard<std::mutex> g(*ctx->lock);
  ctx->scheduler->enqueue(std::move(item));
  return send_json(req, "200 OK", "{\"ok\":true,\"morse\":\"" + morsedot::encode_morse_string(text) + "\"}");
}

esp_err_t handle_mode(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::string body;
  if (!read_body(req, body)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"invalid body\"}");
  }
  std::string mstr;
  morsedot::Mode mode = morsedot::Mode::WEBHOOK_NOTIFIER;
  if (!morsedot::json_extract_string(body, "mode", mstr) || !morsedot::string_to_mode(mstr, mode)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"invalid mode\"}");
  }
  std::lock_guard<std::mutex> g(*ctx->lock);
  ctx->scheduler->set_mode(mode);
  return send_json(req, "200 OK", std::string("{\"ok\":true,\"mode\":\"") + morsedot::mode_to_string(mode) + "\"}");
}

esp_err_t handle_progress(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::string body;
  if (!read_body(req, body)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"invalid body\"}");
  }
  int pct = 0;
  if (!morsedot::json_extract_int(body, "percent", pct)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"missing percent\"}");
  }
  std::string label;
  morsedot::json_extract_string(body, "label", label);
  std::lock_guard<std::mutex> g(*ctx->lock);
  ctx->scheduler->set_mode(morsedot::Mode::PROGRESS_BAR);
  ctx->scheduler->set_progress_percent(static_cast<uint8_t>(pct < 0 ? 0 : (pct > 100 ? 100 : pct)), label);
  return send_json(req, "200 OK", "{\"ok\":true}");
}

esp_err_t handle_test(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::lock_guard<std::mutex> g(*ctx->lock);
  bool queued = ctx->scheduler->trigger_test_up();
  return send_json(req, "200 OK", queued ? "{\"ok\":true,\"text\":\"UP\",\"morse\":\"..- .--.\"}" : "{\"ok\":false,\"error\":\"muted\"}");
}

esp_err_t handle_github_webhook(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::string body;
  if (!read_body(req, body)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"invalid body\"}");
  }
  std::lock_guard<std::mutex> g(*ctx->lock);
  auto parsed = morsedot::parse_github_webhook(body, *ctx->rules);
  if (!parsed.valid) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"" + parsed.error + "\"}");
  }
  ctx->scheduler->enqueue(std::move(parsed.item));
  return send_json(req, "202 Accepted", "{\"ok\":true,\"queued\":true}");
}

esp_err_t handle_generic_webhook(httpd_req_t* req) {
  auto* ctx = static_cast<ServerContext*>(req->user_ctx);
  std::string body;
  if (!read_body(req, body)) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"invalid body\"}");
  }
  std::lock_guard<std::mutex> g(*ctx->lock);
  auto parsed = morsedot::parse_generic_webhook(body, *ctx->rules);
  if (!parsed.valid) {
    return send_json(req, "400 Bad Request", "{\"ok\":false,\"error\":\"" + parsed.error + "\"}");
  }
  ctx->scheduler->enqueue(std::move(parsed.item));
  return send_json(req, "202 Accepted", "{\"ok\":true,\"queued\":true}");
}

}  // namespace

esp_err_t HttpWebhookServer::start(ServerContext* ctx, uint16_t port) {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = port;
  config.max_uri_handlers = 12;
  esp_err_t err = httpd_start(&server_, &config);
  if (err != ESP_OK) return err;

  const httpd_uri_t routes[] = {
      {"/api/status", HTTP_GET, handle_status, ctx},
      {"/api/morse", HTTP_POST, handle_morse, ctx},
      {"/api/mode", HTTP_POST, handle_mode, ctx},
      {"/api/progress", HTTP_POST, handle_progress, ctx},
      {"/api/test", HTTP_POST, handle_test, ctx},
      {"/api/webhook/github", HTTP_POST, handle_github_webhook, ctx},
      {"/api/webhook/generic", HTTP_POST, handle_generic_webhook, ctx},
  };
  for (const auto& r : routes) {
    httpd_register_uri_handler(server_, &r);
  }
  return ESP_OK;
}

void HttpWebhookServer::stop() {
  if (server_) {
    httpd_stop(server_);
    server_ = nullptr;
  }
}

}  // namespace morsedot_hal
