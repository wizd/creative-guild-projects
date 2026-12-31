#pragma once

#include <cmath>
#include <cstdint>

namespace pipo {

struct Vec3 {
    float x{0.0f};
    float y{0.0f};
    float z{0.0f};
};

struct Quaternion {
    float w{1.0f};
    float x{0.0f};
    float y{0.0f};
    float z{0.0f};

    void normalize();
    Vec3 expectedGravity() const;
};

struct EulerAngles {
    float roll_deg{0.0f};   // Rotation around X [-180, 180]
    float pitch_deg{0.0f};  // Rotation around Y [-90, 90]
    float yaw_deg{0.0f};    // Rotation around Z [-180, 180]
};

EulerAngles quaternionToEulerDeg(const Quaternion& q);

class MadgwickAhrs {
public:
    explicit MadgwickAhrs(float sample_hz = 200.0f, float beta = 0.08f);

    void reset();
    void setBeta(float beta) { beta_ = beta; }
    void setSampleHz(float hz) { sample_hz_ = hz > 1.0f ? hz : 200.0f; }

    /// Update 6-DOF quaternion with gyro in rad/s and accel in g (or m/s^2, normalized internally).
    void update(float gx_rad, float gy_rad, float gz_rad, float ax, float ay, float az);

    const Quaternion& quaternion() const { return q_; }
    EulerAngles eulerDeg() const { return quaternionToEulerDeg(q_); }

private:
    float sample_hz_;
    float beta_;
    Quaternion q_{1.0f, 0.0f, 0.0f, 0.0f};
};

class MahonyAhrs {
public:
    explicit MahonyAhrs(float sample_hz = 200.0f, float kp = 1.0f, float ki = 0.02f);

    void reset();
    void update(float gx_rad, float gy_rad, float gz_rad, float ax, float ay, float az);

    const Quaternion& quaternion() const { return q_; }
    EulerAngles eulerDeg() const { return quaternionToEulerDeg(q_); }

private:
    float sample_hz_;
    float kp_;
    float ki_;
    float ix_{0.0f};
    float iy_{0.0f};
    float iz_{0.0f};
    Quaternion q_{1.0f, 0.0f, 0.0f, 0.0f};
};

}  // namespace pipo
