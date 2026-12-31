#include "zensand/thr_parser.hpp"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <sstream>

#include "zensand/kinematics.hpp"

namespace zensand {

namespace {

std::string trim_whitespace(const std::string& s) {
    const size_t first = s.find_first_not_of(" \t\r\n");
    if (first == std::string::npos) {
        return {};
    }
    const size_t last = s.find_last_not_of(" \t\r\n");
    return s.substr(first, last - first + 1);
}

bool parse_double_strict(const std::string& token, double& out) {
    if (token.empty()) {
        return false;
    }
    char* end_ptr = nullptr;
    out = std::strtod(token.c_str(), &end_ptr);
    if (end_ptr == token.c_str() || *end_ptr != '\0' || !std::isfinite(out)) {
        return false;
    }
    return true;
}

}  // namespace

bool ThrParser::parse_line(const std::string& line,
                           size_t line_number,
                           ThrPoint& out_point,
                           bool& out_is_point,
                           ThrParseError& out_error,
                           RhoOutOfRangePolicy rho_policy) {
    out_is_point = false;

    // Strip inline `#` comments
    std::string body = line;
    const size_t hash_pos = body.find('#');
    if (hash_pos != std::string::npos) {
        body = body.substr(0, hash_pos);
    }
    body = trim_whitespace(body);
    if (body.empty()) {
        return true;
    }

    std::istringstream iss(body);
    std::string tok_theta;
    std::string tok_rho;
    std::string extra;
    if (!(iss >> tok_theta >> tok_rho)) {
        out_error = {line_number, "Expected two numeric columns: <theta_rad> <rho_0_to_1>"};
        return false;
    }
    if (iss >> extra) {
        out_error = {line_number, "Unexpected trailing token '" + extra + "' after <theta> <rho>"};
        return false;
    }

    double theta = 0.0;
    double rho = 0.0;
    if (!parse_double_strict(tok_theta, theta)) {
        out_error = {line_number, "Invalid theta value '" + tok_theta + "'"};
        return false;
    }
    if (!parse_double_strict(tok_rho, rho)) {
        out_error = {line_number, "Invalid rho value '" + tok_rho + "'"};
        return false;
    }

    if (rho < 0.0 || rho > 1.0) {
        if (rho_policy == RhoOutOfRangePolicy::kReject) {
            out_error = {line_number, "Rho value out of normalized [0, 1] range"};
            return false;
        }
        rho = std::clamp(rho, 0.0, 1.0);
    }

    out_point = ThrPoint{theta, rho};
    out_is_point = true;
    return true;
}

ThrParseResult ThrParser::parse_string(const std::string& content,
                                       const MachineConfig& cfg,
                                       RhoOutOfRangePolicy rho_policy) {
    ThrParseResult result;
    std::istringstream stream(content);
    std::string line;
    size_t line_num = 0;

    while (std::getline(stream, line)) {
        ++line_num;
        const std::string trimmed = trim_whitespace(line);
        if (trimmed.empty()) {
            ++result.stats.empty_lines;
            continue;
        }
        if (trimmed[0] == '#') {
            ++result.stats.comment_lines;
            continue;
        }

        ThrPoint pt;
        bool is_point = false;
        ThrParseError err;
        if (!parse_line(line, line_num, pt, is_point, err, rho_policy)) {
            result.ok = false;
            result.errors.push_back(err);
        } else if (is_point) {
            result.points.push_back(pt);
        }
    }

    const size_t comments = result.stats.comment_lines;
    const size_t empties = result.stats.empty_lines;
    result.stats = compute_stats(result.points, cfg);
    result.stats.comment_lines = comments;
    result.stats.empty_lines = empties;
    return result;
}

ThrStats ThrParser::compute_stats(const std::vector<ThrPoint>& points, const MachineConfig& cfg) {
    ThrStats stats;
    stats.point_count = points.size();
    if (points.empty()) {
        return stats;
    }

    PolarKinematics kin(cfg);
    stats.min_theta_rad = points.front().theta_rad;
    stats.max_theta_rad = points.front().theta_rad;
    stats.min_rho = points.front().rho_norm;
    stats.max_rho = points.front().rho_norm;

    PolarPose prev_pose = kin.thr_to_pose(points.front());
    for (size_t i = 0; i < points.size(); ++i) {
        const ThrPoint& p = points[i];
        stats.min_theta_rad = std::min(stats.min_theta_rad, p.theta_rad);
        stats.max_theta_rad = std::max(stats.max_theta_rad, p.theta_rad);
        stats.min_rho = std::min(stats.min_rho, p.rho_norm);
        stats.max_rho = std::max(stats.max_rho, p.rho_norm);
        if (i > 0) {
            const PolarPose cur_pose = kin.thr_to_pose(p);
            stats.total_cartesian_length_mm += kin.segment_length_mm(prev_pose, cur_pose);
            prev_pose = cur_pose;
        }
    }

    const double nominal_speed = std::max(0.5, cfg.max_linear_speed_mm_s * 0.85);
    stats.estimated_duration_s = stats.total_cartesian_length_mm / nominal_speed;
    return stats;
}

std::string ThrParser::serialize(const std::vector<ThrPoint>& points,
                                 const std::string& title,
                                 const std::string& description) {
    std::ostringstream oss;
    oss << "# ZenSand Mini Standard Polar Trajectory (.thr)\n";
    if (!title.empty()) {
        oss << "# Title: " << title << "\n";
    }
    if (!description.empty()) {
        oss << "# Description: " << description << "\n";
    }
    oss << "# Format: <theta_rad> <rho_0_to_1>\n";
    oss << "# Points: " << points.size() << "\n";
    oss << std::fixed << std::setprecision(6);
    for (const auto& pt : points) {
        oss << pt.theta_rad << " " << std::clamp(pt.rho_norm, 0.0, 1.0) << "\n";
    }
    return oss.str();
}

}  // namespace zensand
