#include "ble_gatt_server.hpp"

#include "brewflow/ble_protocol.hpp"
#include "esp_log.h"
#include "host/ble_hs.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"

namespace brewflow {

namespace {
constexpr const char* kTag = "bf_ble";
uint16_t g_conn_handle = BLE_HS_CONN_HANDLE_NONE;
uint16_t g_weight_val_handle = 0;
CommandCallback g_cmd_cb;
bool g_connected = false;

int gatt_access_cb(uint16_t, uint16_t, struct ble_gatt_access_ctxt* ctxt, void*) {
  if (ctxt->op == BLE_GATT_ACCESS_OP_WRITE_CHR) {
    uint8_t buf[32]{};
    uint16_t copied = 0;
    ble_hs_mbuf_to_flat(ctxt->om, buf, sizeof(buf), &copied);
    const CommandAction action = parse_ble_command(buf, copied);
    if (action != CommandAction::NONE && g_cmd_cb) {
      g_cmd_cb(action);
    }
    return 0;
  }
  return 0;
}

const struct ble_gatt_svc_def g_gatt_svcs[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = BLE_UUID16_DECLARE(kBleServiceUuid16),
        .characteristics = (struct ble_gatt_chr_def[]){
            {
                .uuid = BLE_UUID16_DECLARE(kBleWeightCharUuid16),
                .access_cb = gatt_access_cb,
                .flags = BLE_GATT_CHR_F_NOTIFY | BLE_GATT_CHR_F_READ,
                .val_handle = &g_weight_val_handle,
            },
            {
                .uuid = BLE_UUID16_DECLARE(kBleCommandCharUuid16),
                .access_cb = gatt_access_cb,
                .flags = BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_WRITE_NO_RSP,
            },
            {0},
        },
    },
    {0},
};

void ble_host_task(void*) {
  nimble_port_run();
  nimble_port_freertos_deinit();
}

int gap_event_cb(struct ble_gap_event* event, void*) {
  if (event->type == BLE_GAP_EVENT_CONNECT) {
    g_connected = (event->connect.status == 0);
    g_conn_handle = g_connected ? event->connect.conn_handle : BLE_HS_CONN_HANDLE_NONE;
  } else if (event->type == BLE_GAP_EVENT_DISCONNECT) {
    g_connected = false;
    g_conn_handle = BLE_HS_CONN_HANDLE_NONE;
  }
  return 0;
}

void ble_on_sync() {
  struct ble_gap_adv_params adv{};
  adv.conn_mode = BLE_GAP_CONN_MODE_UND;
  adv.disc_mode = BLE_GAP_DISC_MODE_GEN;
  ble_gap_adv_start(BLE_OWN_ADDR_PUBLIC, nullptr, BLE_HS_FOREVER, &adv, gap_event_cb, nullptr);
  ESP_LOGI(kTag, "BLE GATT service 0xFFF0 advertising as BrewFlow-Scale");
}
}  // namespace

void BleGattServer::init(CommandCallback on_cmd) {
  g_cmd_cb = std::move(on_cmd);
  nimble_port_init();
  ble_svc_gap_device_name_set("BrewFlow-Scale");
  ble_svc_gap_init();
  ble_svc_gatt_init();
  ble_gatts_count_cfg(g_gatt_svcs);
  ble_gatts_add_svcs(g_gatt_svcs);
  ble_hs_cfg.sync_cb = ble_on_sync;
  nimble_port_freertos_init(ble_host_task);
}

void BleGattServer::notify_telemetry(const TelemetrySample& sample) {
  connected_ = g_connected;
  if (!g_connected || g_conn_handle == BLE_HS_CONN_HANDLE_NONE) {
    return;
  }
  const auto frame = encode_ble_telemetry(sample);
  struct os_mbuf* om = ble_hs_mbuf_from_flat(frame.data(), frame.size());
  if (om != nullptr) {
    ble_gatts_notify_custom(g_conn_handle, g_weight_val_handle, om);
  }
}

}  // namespace brewflow
