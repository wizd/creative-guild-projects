#include "morsedot/webhook_parser.hpp"

#include <algorithm>
#include <cctype>

namespace morsedot {

namespace {

bool is_valid_json_envelope(const std::string& s) {
  if (s.empty() || s.size() > kMaxWebhookPayloadBytes) {
    return false;
  }
  size_t first = s.find_first_not_of(" \t\r\n");
  size_t last = s.find_last_not_of(" \t\r\n");
  if (first == std::string::npos || last == std::string::npos) {
    return false;
  }
  return s[first] == '{' && s[last] == '}';
}

size_t find_key_value_pos(const std::string& json, const std::string& key) {
  std::string needle = "\"" + key + "\"";
  size_t pos = 0;
  while ((pos = json.find(needle, pos)) != std::string::npos) {
    size_t after = pos + needle.size();
    while (after < json.size() && std::isspace(static_cast<unsigned char>(json[after]))) {
      ++after;
    }
    if (after < json.size() && json[after] == ':') {
      ++after;
      while (after < json.size() && std::isspace(static_cast<unsigned char>(json[after]))) {
        ++after;
      }
      return after;
    }
    pos = after;
  }
  return std::string::npos;
}

std::string to_lower(std::string s) {
  std::transform(s.begin(), s.end(), s.begin(),
                 [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
  return s;
}

Priority parse_priority(const std::string& s) {
  std::string lo = to_lower(s);
  if (lo == "critical") return Priority::CRITICAL;
  if (lo == "high") return Priority::HIGH;
  if (lo == "low") return Priority::LOW;
  return Priority::NORMAL;
}

const WebhookRule* match_rule(const std::vector<WebhookRule>& rules,
                              const std::string& source,
                              const std::string& event_type) {
  for (const auto& r : rules) {
    if (!r.enabled) continue;
    bool src_ok = (r.match_source == "*" || r.match_source == source);
    bool ev_ok = (r.match_event == "*" || r.match_event == event_type);
    if (src_ok && ev_ok) {
      return &r;
    }
  }
  return nullptr;
}

}  // namespace

bool json_extract_string(const std::string& json, const std::string& key, std::string& out) {
  size_t pos = find_key_value_pos(json, key);
  if (pos == std::string::npos || pos >= json.size() || json[pos] != '"') {
    return false;
  }
  ++pos;
  std::string val;
  while (pos < json.size()) {
    char c = json[pos++];
    if (c == '\\' && pos < json.size()) {
      char esc = json[pos++];
      if (esc == 'n') val.push_back('\n');
      else if (esc == 't') val.push_back('\t');
      else val.push_back(esc);
    } else if (c == '"') {
      out = val;
      return true;
    } else {
      val.push_back(c);
    }
  }
  return false;
}

bool json_extract_int(const std::string& json, const std::string& key, int& out) {
  size_t pos = find_key_value_pos(json, key);
  if (pos == std::string::npos || pos >= json.size()) {
    return false;
  }
  bool neg = false;
  if (json[pos] == '-') {
    neg = true;
    ++pos;
  }
  if (pos >= json.size() || !std::isdigit(static_cast<unsigned char>(json[pos]))) {
    return false;
  }
  long long acc = 0;
  while (pos < json.size() && std::isdigit(static_cast<unsigned char>(json[pos]))) {
    acc = acc * 10 + (json[pos] - '0');
    if (acc > 1000000000LL) return false;
    ++pos;
  }
  out = static_cast<int>(neg ? -acc : acc);
  return true;
}

bool json_extract_bool(const std::string& json, const std::string& key, bool& out) {
  size_t pos = find_key_value_pos(json, key);
  if (pos == std::string::npos) {
    return false;
  }
  if (json.compare(pos, 4, "true") == 0) {
    out = true;
    return true;
  }
  if (json.compare(pos, 5, "false") == 0) {
    out = false;
    return true;
  }
  return false;
}

std::vector<WebhookRule> default_webhook_rules() {
  return {
      {"gh-ci-fail", "github", "workflow_run.failure", "SOS", 0b01110111, Priority::CRITICAL, true, true},
      {"gh-ci-pass", "github", "workflow_run.success", "OK", 0b01111111, Priority::NORMAL, true, true},
      {"gh-ci-cancel", "github", "workflow_run.cancelled", "CAN", 0b00101010, Priority::LOW, false, true},
      {"gh-push", "github", "push", "PUSH", 0b00001111, Priority::NORMAL, true, true},
      {"gen-ci-fail", "generic", "ci_fail", "ERR", 0b01110111, Priority::CRITICAL, true, true},
      {"gen-ci-pass", "generic", "ci_pass", "UP", 0b01111111, Priority::NORMAL, true, true},
      {"gen-mail", "generic", "mail_new", "MAIL", 0b00010101, Priority::NORMAL, true, true},
      {"gen-stock-up", "generic", "stock_up", "UP", 0b01111000, Priority::HIGH, true, true},
      {"gen-stock-dn", "generic", "stock_down", "DN", 0b00000111, Priority::HIGH, true, true},
  };
}

WebhookParseResult parse_github_webhook(const std::string& json_payload,
                                        const std::vector<WebhookRule>& rules) {
  WebhookParseResult res;
  if (!is_valid_json_envelope(json_payload)) {
    res.error = "Invalid or oversized JSON payload";
    return res;
  }

  std::string conclusion;
  std::string action;
  std::string ref_field;
  std::string event_type;

  if (json_extract_string(json_payload, "conclusion", conclusion)) {
    event_type = "workflow_run." + to_lower(conclusion);
  } else if (json_extract_string(json_payload, "ref", ref_field)) {
    event_type = "push";
  } else if (json_extract_string(json_payload, "action", action)) {
    event_type = "github." + to_lower(action);
  } else {
    res.error = "Unrecognized GitHub webhook payload (missing conclusion/ref/action)";
    return res;
  }

  res.valid = true;
  res.item.source = "github";
  res.item.event_type = event_type;

  if (const WebhookRule* rule = match_rule(rules, "github", event_type)) {
    res.item.text = rule->morse_text;
    res.item.pattern_mask = rule->pattern_mask;
    res.item.priority = rule->priority;
    res.item.sound = rule->sound;
  } else {
    res.item.text = (event_type.find("fail") != std::string::npos) ? "SOS" : "GH";
    res.item.priority = (event_type.find("fail") != std::string::npos) ? Priority::HIGH : Priority::NORMAL;
    res.item.sound = true;
  }
  return res;
}

WebhookParseResult parse_generic_webhook(const std::string& json_payload,
                                         const std::vector<WebhookRule>& rules) {
  WebhookParseResult res;
  if (!is_valid_json_envelope(json_payload)) {
    res.error = "Invalid or oversized JSON payload";
    return res;
  }

  std::string event_type;
  std::string text;
  std::string prio_str;
  int pattern = 0;
  bool sound = true;

  bool has_event = json_extract_string(json_payload, "event", event_type);
  bool has_text = json_extract_string(json_payload, "text", text);
  if (!has_event && !has_text) {
    res.error = "Generic webhook requires 'event' or 'text' field";
    return res;
  }

  event_type = has_event ? to_lower(event_type) : "custom";
  res.valid = true;
  res.item.source = "generic";
  res.item.event_type = event_type;

  if (const WebhookRule* rule = match_rule(rules, "generic", event_type)) {
    res.item.text = has_text ? text : rule->morse_text;
    res.item.pattern_mask = rule->pattern_mask;
    res.item.priority = rule->priority;
    res.item.sound = rule->sound;
  } else {
    res.item.text = has_text ? text : "MSG";
    res.item.priority = Priority::NORMAL;
    res.item.sound = true;
  }

  if (json_extract_string(json_payload, "priority", prio_str)) {
    res.item.priority = parse_priority(prio_str);
  }
  if (json_extract_int(json_payload, "pattern_mask", pattern)) {
    res.item.pattern_mask = static_cast<uint8_t>(pattern & 0x7F);
  }
  if (json_extract_bool(json_payload, "sound", sound)) {
    res.item.sound = sound;
  }
  return res;
}

}  // namespace morsedot
