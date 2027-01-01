#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace wattmeter {

enum class PdoType : uint8_t {
    FIXED = 0,
    BATTERY = 1,
    VARIABLE = 2,
    PPS_APDO = 3,
    EPR_AVS_APDO = 4,
    UNKNOWN = 255,
};

struct DecodedPdo {
    uint8_t index = 0;            // 1-based PDO position (1..7 SPR, 8..13 EPR)
    PdoType type = PdoType::UNKNOWN;
    uint32_t min_voltage_mv = 0;
    uint32_t max_voltage_mv = 0;
    uint32_t max_current_ma = 0;
    uint32_t max_power_mw = 0;
    bool epr_capable = false;
    bool dual_role_power = false;
    uint32_t raw = 0;
};

struct PdMessageHeader {
    uint8_t msg_type = 0;
    uint8_t spec_rev = 0;         // 0=1.0, 1=2.0, 2=3.0/3.1
    uint8_t msg_id = 0;
    uint8_t num_data_objects = 0;
    bool extended = false;
    bool port_power_role_source = false;
};

enum class UsbCableSpeed : uint8_t {
    USB_2_0_ONLY = 0,
    USB_3_2_GEN1 = 1,
    USB_3_2_GEN2 = 2,
    USB4_GEN3 = 3,
    USB4_GEN4 = 4,
    UNKNOWN = 255,
};

struct CableEMarkerInfo {
    bool present = false;
    bool is_active_cable = false;
    bool epr_capable = false;
    uint16_t vendor_id = 0;
    uint16_t product_id = 0;
    uint8_t max_current_a = 3;     // 3A or 5A
    uint8_t max_voltage_v = 20;    // 20V, 28V(30V), 36V(40V), 48V(50V)
    uint16_t max_power_w = 60;     // 60W, 100W, 140W, 180W, 240W
    UsbCableSpeed usb_speed = UsbCableSpeed::USB_2_0_ONLY;
    uint8_t latency_code = 0;      // 1..8 -> approximate cable length bucket
};

PdMessageHeader parse_pd_header(uint16_t raw_header);
DecodedPdo decode_source_pdo(uint32_t raw_pdo, uint8_t index);
size_t decode_source_capabilities(
    const uint32_t* raw_pdos,
    size_t count,
    DecodedPdo* out_pdos,
    size_t out_capacity,
    uint8_t start_index = 1
);

// Decode SOP' Discover Identity ACK VDO array:
// vdos[0] = VDM Header, vdos[1] = ID Header VDO, vdos[2] = Cert Stat VDO,
// vdos[3] = Product VDO, vdos[4] = Passive/Active Cable VDO 1
CableEMarkerInfo decode_emarker_vdos(const uint32_t* vdos, size_t vdo_count);

}  // namespace wattmeter
