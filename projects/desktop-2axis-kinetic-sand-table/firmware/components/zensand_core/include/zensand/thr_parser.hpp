#pragma once

#include <cstddef>
#include <string>
#include <vector>

#include "zensand/config.hpp"

namespace zensand {

struct ThrParseError {
    size_t line_number = 0;
    std::string message;
};

struct ThrStats {
    size_t point_count = 0;
    size_t comment_lines = 0;
    size_t empty_lines = 0;
    double min_theta_rad = 0.0;
    double max_theta_rad = 0.0;
    double min_rho = 0.0;
    double max_rho = 0.0;
    double total_cartesian_length_mm = 0.0;
    double estimated_duration_s = 0.0;
};

struct ThrParseResult {
    bool ok = true;
    std::vector<ThrPoint> points;
    std::vector<ThrParseError> errors;
    ThrStats stats;
};

enum class RhoOutOfRangePolicy {
    kClamp,
    kReject,
};

/**
 * Standard Sisyphus `.thr` (theta-rho) trajectory parser and serializer.
 * Format: one `<theta_rad> <rho_0_to_1>` pair per line; `#` starts a comment.
 */
class ThrParser {
public:
    static bool parse_line(const std::string& line,
                           size_t line_number,
                           ThrPoint& out_point,
                           bool& out_is_point,
                           ThrParseError& out_error,
                           RhoOutOfRangePolicy rho_policy = RhoOutOfRangePolicy::kClamp);

    static ThrParseResult parse_string(const std::string& content,
                                       const MachineConfig& cfg = MachineConfig{},
                                       RhoOutOfRangePolicy rho_policy = RhoOutOfRangePolicy::kClamp);

    static ThrStats compute_stats(const std::vector<ThrPoint>& points,
                                  const MachineConfig& cfg = MachineConfig{});

    static std::string serialize(const std::vector<ThrPoint>& points,
                                 const std::string& title = "",
                                 const std::string& description = "");
};

}  // namespace zensand
