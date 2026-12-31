#include "pipo/ahrs.hpp"

#include <algorithm>
#include <cmath>

namespace pipo {

namespace {
constexpr float kRadToDeg = 57.29577951308232f;
}  // namespace

void Quaternion::normalize() {
    const float n = std::sqrt(w * w + x * x + y * y + z * z);
    if (n < 1e-8f) {
        w = 1.0f;
        x = y = z = 0.0f;
        return;
    }
    const float inv = 1.0f / n;
    w *= inv;
    x *= inv;
    y *= inv;
    z *= inv;
}

Vec3 Quaternion::expectedGravity() const {
    // Gravity direction [0, 0, 1] rotated into body frame by q*
    return Vec3{
        2.0f * (x * z - w * y),
        2.0f * (w * x + y * z),
        w * w - x * x - y * y + z * z,
    };
}

EulerAngles quaternionToEulerDeg(const Quaternion& q) {
    // Intrinsic ZYX (yaw -> pitch -> roll)
    const float sinr_cosp = 2.0f * (q.w * q.x + q.y * q.z);
    const float cosr_cosp = 1.0f - 2.0f * (q.x * q.x + q.y * q.y);
    const float roll = std::atan2(sinr_cosp, cosr_cosp);

    const float sinp = std::clamp(2.0f * (q.w * q.y - q.z * q.x), -1.0f, 1.0f);
    const float pitch = std::asin(sinp);

    const float siny_cosp = 2.0f * (q.w * q.z + q.x * q.y);
    const float cosy_cosp = 1.0f - 2.0f * (q.y * q.y + q.z * q.z);
    const float yaw = std::atan2(siny_cosp, cosy_cosp);

    return EulerAngles{
        roll * kRadToDeg,
        pitch * kRadToDeg,
        yaw * kRadToDeg,
    };
}

MadgwickAhrs::MadgwickAhrs(float sample_hz, float beta)
    : sample_hz_(sample_hz > 1.0f ? sample_hz : 200.0f), beta_(beta) {}

void MadgwickAhrs::reset() {
    q_ = Quaternion{1.0f, 0.0f, 0.0f, 0.0f};
}

void MadgwickAhrs::update(float gx, float gy, float gz, float ax, float ay, float az) {
    const float dt = 1.0f / sample_hz_;
    float q0 = q_.w, q1 = q_.x, q2 = q_.y, q3 = q_.z;

    // Rate of change of quaternion from gyroscope
    float qDot1 = 0.5f * (-q1 * gx - q2 * gy - q3 * gz);
    float qDot2 = 0.5f * (q0 * gx + q2 * gz - q3 * gy);
    float qDot3 = 0.5f * (q0 * gy - q1 * gz + q3 * gx);
    float qDot4 = 0.5f * (q0 * gz + q1 * gy - q2 * gx);

    const float a_norm = std::sqrt(ax * ax + ay * ay + az * az);
    if (a_norm > 1e-6f) {
        const float inv_a = 1.0f / a_norm;
        ax *= inv_a;
        ay *= inv_a;
        az *= inv_a;

        // Auxiliary variables
        const float _2q0 = 2.0f * q0;
        const float _2q1 = 2.0f * q1;
        const float _2q2 = 2.0f * q2;
        const float _2q3 = 2.0f * q3;
        const float _4q0 = 4.0f * q0;
        const float _4q1 = 4.0f * q1;
        const float _4q2 = 4.0f * q2;
        const float _8q1 = 8.0f * q1;
        const float _8q2 = 8.0f * q2;
        const float q0q0 = q0 * q0;
        const float q1q1 = q1 * q1;
        const float q2q2 = q2 * q2;
        const float q3q3 = q3 * q3;

        // Gradient descent corrective step
        float s0 = _4q0 * q2q2 + _2q2 * ax + _4q0 * q1q1 - _2q1 * ay;
        float s1 = _4q1 * q3q3 - _2q3 * ax + 4.0f * q0q0 * q1 - _2q0 * ay - _4q1 + _8q1 * q1q1 + _8q1 * q2q2 + _4q1 * az;
        float s2 = 4.0f * q0q0 * q2 + _2q0 * ax + _4q2 * q3q3 - _2q3 * ay - _4q2 + _8q2 * q1q1 + _8q2 * q2q2 + _4q2 * az;
        float s3 = 4.0f * q1q1 * q3 - _2q1 * ax + 4.0f * q2q2 * q3 - _2q2 * ay;

        const float s_norm = std::sqrt(s0 * s0 + s1 * s1 + s2 * s2 + s3 * s3);
        if (s_norm > 1e-8f) {
            const float inv_s = 1.0f / s_norm;
            qDot1 -= beta_ * s0 * inv_s;
            qDot2 -= beta_ * s1 * inv_s;
            qDot3 -= beta_ * s2 * inv_s;
            qDot4 -= beta_ * s3 * inv_s;
        }
    }

    q_.w = q0 + qDot1 * dt;
    q_.x = q1 + qDot2 * dt;
    q_.y = q2 + qDot3 * dt;
    q_.z = q3 + qDot4 * dt;
    q_.normalize();
}

MahonyAhrs::MahonyAhrs(float sample_hz, float kp, float ki)
    : sample_hz_(sample_hz > 1.0f ? sample_hz : 200.0f), kp_(kp), ki_(ki) {}

void MahonyAhrs::reset() {
    q_ = Quaternion{1.0f, 0.0f, 0.0f, 0.0f};
    ix_ = iy_ = iz_ = 0.0f;
}

void MahonyAhrs::update(float gx, float gy, float gz, float ax, float ay, float az) {
    const float dt = 1.0f / sample_hz_;
    const float a_norm = std::sqrt(ax * ax + ay * ay + az * az);
    if (a_norm > 1e-6f) {
        const float inv_a = 1.0f / a_norm;
        ax *= inv_a;
        ay *= inv_a;
        az *= inv_a;

        const Vec3 g_est = q_.expectedGravity();
        // Error is cross product between measured and estimated gravity
        const float ex = ay * g_est.z - az * g_est.y;
        const float ey = az * g_est.x - ax * g_est.z;
        const float ez = ax * g_est.y - ay * g_est.x;

        if (ki_ > 0.0f) {
            ix_ += ki_ * ex * dt;
            iy_ += ki_ * ey * dt;
            iz_ += ki_ * ez * dt;
            gx += ix_;
            gy += iy_;
            gz += iz_;
        }
        gx += kp_ * ex;
        gy += kp_ * ey;
        gz += kp_ * ez;
    }

    const float q0 = q_.w, q1 = q_.x, q2 = q_.y, q3 = q_.z;
    const float half_dt = 0.5f * dt;
    q_.w = q0 + (-q1 * gx - q2 * gy - q3 * gz) * half_dt;
    q_.x = q1 + (q0 * gx + q2 * gz - q3 * gy) * half_dt;
    q_.y = q2 + (q0 * gy - q1 * gz + q3 * gx) * half_dt;
    q_.z = q3 + (q0 * gz + q1 * gy - q2 * gx) * half_dt;
    q_.normalize();
}

}  // namespace pipo
