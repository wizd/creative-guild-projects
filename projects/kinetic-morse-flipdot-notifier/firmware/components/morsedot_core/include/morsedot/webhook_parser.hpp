#pragma once

#include <string>
#include <vector>

#include "morsedot/types.hpp"

namespace morsedot {

constexpr size_t kMaxWebhookPayloadBytes = 4096;

// Returns built-in default rules covering GitHub Actions CI, email, and stock alerts.
std::vector<WebhookRule> default_webhook_rules();

// Parses a GitHub webhook JSON payload (workflow_run / check_run / push / issues).
WebhookParseResult parse_github_webhook(const std::string& json_payload,
                                        const std::vector<WebhookRule>& rules);

// Parses a generic MorseDot JSON webhook payload (ci_pass, ci_fail, mail_new, stock_up, stock_down, custom).
WebhookParseResult parse_generic_webhook(const std::string& json_payload,
                                         const std::vector<WebhookRule>& rules);

// Safe minimal JSON string/number/bool field extractor (handles nested simple objects without unsafe eval).
bool json_extract_string(const std::string& json, const std::string& key, std::string& out);
bool json_extract_int(const std::string& json, const std::string& key, int& out);
bool json_extract_bool(const std::string& json, const std::string& key, bool& out);

}  // namespace morsedot
