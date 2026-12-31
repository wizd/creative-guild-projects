#include <cstdio>
#include <cstring>
#include <string>

#include "epd_ui.hpp"
#include "kbd_matrix.hpp"
#include "lora_sx1262.hpp"
#include "mesh_crypto.hpp"
#include "mesh_protocol.hpp"
#include "mesh_router.hpp"
#include "power_mgr.hpp"

#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#endif

namespace {

// Pin map matching hardware/kicad/meshdeck.kicad_sch (MD55-A)
constexpr int kPinSpiSck = 12;
constexpr int kPinSpiMosi = 11;
constexpr int kPinSpiMiso = 13;
constexpr int kPinLoraCs = 10;
constexpr int kPinLoraRst = 9;
constexpr int kPinLoraBusy = 8;
constexpr int kPinLoraDio1 = 14;
constexpr int kPinEpdCs = 15;
constexpr int kPinEpdDc = 16;
constexpr int kPinEpdRst = 17;
constexpr int kPinEpdBusy = 18;
constexpr int kPinSosBtn = 21;
constexpr int kPinBuzzer = 47;
constexpr int kPinLedStat = 48;

uint64_t now_ms() {
#ifdef ESP_PLATFORM
  return static_cast<uint64_t>(esp_timer_get_time() / 1000ULL);
#else
  return 0;
#endif
}

void provision_ephemeral_key_if_blank(meshdeck::protocol::DeviceConfig& cfg) {
  bool all_zero = true;
  for (auto b : cfg.psk) {
    if (b != 0) { all_zero = false; break; }
  }
  if (!all_zero) return;
#ifdef ESP_PLATFORM
  esp_fill_random(cfg.psk.data(), cfg.psk.size());
#endif
}

}  // namespace

extern "C" void app_main(void) {
  (void)kPinSpiSck; (void)kPinSpiMosi; (void)kPinSpiMiso;
  (void)kPinLoraCs; (void)kPinLoraRst; (void)kPinLoraBusy; (void)kPinLoraDio1;
  (void)kPinEpdCs; (void)kPinEpdDc; (void)kPinEpdRst; (void)kPinEpdBusy;
  (void)kPinSosBtn; (void)kPinBuzzer; (void)kPinLedStat;

#ifdef ESP_PLATFORM
  ESP_ERROR_CHECK(nvs_flash_init());
  ESP_LOGI("MESHDECK", "Booting MeshDeck MD55-A Off-Grid LoRa Communicator");
#endif

  meshdeck::protocol::DeviceConfig cfg{};
  provision_ephemeral_key_if_blank(cfg);

  auto keys = meshdeck::crypto::derive_channel_keys(cfg.psk, cfg.channel_name);
  meshdeck::router::MeshRouter router(cfg.node_id, keys, cfg.max_hops);
  meshdeck::epd::EpdChatUi ui(8);
  meshdeck::kbd::MatrixKeyboard kbd(3);

  meshdeck::epd::StatusHeader st{};
  st.channel = cfg.channel_name;
  st.peer_count = 0;
  st.battery_pct = meshdeck::power::battery_mv_to_soc(3950);
  st.encrypted = true;
  ui.set_status(st);
  ui.push_message({"SYSTEM", "MD55-A READY (AES-256)", 0, false});
  ui.flush();

#ifdef ESP_PLATFORM
  uint64_t last_activity = now_ms();
  uint64_t last_beacon = 0;
  while (true) {
    uint64_t t = now_ms();
    if (t - last_beacon >= static_cast<uint64_t>(cfg.beacon_interval_s) * 1000ULL) {
      meshdeck::protocol::NodeBeacon b{};
      b.callsign = cfg.callsign;
      b.battery_pct = st.battery_pct;
      (void)router.create_beacon_frame(b, t);
      last_beacon = t;
    }
    auto dec = meshdeck::power::evaluate_power_state(
        static_cast<uint32_t>(t - last_activity),
        cfg.sleep_timeout_s,
        cfg.beacon_interval_s,
        3950,
        false);
    if (dec.target_state == meshdeck::power::PowerState::DeepSleep) {
      esp_sleep_enable_timer_wakeup(static_cast<uint64_t>(dec.wake_timer_s) * 1000000ULL);
      esp_deep_sleep_start();
    }
    vTaskDelay(pdMS_TO_TICKS(20));
  }
#else
  (void)router; (void)kbd; (void)now_ms();
#endif
}
