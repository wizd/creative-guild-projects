#pragma once

#include <mutex>
#include <vector>

#include "esp_err.h"
#include "esp_http_server.h"
#include "morsedot/scheduler.hpp"
#include "morsedot/types.hpp"

namespace morsedot_hal {

struct ServerContext {
  morsedot::MorseDotScheduler* scheduler = nullptr;
  std::vector<morsedot::WebhookRule>* rules = nullptr;
  std::mutex* lock = nullptr;
};

class HttpWebhookServer {
 public:
  esp_err_t start(ServerContext* ctx, uint16_t port = 80);
  void stop();

 private:
  httpd_handle_t server_ = nullptr;
};

}  // namespace morsedot_hal
