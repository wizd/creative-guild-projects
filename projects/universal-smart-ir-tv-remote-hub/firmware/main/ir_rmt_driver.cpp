#include "ir_rmt_driver.hpp"

#include "driver/rmt_rx.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

#include <algorithm>
#include <vector>

namespace irhub {

namespace {

constexpr const char* TAG = "ir_rmt";
constexpr uint32_t kRmtResolutionHz = 1000000;  // 1us per tick

rmt_channel_handle_t g_tx_chan = nullptr;
rmt_channel_handle_t g_rx_chan = nullptr;
rmt_encoder_handle_t g_copy_encoder = nullptr;
QueueHandle_t g_rx_queue = nullptr;

bool IRAM_ATTR rmt_rx_done_cb(rmt_channel_handle_t, const rmt_rx_done_event_data_t* edata, void* user_data) {
    BaseType_t high_task_wakeup = pdFALSE;
    auto q = static_cast<QueueHandle_t>(user_data);
    xQueueSendFromISR(q, edata, &high_task_wakeup);
    return high_task_wakeup == pdTRUE;
}

}  // namespace

esp_err_t IrRmtDriver::init() {
    // 1. Configure RMT TX channel on GPIO4 -> AO3400A MOSFET gate (6x 940nm IR LED array)
    rmt_tx_channel_config_t tx_cfg = {};
    tx_cfg.gpio_num = kPinIrTxPwm;
    tx_cfg.clk_src = RMT_CLK_SRC_DEFAULT;
    tx_cfg.resolution_hz = kRmtResolutionHz;
    tx_cfg.mem_block_symbols = 64;
    tx_cfg.trans_queue_depth = 4;
    ESP_ERROR_CHECK(rmt_new_tx_channel(&tx_cfg, &g_tx_chan));

    rmt_copy_encoder_config_t copy_cfg = {};
    ESP_ERROR_CHECK(rmt_new_copy_encoder(&copy_cfg, &g_copy_encoder));
    ESP_ERROR_CHECK(rmt_enable(g_tx_chan));

    // 2. Configure RMT RX channel on GPIO5 <- VS1838B/TSOP4838 38kHz demodulator (active-low)
    rmt_rx_channel_config_t rx_cfg = {};
    rx_cfg.gpio_num = kPinIrRxIn;
    rx_cfg.clk_src = RMT_CLK_SRC_DEFAULT;
    rx_cfg.resolution_hz = kRmtResolutionHz;
    rx_cfg.mem_block_symbols = 64;
    ESP_ERROR_CHECK(rmt_new_rx_channel(&rx_cfg, &g_rx_chan));

    g_rx_queue = xQueueCreate(1, sizeof(rmt_rx_done_event_data_t));
    rmt_rx_event_callbacks_t cbs = {.on_recv_done = rmt_rx_done_cb};
    ESP_ERROR_CHECK(rmt_rx_register_event_callbacks(g_rx_chan, &cbs, g_rx_queue));
    ESP_ERROR_CHECK(rmt_enable(g_rx_chan));

    ESP_LOGI(TAG, "RMT IR TX (GPIO%d) & RX (GPIO%d) initialized @ 1us resolution", kPinIrTxPwm, kPinIrRxIn);
    return ESP_OK;
}

esp_err_t IrRmtDriver::transmit(const IrFrame& frame, uint8_t repeat_count) {
    auto syms = IrCodec::encode(frame);
    if (syms.empty()) return ESP_ERR_INVALID_ARG;

    uint32_t carrier = frame.carrier_hz > 0 ? frame.carrier_hz : IrCodec::default_carrier_hz(frame.protocol);
    rmt_carrier_config_t carrier_cfg = {};
    carrier_cfg.frequency_hz = carrier;
    carrier_cfg.duty_cycle = 0.33f;  // 33% duty keeps 660mA pulsed LEDs within safe thermal envelope
    carrier_cfg.flags.polarity_active_low = false;
    ESP_ERROR_CHECK(rmt_apply_carrier(g_tx_chan, &carrier_cfg));

    std::vector<rmt_symbol_word_t> rmt_buf;
    rmt_buf.reserve(syms.size());
    for (const auto& s : syms) {
        rmt_symbol_word_t w = {};
        w.level0 = 1;
        w.duration0 = std::min<uint16_t>(s.mark_us, 32767);
        w.level1 = 0;
        w.duration1 = std::min<uint16_t>(s.space_us, 32767);
        rmt_buf.push_back(w);
    }

    rmt_transmit_config_t tx_cfg = {};
    tx_cfg.loop_count = 0;
    for (uint8_t r = 0; r <= repeat_count; ++r) {
        esp_err_t err = rmt_transmit(g_tx_chan, g_copy_encoder, rmt_buf.data(),
                                     rmt_buf.size() * sizeof(rmt_symbol_word_t), &tx_cfg);
        if (err != ESP_OK) return err;
        ESP_ERROR_CHECK(rmt_tx_wait_all_done(g_tx_chan, pdMS_TO_TICKS(1000)));
        if (r < repeat_count) vTaskDelay(pdMS_TO_TICKS(45));
    }

    ESP_LOGI(TAG, "IR TX %s (%u syms @ %lu Hz)", IrCodec::protocol_name(frame.protocol),
             static_cast<unsigned>(syms.size()), static_cast<unsigned long>(carrier));
    return ESP_OK;
}

std::optional<IrFrame> IrRmtDriver::learn_blocking(uint32_t timeout_ms) {
    static rmt_symbol_word_t rx_buf[512];
    rmt_receive_config_t rx_cfg = {};
    rx_cfg.signal_range_min_ns = 1250;       // Ignore <1.25us spikes
    rx_cfg.signal_range_max_ns = 15000000;   // 15ms idle ends frame

    xQueueReset(g_rx_queue);
    if (rmt_receive(g_rx_chan, rx_buf, sizeof(rx_buf), &rx_cfg) != ESP_OK) {
        return std::nullopt;
    }

    rmt_rx_done_event_data_t ev = {};
    if (xQueueReceive(g_rx_queue, &ev, pdMS_TO_TICKS(timeout_ms)) != pdTRUE) {
        return std::nullopt;
    }

    std::vector<IrSymbol> syms;
    syms.reserve(ev.num_symbols);
    for (size_t i = 0; i < ev.num_symbols; ++i) {
        // VS1838B is active-low: level0==0 corresponds to active IR carrier mark
        uint16_t mark = ev.received_symbols[i].level0 == 0 ? ev.received_symbols[i].duration0 : ev.received_symbols[i].duration1;
        uint16_t space = ev.received_symbols[i].level0 == 0 ? ev.received_symbols[i].duration1 : ev.received_symbols[i].duration0;
        if (mark > 0) syms.push_back({mark, space});
    }

    auto decoded = IrCodec::decode(syms);
    if (decoded.protocol == IrProtocol::UNKNOWN) return std::nullopt;
    return decoded;
}

}  // namespace irhub
