#pragma once

#include "biassync/adalight.hpp"
#include "biassync/network_sync.hpp"
#include "biassync/types.hpp"

#include <array>
#include <cstdint>

namespace biassync {

// Aggregates high-speed USB-Serial/JTAG Adalight + UDP DDP (4048) + UDP E1.31 (5568)
// into a single frame buffer with automatic timeout fallback to standalone mode.
class SyncTransport {
public:
    void init_usb_serial();
    void init_udp_sockets();

    // Polls non-blocking USB-CDC and UDP sockets. Updates active_source and pixel buffer.
    bool poll(uint32_t now_ms, Rgb* out_pixels, uint16_t led_count, SyncSource& active_source);

private:
    AdalightParser adalight_{kMaxTotalLeds};
    std::array<Rgb, kMaxTotalLeds> udp_buf_{};
    int ddp_sock_ = -1;
    int e131_sock_ = -1;
    uint32_t last_external_ms_ = 0;
    SyncSource last_ext_source_ = SyncSource::Standalone;
    static constexpr uint32_t kExternalTimeoutMs = 3000;
};

}  // namespace biassync
