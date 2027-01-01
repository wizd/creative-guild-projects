#pragma once

#include <cstddef>
#include <cstdint>

#include "torque_fsm.hpp"

namespace spindrive {

class CdcProtocol {
 public:
  explicit CdcProtocol(TorqueController& ctrl);

  // Process a single LF/CRLF-trimmed command line; writes NDJSON reply into out_buf.
  // Returns length written (excluding null terminator).
  size_t handleCommand(const char* line, char* out_buf, size_t out_cap);

  // Format a single NDJSON telemetry frame into out_buf.
  size_t formatTelemetry(const TelemetrySample& sample, char* out_buf, size_t out_cap) const;

  bool streamingEnabled() const { return stream_enabled_; }
  void setStreamingEnabled(bool en) { stream_enabled_ = en; }

 private:
  size_t formatConfig(char* out_buf, size_t out_cap) const;
  size_t formatStats(char* out_buf, size_t out_cap) const;

  TorqueController& ctrl_;
  bool stream_enabled_;
};

}  // namespace spindrive
