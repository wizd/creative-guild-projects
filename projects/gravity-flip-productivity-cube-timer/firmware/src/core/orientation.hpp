#pragma once

#include <cstdint>

namespace studyfocus {

enum class CubeFace : uint8_t {
    PosY = 0,  // Default 5 min  (screen upright: 0 deg)
    PosX = 1,  // Default 10 min (screen rotated: 270 deg)
    NegY = 2,  // Default 15 min (screen rotated: 180 deg)
    NegX = 3,  // Default 25 min (screen rotated: 90 deg)
    PosZ = 4,  // Default 45 min (screen facing straight up: 0 deg)
    NegZ = 5,  // Default 60 min / Face-down pause when running
    Unknown = 255
};

constexpr uint8_t kFaceCount = 6;

struct Vec3 {
    float x{0.0f};
    float y{0.0f};
    float z{0.0f};
};

struct OrientationConfig {
    float min_gravity_g{0.75f};       // Reject free-fall
    float max_gravity_g{1.25f};       // Reject impact / desk tap shocks
    float align_cos_thresh{0.866f};   // cos(30 deg) alignment cone
    float cross_axis_max{0.45f};      // Hysteresis margin against 45-deg edge jitter
    uint32_t lock_duration_ms{400};   // 400ms continuous stability lock
};

struct OrientationUpdate {
    CubeFace raw_face{CubeFace::Unknown};
    CubeFace locked_face{CubeFace::Unknown};
    bool face_changed{false};
    uint16_t display_rotation_deg{0};
    float lock_progress{0.0f};        // [0.0, 1.0] for UI lock ring indicator
    bool shock_rejected{false};
};

/**
 * Classifies a 3-axis accelerometer reading (in units of g) into one of the 6 cube faces.
 * Returns CubeFace::Unknown if the vector fails magnitude sanity or alignment margins.
 */
CubeFace classifyGravityVector(const Vec3& accel_g, const OrientationConfig& cfg, bool* shock_rejected = nullptr);

/**
 * Computes automatic 0/90/180/270-degree display rotation so countdown text stays upright.
 */
uint16_t displayRotationForFace(CubeFace face);

/**
 * Human-readable face identifier ("+Y", "+X", "-Y", "-X", "+Z", "-Z", "UNKNOWN").
 */
const char* faceName(CubeFace face);

class OrientationTracker {
public:
    explicit OrientationTracker(OrientationConfig cfg = {});

    void reset();
    OrientationUpdate update(const Vec3& accel_g, uint32_t now_ms);

    CubeFace lockedFace() const { return locked_face_; }
    uint16_t displayRotation() const { return displayRotationForFace(locked_face_); }

private:
    OrientationConfig cfg_;
    CubeFace locked_face_{CubeFace::Unknown};
    CubeFace candidate_face_{CubeFace::Unknown};
    uint32_t candidate_since_ms_{0};
    bool candidate_active_{false};
};

}  // namespace studyfocus
