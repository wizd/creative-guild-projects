#pragma once

#include <cstdint>
#include <utility>

namespace minipsu {

// TPS55288 I2C Register Map (Datasheet SLVSF01)
namespace tps55288 {
constexpr uint8_t kRegRefLsb   = 0x00;
constexpr uint8_t kRegRefMsb   = 0x01;
constexpr uint8_t kRegIoutLim  = 0x02;
constexpr uint8_t kRegVoutSr   = 0x03;
constexpr uint8_t kRegVoutFs   = 0x04;
constexpr uint8_t kRegCdc      = 0x05;
constexpr uint8_t kRegMode     = 0x06;
constexpr uint8_t kRegStatus   = 0x07;

// Internal feedback ratio = 0.0564 (VOUT_FS = 0x03 => 0.8V..22.0V full range, 20mV/LSB)
constexpr uint16_t kMinRegMv = 800;
constexpr uint16_t kMaxRegMv = 22000;
constexpr uint16_t kStepMv   = 20;

// Encode target mV to 10-bit REF_LSB / REF_MSB pair (VOUT_FS = 0x03, 20mV/LSB)
std::pair<uint8_t, uint8_t> encode_vout_mv(uint16_t target_mv);

// Decode 10-bit REF_LSB / REF_MSB back to mV
uint16_t decode_vout_mv(uint8_t ref_lsb, uint8_t ref_msb);

// Encode output current limit in mA with shunt resistance (uOhm) to IOUT_LIMIT register
// Bit 7 = current limit enable (1), bits 6:0 = 0.5mV/LSB sense voltage (0..63.5mV)
uint8_t encode_iout_limit(uint16_t limit_ma, uint32_t shunt_uohm = 20000);

// Decode IOUT_LIMIT register back to mA
uint16_t decode_iout_limit_ma(uint8_t reg_val, uint32_t shunt_uohm = 20000);

// Parse STATUS register (0x07) flags
struct StatusFlags {
    bool scp;       // Short-circuit protection tripped
    bool ocp;       // Over-current protection active (CC regulation)
    bool ovp;       // Over-voltage protection tripped
    uint8_t mode;   // 0=Boost, 1=Buck, 2=Buck-Boost
};

StatusFlags decode_status(uint8_t status_reg);

}  // namespace tps55288
}  // namespace minipsu
