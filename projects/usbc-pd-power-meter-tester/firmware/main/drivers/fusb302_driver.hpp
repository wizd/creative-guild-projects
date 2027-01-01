#pragma once

#include "pd_protocol.hpp"
#include "driver/i2c_master.h"
#include "esp_err.h"

#include <array>
#include <cstdint>

namespace wattmeter::drivers {

class Fusb302Driver {
public:
    static constexpr uint8_t kRegDeviceId = 0x01;
    static constexpr uint8_t kRegSwitches0 = 0x02;
    static constexpr uint8_t kRegSwitches1 = 0x03;
    static constexpr uint8_t kRegPower = 0x0B;
    static constexpr uint8_t kRegReset = 0x0C;
    static constexpr uint8_t kRegStatus1 = 0x41;
    static constexpr uint8_t kRegFifos = 0x43;

    esp_err_t init_passive_sniffer(i2c_master_bus_handle_t bus, uint8_t addr = 0x22) {
        i2c_device_config_t cfg{};
        cfg.dev_addr_length = I2C_ADDR_BIT_LEN_7;
        cfg.device_address = addr;
        cfg.scl_speed_hz = 400000;
        ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &cfg, &dev_));

        // Software reset, power up internal oscillator + BMC RX, keep CC1/CC2 high-Z (no Rd/Rp interference)
        ESP_ERROR_CHECK(write_reg(kRegReset, 0x03));
        ESP_ERROR_CHECK(write_reg(kRegPower, 0x0F));
        ESP_ERROR_CHECK(write_reg(kRegSwitches0, 0x00));  // High-Z passive monitor
        ESP_ERROR_CHECK(write_reg(kRegSwitches1, 0x20));  // Spec Rev 3.x, auto-CRC disabled in sniffer mode
        return ESP_OK;
    }

    // Actively power VCONN on inactive CC line and issue SOP' Discover Identity to read cable E-Marker
    esp_err_t query_emarker_sop_prime(bool vconn_on_cc2, CableEMarkerInfo& out_info) {
        const uint8_t sw0 = vconn_on_cc2 ? 0x24 : 0x18;  // VCONN on CC2 or CC1, measure opposite CC
        ESP_ERROR_CHECK(write_reg(kRegSwitches0, sw0));
        // Transmit SOP' Structured VDM Discover Identity: Header (1 obj, VDM=0x0F, SpecRev 3.0) + VDM 0xFF008001
        const uint8_t tx_seq[] = {
            kRegFifos,
            0x12, 0x12, 0x13, 0x13,  // SOP' ordered set
            0x86,                    // PackSym 6 bytes
            0x8F, 0x10,              // Header (1 data obj, Vendor Defined)
            0x01, 0x80, 0x00, 0xFF,  // Discover Identity REQ (SVID 0xFF00)
            0xFF, 0x14, 0xFE, 0xA1   // JAM_CRC, EOP, TXOFF, TXON
        };
        ESP_ERROR_CHECK(i2c_master_transmit(dev_, tx_seq, sizeof(tx_seq), 20));

        // Caller polls RX FIFO on PD_INT_N and feeds received VDOs into decode_emarker_vdos()
        out_info = {};
        return ESP_OK;
    }

    bool poll_rx_packet(PdMessageHeader& out_hdr, std::array<uint32_t, 7>& out_objs, size_t& out_count) {
        uint8_t status1 = 0;
        if (read_reg(kRegStatus1, status1) != ESP_OK || (status1 & 0x20u) != 0) {
            return false;  // RX_EMPTY
        }
        uint8_t token = 0;
        uint8_t hdr_bytes[2]{};
        if (read_reg(kRegFifos, token) != ESP_OK) return false;
        if (read_bytes(kRegFifos, hdr_bytes, 2) != ESP_OK) return false;

        const uint16_t raw_hdr = static_cast<uint16_t>(hdr_bytes[0]) | (static_cast<uint16_t>(hdr_bytes[1]) << 8);
        out_hdr = parse_pd_header(raw_hdr);
        out_count = out_hdr.num_data_objects <= 7 ? out_hdr.num_data_objects : 7;
        for (size_t i = 0; i < out_count; ++i) {
            uint8_t d[4]{};
            if (read_bytes(kRegFifos, d, 4) != ESP_OK) return false;
            out_objs[i] = static_cast<uint32_t>(d[0]) |
                          (static_cast<uint32_t>(d[1]) << 8) |
                          (static_cast<uint32_t>(d[2]) << 16) |
                          (static_cast<uint32_t>(d[3]) << 24);
        }
        uint8_t crc_discard[4]{};
        (void)read_bytes(kRegFifos, crc_discard, 4);
        return true;
    }

private:
    i2c_master_dev_handle_t dev_ = nullptr;

    esp_err_t write_reg(uint8_t reg, uint8_t val) {
        uint8_t buf[2] = {reg, val};
        return i2c_master_transmit(dev_, buf, sizeof(buf), 20);
    }

    esp_err_t read_reg(uint8_t reg, uint8_t& val) {
        return i2c_master_transmit_receive(dev_, &reg, 1, &val, 1, 20);
    }

    esp_err_t read_bytes(uint8_t reg, uint8_t* out, size_t len) {
        return i2c_master_transmit_receive(dev_, &reg, 1, out, len, 20);
    }
};

}  // namespace wattmeter::drivers
