#pragma once

#include <cstdint>
#include "pipo/ahrs.hpp"

namespace pipo {

struct ImuSample {
    Vec3 accel_g;     // g
    Vec3 gyro_rads;   // rad/s
    float temp_c{25.0f};
};

class Icm42688Driver {
public:
    bool init();
    bool readSample(ImuSample& out);
    void calibrateGyroBias(int samples = 200);

private:
    bool writeReg(uint8_t reg, uint8_t val);
    bool readRegs(uint8_t reg, uint8_t* buf, int len);

    Vec3 gyro_bias_{0.0f, 0.0f, 0.0f};
    void* spi_handle_{nullptr};
};

}  // namespace pipo
