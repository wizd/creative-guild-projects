#include "pd_protocol.hpp"

#include <algorithm>

namespace wattmeter {

PdMessageHeader parse_pd_header(uint16_t raw_header) {
    PdMessageHeader h{};
    h.msg_type = static_cast<uint8_t>(raw_header & 0x1Fu);
    h.spec_rev = static_cast<uint8_t>((raw_header >> 6) & 0x03u);
    h.port_power_role_source = ((raw_header >> 8) & 0x01u) != 0;
    h.msg_id = static_cast<uint8_t>((raw_header >> 9) & 0x07u);
    h.num_data_objects = static_cast<uint8_t>((raw_header >> 12) & 0x07u);
    h.extended = ((raw_header >> 15) & 0x01u) != 0;
    return h;
}

DecodedPdo decode_source_pdo(uint32_t raw_pdo, uint8_t index) {
    DecodedPdo p{};
    p.index = index;
    p.raw = raw_pdo;

    if (raw_pdo == 0) {
        p.type = PdoType::UNKNOWN;
        return p;
    }

    const uint8_t supply_type = static_cast<uint8_t>((raw_pdo >> 30) & 0x03u);
    if (supply_type == 0) {
        // Fixed Supply PDO (USB PD 3.0 SPR & PD 3.1 EPR Fixed e.g. 28V/5A)
        p.type = PdoType::FIXED;
        p.dual_role_power = ((raw_pdo >> 29) & 0x01u) != 0;
        p.epr_capable = ((raw_pdo >> 23) & 0x01u) != 0;
        const uint32_t v_50mv = (raw_pdo >> 10) & 0x3FFu;
        const uint32_t i_10ma = raw_pdo & 0x3FFu;
        p.min_voltage_mv = v_50mv * 50u;
        p.max_voltage_mv = p.min_voltage_mv;
        p.max_current_ma = i_10ma * 10u;
        p.max_power_mw = static_cast<uint32_t>((static_cast<uint64_t>(p.max_voltage_mv) * p.max_current_ma) / 1000ULL);
        if (p.max_voltage_mv > 20000u) {
            p.epr_capable = true;
        }
    } else if (supply_type == 1) {
        // Battery Supply PDO
        p.type = PdoType::BATTERY;
        p.max_voltage_mv = ((raw_pdo >> 20) & 0x3FFu) * 50u;
        p.min_voltage_mv = ((raw_pdo >> 10) & 0x3FFu) * 50u;
        p.max_power_mw = (raw_pdo & 0x3FFu) * 250u;
    } else if (supply_type == 2) {
        // Variable Supply PDO
        p.type = PdoType::VARIABLE;
        p.max_voltage_mv = ((raw_pdo >> 20) & 0x3FFu) * 50u;
        p.min_voltage_mv = ((raw_pdo >> 10) & 0x3FFu) * 50u;
        p.max_current_ma = (raw_pdo & 0x3FFu) * 10u;
        p.max_power_mw = static_cast<uint32_t>((static_cast<uint64_t>(p.max_voltage_mv) * p.max_current_ma) / 1000ULL);
    } else {
        // Augmented Power Data Object (APDO): bits 29:28 distinguish SPR PPS (00) vs EPR AVS (01)
        const uint8_t apdo_subtype = static_cast<uint8_t>((raw_pdo >> 28) & 0x03u);
        if (apdo_subtype == 0) {
            // SPR Programmable Power Supply (PPS)
            p.type = PdoType::PPS_APDO;
            p.max_voltage_mv = ((raw_pdo >> 17) & 0xFFu) * 100u;
            p.min_voltage_mv = ((raw_pdo >> 8) & 0xFFu) * 100u;
            p.max_current_ma = (raw_pdo & 0x7Fu) * 50u;
            p.max_power_mw = static_cast<uint32_t>((static_cast<uint64_t>(p.max_voltage_mv) * p.max_current_ma) / 1000ULL);
        } else if (apdo_subtype == 1) {
            // USB PD 3.1 EPR Adjustable Voltage Supply (AVS), e.g., 15V-28V 140W PDP
            p.type = PdoType::EPR_AVS_APDO;
            p.epr_capable = true;
            p.max_voltage_mv = ((raw_pdo >> 17) & 0x1FFu) * 100u;
            p.min_voltage_mv = ((raw_pdo >> 8) & 0xFFu) * 100u;
            const uint32_t pdp_w = raw_pdo & 0xFFu;
            p.max_power_mw = pdp_w * 1000u;
            if (p.max_voltage_mv > 0) {
                p.max_current_ma = static_cast<uint32_t>((static_cast<uint64_t>(p.max_power_mw) * 1000ULL) / p.max_voltage_mv);
            }
        }
    }
    return p;
}

size_t decode_source_capabilities(
    const uint32_t* raw_pdos,
    size_t count,
    DecodedPdo* out_pdos,
    size_t out_capacity,
    uint8_t start_index
) {
    if (!raw_pdos || !out_pdos) {
        return 0;
    }
    const size_t n = std::min(count, out_capacity);
    size_t written = 0;
    for (size_t i = 0; i < n; ++i) {
        if (raw_pdos[i] == 0) {
            continue;
        }
        out_pdos[written++] = decode_source_pdo(raw_pdos[i], static_cast<uint8_t>(start_index + i));
    }
    return written;
}

CableEMarkerInfo decode_emarker_vdos(const uint32_t* vdos, size_t vdo_count) {
    CableEMarkerInfo info{};
    if (!vdos || vdo_count < 5) {
        return info;
    }

    // Verify Discover Identity ACK in VDM Header (vdos[0]):
    // Structured VDM (bit 15 = 1), Command Type = ACK (bits 7:6 = 0b01), Command = Discover Identity (bits 4:0 = 1)
    const uint32_t vdm_hdr = vdos[0];
    const bool structured = ((vdm_hdr >> 15) & 0x01u) != 0;
    const uint8_t cmd_type = static_cast<uint8_t>((vdm_hdr >> 6) & 0x03u);
    const uint8_t cmd = static_cast<uint8_t>(vdm_hdr & 0x1Fu);
    if (!structured || cmd_type != 1 || cmd != 1) {
        return info;
    }

    const uint32_t id_hdr = vdos[1];
    const uint32_t product_vdo = vdos[3];
    const uint32_t cable_vdo1 = vdos[4];

    const uint8_t prod_type = static_cast<uint8_t>((id_hdr >> 27) & 0x07u);
    if (prod_type != 3 && prod_type != 4) {
        return info;  // 3 = Passive Cable, 4 = Active Cable
    }

    info.present = true;
    info.is_active_cable = (prod_type == 4);
    info.vendor_id = static_cast<uint16_t>(id_hdr & 0xFFFFu);
    info.product_id = static_cast<uint16_t>((product_vdo >> 16) & 0xFFFFu);

    // Cable VDO1 bits 6:5 -> VBUS Current Handling Capability (01=3A, 10=5A)
    const uint8_t curr_code = static_cast<uint8_t>((cable_vdo1 >> 5) & 0x03u);
    info.max_current_a = (curr_code == 2) ? 5 : 3;

    // Cable VDO1 bits 10:9 -> Max VBUS Voltage (00=20V, 01=30V/28V EPR, 10=40V/36V EPR, 11=50V/48V EPR)
    const uint8_t volt_code = static_cast<uint8_t>((cable_vdo1 >> 9) & 0x03u);
    switch (volt_code) {
        case 0:
            info.max_voltage_v = 20;
            info.epr_capable = false;
            break;
        case 1:
            info.max_voltage_v = 28;
            info.epr_capable = true;
            break;
        case 2:
            info.max_voltage_v = 36;
            info.epr_capable = true;
            break;
        case 3:
            info.max_voltage_v = 48;
            info.epr_capable = true;
            break;
        default:
            info.max_voltage_v = 20;
            info.epr_capable = false;
            break;
    }

    // EPR Mode Capable bit (bit 11 in PD 3.1 Cable VDO1)
    if (((cable_vdo1 >> 11) & 0x01u) != 0) {
        info.epr_capable = true;
        if (info.max_voltage_v < 28) {
            info.max_voltage_v = 48;
        }
    }

    info.max_power_w = static_cast<uint16_t>(info.max_voltage_v * info.max_current_a);
    info.latency_code = static_cast<uint8_t>((cable_vdo1 >> 13) & 0x0Fu);

    const uint8_t speed_code = static_cast<uint8_t>(cable_vdo1 & 0x07u);
    switch (speed_code) {
        case 0:
            info.usb_speed = UsbCableSpeed::USB_2_0_ONLY;
            break;
        case 1:
            info.usb_speed = UsbCableSpeed::USB_3_2_GEN1;
            break;
        case 2:
            info.usb_speed = UsbCableSpeed::USB_3_2_GEN2;
            break;
        case 3:
            info.usb_speed = UsbCableSpeed::USB4_GEN3;
            break;
        case 4:
            info.usb_speed = UsbCableSpeed::USB4_GEN4;
            break;
        default:
            info.usb_speed = UsbCableSpeed::UNKNOWN;
            break;
    }

    return info;
}

}  // namespace wattmeter
