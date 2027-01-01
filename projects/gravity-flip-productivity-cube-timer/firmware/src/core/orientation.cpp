#include "core/orientation.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace studyfocus {

namespace {

constexpr std::array<Vec3, kFaceCount> kFaceNormals = {{
    { 0.0f,  1.0f,  0.0f},  // PosY
    { 1.0f,  0.0f,  0.0f},  // PosX
    { 0.0f, -1.0f,  0.0f},  // NegY
    {-1.0f,  0.0f,  0.0f},  // NegX
    { 0.0f,  0.0f,  1.0f},  // PosZ
    { 0.0f,  0.0f, -1.0f},  // NegZ
}};

}  // namespace

CubeFace classifyGravityVector(const Vec3& accel_g, const OrientationConfig& cfg, bool* shock_rejected) {
    if (shock_rejected) {
        *shock_rejected = false;
    }

    const float mag_sq = accel_g.x * accel_g.x + accel_g.y * accel_g.y + accel_g.z * accel_g.z;
    const float mag = std::sqrt(mag_sq);
    if (!std::isfinite(mag) || mag < cfg.min_gravity_g || mag > cfg.max_gravity_g) {
        if (shock_rejected) {
            *shock_rejected = true;
        }
        return CubeFace::Unknown;
    }

    const Vec3 unit{accel_g.x / mag, accel_g.y / mag, accel_g.z / mag};

    // Measure projections onto the 6 canonical normals
    float best_dot = -2.0f;
    float second_abs = 0.0f;
    uint8_t best_idx = 0;

    for (uint8_t i = 0; i < kFaceCount; ++i) {
        const auto& n = kFaceNormals[i];
        const float dot = unit.x * n.x + unit.y * n.y + unit.z * n.z;
        if (dot > best_dot) {
            best_dot = dot;
            best_idx = i;
        }
    }

    // Compute largest orthogonal axis magnitude for deadzone check
    const float ax = std::fabs(unit.x);
    const float ay = std::fabs(unit.y);
    const float az = std::fabs(unit.z);
    if (best_idx == 0 || best_idx == 2) {
        second_abs = std::max(ax, az);
    } else if (best_idx == 1 || best_idx == 3) {
        second_abs = std::max(ay, az);
    } else {
        second_abs = std::max(ax, ay);
    }

    if (best_dot >= cfg.align_cos_thresh && second_abs <= cfg.cross_axis_max) {
        return static_cast<CubeFace>(best_idx);
    }
    return CubeFace::Unknown;
}

uint16_t displayRotationForFace(CubeFace face) {
    switch (face) {
        case CubeFace::PosY: return 0;
        case CubeFace::PosX: return 270;
        case CubeFace::NegY: return 180;
        case CubeFace::NegX: return 90;
        case CubeFace::PosZ: return 0;
        case CubeFace::NegZ: return 0;
        default:             return 0;
    }
}

const char* faceName(CubeFace face) {
    switch (face) {
        case CubeFace::PosY: return "+Y";
        case CubeFace::PosX: return "+X";
        case CubeFace::NegY: return "-Y";
        case CubeFace::NegX: return "-X";
        case CubeFace::PosZ: return "+Z";
        case CubeFace::NegZ: return "-Z";
        default:             return "UNKNOWN";
    }
}

OrientationTracker::OrientationTracker(OrientationConfig cfg) : cfg_(cfg) {}

void OrientationTracker::reset() {
    locked_face_ = CubeFace::Unknown;
    candidate_face_ = CubeFace::Unknown;
    candidate_since_ms_ = 0;
    candidate_active_ = false;
}

OrientationUpdate OrientationTracker::update(const Vec3& accel_g, uint32_t now_ms) {
    OrientationUpdate out{};
    out.raw_face = classifyGravityVector(accel_g, cfg_, &out.shock_rejected);
    out.locked_face = locked_face_;
    out.display_rotation_deg = displayRotationForFace(locked_face_);

    if (out.raw_face == CubeFace::Unknown) {
        // Transient motion or diagonal tilt breaks stability lock timer
        candidate_active_ = false;
        candidate_face_ = CubeFace::Unknown;
        out.lock_progress = 0.0f;
        return out;
    }

    if (out.raw_face == locked_face_) {
        candidate_active_ = false;
        candidate_face_ = locked_face_;
        out.lock_progress = 1.0f;
        return out;
    }

    if (!candidate_active_ || candidate_face_ != out.raw_face) {
        candidate_face_ = out.raw_face;
        candidate_since_ms_ = now_ms;
        candidate_active_ = true;
        out.lock_progress = (cfg_.lock_duration_ms == 0) ? 1.0f : 0.0f;
    }

    const uint32_t elapsed = now_ms - candidate_since_ms_;
    if (elapsed >= cfg_.lock_duration_ms) {
        locked_face_ = candidate_face_;
        candidate_active_ = false;
        out.locked_face = locked_face_;
        out.face_changed = true;
        out.display_rotation_deg = displayRotationForFace(locked_face_);
        out.lock_progress = 1.0f;
    } else {
        out.lock_progress = static_cast<float>(elapsed) / static_cast<float>(cfg_.lock_duration_ms);
    }

    return out;
}

}  // namespace studyfocus
