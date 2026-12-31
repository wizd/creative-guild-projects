#pragma once

#include <cstdint>
#include <string_view>
#include "minipsu_types.hpp"

namespace minipsu {

class HardwareHal {
public:
    virtual ~HardwareHal() = default;
    virtual bool init() = 0;
    virtual bool configure_buck_boost(uint16_t v_mv, uint16_t i_ma, bool enable) = 0;
    virtual void set_output_mosfet(bool enable) = 0;
    virtual bool read_sensors(SensorReading& out_reading) = 0;
    virtual bool poll_physical_estop_pressed() = 0;
    virtual int  poll_encoder_delta() = 0;
    virtual void render_ips_display(const TelemetryFrame& frame) = 0;
    virtual void usb_cdc_write_line(std::string_view line) = 0;
    virtual bool usb_cdc_read_line(char* buf, size_t max_len) = 0;
};

HardwareHal& get_esp32c3_hal();

}  // namespace minipsu
