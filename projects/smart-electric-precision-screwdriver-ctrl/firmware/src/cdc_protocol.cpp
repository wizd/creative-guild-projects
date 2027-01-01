#include "cdc_protocol.hpp"

#include <cstdio>
#include <cstring>

#include "spindrive_config.hpp"

namespace spindrive {

CdcProtocol::CdcProtocol(TorqueController& ctrl) : ctrl_(ctrl), stream_enabled_(false) {}

size_t CdcProtocol::formatConfig(char* out_buf, size_t out_cap) const {
  const NvmRecord& c = ctrl_.config();
  int n = std::snprintf(
      out_buf, out_cap,
      "{\"type\":\"config\",\"level\":%u,\"thresh_ma\":[%u,%u,%u],"
      "\"soft_ms\":%u,\"debounce_ms\":%u,\"relief_ms\":%u}",
      static_cast<unsigned>(c.active_level),
      static_cast<unsigned>(c.thresh_ma[0]),
      static_cast<unsigned>(c.thresh_ma[1]),
      static_cast<unsigned>(c.thresh_ma[2]),
      static_cast<unsigned>(c.soft_start_ms),
      static_cast<unsigned>(c.stall_debounce_ms),
      static_cast<unsigned>(c.relief_ms));
  return (n > 0) ? static_cast<size_t>(n) : 0U;
}

size_t CdcProtocol::formatStats(char* out_buf, size_t out_cap) const {
  const NvmRecord& c = ctrl_.config();
  const TelemetrySample t = ctrl_.telemetry();
  int n = std::snprintf(
      out_buf, out_cap,
      "{\"type\":\"stats\",\"total_screws\":%u,\"tier_screws\":[%u,%u,%u],"
      "\"stalls\":%u,\"overcurrents\":%u,\"vbat_mv\":%u}",
      static_cast<unsigned>(c.total_screws),
      static_cast<unsigned>(c.tier_screws[0]),
      static_cast<unsigned>(c.tier_screws[1]),
      static_cast<unsigned>(c.tier_screws[2]),
      static_cast<unsigned>(c.stall_trips),
      static_cast<unsigned>(c.oc_faults),
      static_cast<unsigned>(t.vbat_mv));
  return (n > 0) ? static_cast<size_t>(n) : 0U;
}

size_t CdcProtocol::formatTelemetry(const TelemetrySample& s, char* out_buf, size_t out_cap) const {
  int n = std::snprintf(
      out_buf, out_cap,
      "{\"type\":\"tel\",\"t_ms\":%u,\"state\":\"%s\",\"dir\":\"%s\",\"level\":%u,"
      "\"i_raw_ma\":%.1f,\"i_filt_ma\":%.1f,\"pwm_pct\":%u,\"torque_mnm\":%.1f,"
      "\"vbat_mv\":%u,\"led\":%u,\"screws\":%u}",
      static_cast<unsigned>(s.t_ms),
      driveStateName(s.state),
      driveDirName(s.dir),
      static_cast<unsigned>(s.level),
      static_cast<double>(s.i_raw_ma),
      static_cast<double>(s.i_filt_ma),
      static_cast<unsigned>(s.pwm_pct),
      static_cast<double>(s.torque_mnm),
      static_cast<unsigned>(s.vbat_mv),
      s.ring_led_on ? 1U : 0U,
      static_cast<unsigned>(s.total_screws));
  return (n > 0) ? static_cast<size_t>(n) : 0U;
}

size_t CdcProtocol::handleCommand(const char* line, char* out_buf, size_t out_cap) {
  if (!line || !out_buf || out_cap == 0U) {
    return 0U;
  }

  // Trim leading whitespace
  while (*line == ' ' || *line == '\t' || *line == '\r' || *line == '\n') {
    ++line;
  }

  if (std::strcmp(line, "PING") == 0) {
    int n = std::snprintf(out_buf, out_cap,
                          "{\"type\":\"pong\",\"fw\":\"%s\",\"model\":\"%s\"}",
                          kFirmwareVersion, kModelName);
    return (n > 0) ? static_cast<size_t>(n) : 0U;
  }

  if (std::strcmp(line, "GET_CONFIG") == 0) {
    return formatConfig(out_buf, out_cap);
  }

  if (std::strcmp(line, "GET_STATS") == 0) {
    return formatStats(out_buf, out_cap);
  }

  if (std::strcmp(line, "RESET_STATS") == 0) {
    ctrl_.resetStats();
    return formatStats(out_buf, out_cap);
  }

  if (std::strncmp(line, "SET_LEVEL ", 10) == 0) {
    unsigned lvl = 0U;
    if (std::sscanf(line + 10, "%u", &lvl) == 1 && ctrl_.setTorqueLevel(static_cast<uint8_t>(lvl))) {
      return formatConfig(out_buf, out_cap);
    }
    int n = std::snprintf(out_buf, out_cap,
                          "{\"type\":\"error\",\"code\":\"INVALID_LEVEL\"}");
    return (n > 0) ? static_cast<size_t>(n) : 0U;
  }

  if (std::strncmp(line, "SET_THRESH ", 11) == 0) {
    unsigned t1 = 0U, t2 = 0U, t3 = 0U;
    if (std::sscanf(line + 11, "%u %u %u", &t1, &t2, &t3) == 3 &&
        t1 <= 3000U && t2 <= 3000U && t3 <= 3000U &&
        ctrl_.setThresholdsMa(static_cast<uint16_t>(t1),
                              static_cast<uint16_t>(t2),
                              static_cast<uint16_t>(t3))) {
      return formatConfig(out_buf, out_cap);
    }
    int n = std::snprintf(out_buf, out_cap,
                          "{\"type\":\"error\",\"code\":\"INVALID_THRESHOLDS\"}");
    return (n > 0) ? static_cast<size_t>(n) : 0U;
  }

  if (std::strncmp(line, "SET_PARAMS ", 11) == 0) {
    unsigned soft_ms = 0U, deb_ms = 0U, rel_ms = 0U;
    if (std::sscanf(line + 11, "%u %u %u", &soft_ms, &deb_ms, &rel_ms) == 3 &&
        soft_ms <= 1000U && deb_ms <= 1000U && rel_ms <= 1000U &&
        ctrl_.setTimingParams(static_cast<uint16_t>(soft_ms),
                              static_cast<uint16_t>(deb_ms),
                              static_cast<uint16_t>(rel_ms))) {
      return formatConfig(out_buf, out_cap);
    }
    int n = std::snprintf(out_buf, out_cap,
                          "{\"type\":\"error\",\"code\":\"INVALID_PARAMS\"}");
    return (n > 0) ? static_cast<size_t>(n) : 0U;
  }

  if (std::strcmp(line, "STREAM ON") == 0) {
    stream_enabled_ = true;
    int n = std::snprintf(out_buf, out_cap, "{\"type\":\"stream\",\"enabled\":true}");
    return (n > 0) ? static_cast<size_t>(n) : 0U;
  }

  if (std::strcmp(line, "STREAM OFF") == 0) {
    stream_enabled_ = false;
    int n = std::snprintf(out_buf, out_cap, "{\"type\":\"stream\",\"enabled\":false}");
    return (n > 0) ? static_cast<size_t>(n) : 0U;
  }

  int n = std::snprintf(out_buf, out_cap, "{\"type\":\"error\",\"code\":\"UNKNOWN_CMD\"}");
  return (n > 0) ? static_cast<size_t>(n) : 0U;
}

}  // namespace spindrive
