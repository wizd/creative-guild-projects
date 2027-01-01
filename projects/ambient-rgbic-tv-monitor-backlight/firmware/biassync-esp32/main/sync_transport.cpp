#include "sync_transport.hpp"

#include "driver/usb_serial_jtag.h"
#include "esp_log.h"
#include "lwip/sockets.h"
#include <algorithm>
#include <fcntl.h>

namespace biassync {

namespace {
constexpr const char* kTag = "sync_io";

int open_nonblocking_udp(uint16_t port) {
    const int fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_IP);
    if (fd < 0) return -1;
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    if (bind(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
        close(fd);
        return -1;
    }
    const int flags = fcntl(fd, F_GETFL, 0);
    fcntl(fd, F_SETFL, flags | O_NONBLOCK);
    return fd;
}
}  // namespace

void SyncTransport::init_usb_serial() {
    usb_serial_jtag_driver_config_t cfg{};
    cfg.rx_buffer_size = 4096;
    cfg.tx_buffer_size = 512;
    if (usb_serial_jtag_driver_install(&cfg) == ESP_OK) {
        ESP_LOGI(kTag, "USB-Serial/JTAG Adalight receiver ready (4 KB RX FIFO)");
    }
}

void SyncTransport::init_udp_sockets() {
    ddp_sock_ = open_nonblocking_udp(kDdpPort);
    e131_sock_ = open_nonblocking_udp(kE131Port);
    ESP_LOGI(kTag, "UDP sync sockets opened: DDP=%d (fd=%d), E1.31=%d (fd=%d)",
             kDdpPort, ddp_sock_, kE131Port, e131_sock_);
}

bool SyncTransport::poll(uint32_t now_ms, Rgb* out_pixels, uint16_t led_count, SyncSource& active_source) {
    bool new_frame = false;

    // 1. Poll high-speed USB-CDC Adalight stream (Hyperion / Prismatik / BiasSync Studio)
    uint8_t rx_buf[1024];
    const int n_usb = usb_serial_jtag_read_bytes(rx_buf, sizeof(rx_buf), 0);
    if (n_usb > 0 && adalight_.feed(rx_buf, static_cast<size_t>(n_usb))) {
        const uint16_t copy_n = std::min<uint16_t>(led_count, adalight_.last_led_count());
        std::copy_n(adalight_.frame_data(), copy_n, out_pixels);
        last_external_ms_ = now_ms;
        last_ext_source_ = SyncSource::AdalightSerial;
        active_source = SyncSource::AdalightSerial;
        new_frame = true;
    }

    // 2. Poll UDP DDP (:4048)
    if (ddp_sock_ >= 0) {
        uint8_t pkt[1500];
        const ssize_t n = recv(ddp_sock_, pkt, sizeof(pkt), 0);
        if (n > 0) {
            const auto r = DdpProtocol::parse(pkt, static_cast<size_t>(n), udp_buf_.data(), led_count);
            if (r.valid && r.push_frame) {
                std::copy_n(udp_buf_.data(), led_count, out_pixels);
                last_external_ms_ = now_ms;
                last_ext_source_ = SyncSource::UdpDdp;
                active_source = SyncSource::UdpDdp;
                new_frame = true;
            }
        }
    }

    // 3. Poll UDP E1.31 sACN (:5568)
    if (e131_sock_ >= 0) {
        uint8_t pkt[700];
        const ssize_t n = recv(e131_sock_, pkt, sizeof(pkt), 0);
        if (n > 0) {
            const auto r = E131Protocol::parse(pkt, static_cast<size_t>(n), 1, udp_buf_.data(), led_count);
            if (r.valid && r.push_frame) {
                std::copy_n(udp_buf_.data(), led_count, out_pixels);
                last_external_ms_ = now_ms;
                last_ext_source_ = SyncSource::UdpE131;
                active_source = SyncSource::UdpE131;
                new_frame = true;
            }
        }
    }

    if (!new_frame) {
        if (last_ext_source_ != SyncSource::Standalone && (now_ms - last_external_ms_) < kExternalTimeoutMs) {
            active_source = last_ext_source_;
        } else {
            active_source = SyncSource::Standalone;
        }
    }
    return new_frame;
}

}  // namespace biassync
