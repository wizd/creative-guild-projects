// SPDX-License-Identifier: MIT
#include "bt_audio.h"

#include <stdatomic.h>
#include <string.h>

#include "app_events.h"
#include "audio_out.h"
#include "esp_a2dp_api.h"
#include "esp_avrc_api.h"
#include "esp_bt.h"
#include "esp_bt_device.h"
#include "esp_bt_main.h"
#include "esp_check.h"
#include "esp_gap_bt_api.h"
#include "esp_log.h"

static const char *TAG = "bt";

static _Atomic uint8_t s_volume;
static _Atomic bool s_volume_watched; // phone registered for volume changes
static _Atomic bool s_avrc_up;
static _Atomic bool s_pairable;
static _Atomic uint8_t s_label;
static esp_avrc_rn_evt_cap_mask_t s_peer_events;

// AVRCP transaction labels run from 0 to 15
static uint8_t next_label(void)
{
    return s_label++ & 0x0F;
}

static void request_track_info(void)
{
    esp_avrc_ct_send_metadata_cmd(next_label(), ESP_AVRC_MD_ATTR_TITLE | ESP_AVRC_MD_ATTR_ARTIST);
}

static void watch(uint8_t event_id)
{
    if (esp_avrc_rn_evt_bit_mask_operation(ESP_AVRC_BIT_MASK_OP_TEST, &s_peer_events, event_id)) {
        esp_avrc_ct_send_register_notification_cmd(next_label(), event_id, 0);
    }
}

static void gap_cb(esp_bt_gap_cb_event_t event, esp_bt_gap_cb_param_t *param)
{
    switch (event) {
    case ESP_BT_GAP_AUTH_CMPL_EVT:
        if (param->auth_cmpl.stat == ESP_BT_STATUS_SUCCESS) {
            ESP_LOGI(TAG, "paired with %s", param->auth_cmpl.device_name);
        } else {
            ESP_LOGW(TAG, "pairing failed, status %d", param->auth_cmpl.stat);
        }
        break;
    case ESP_BT_GAP_CFM_REQ_EVT:
        // No display or keypad means "just works" pairing, so only accept it in pairing mode.
        // Bonded phones reuse their link key and never get here.
        if (!s_pairable) {
            ESP_LOGW(TAG, "pairing request refused, not in pairing mode");
        }
        esp_bt_gap_ssp_confirm_reply(param->cfm_req.bda, s_pairable);
        break;
    default:
        break;
    }
}

static int sbc_sample_rate(const esp_a2d_cie_sbc_t *sbc)
{
    if (sbc->samp_freq & ESP_A2D_SBC_CIE_SF_48K) {
        return 48000;
    }
    if (sbc->samp_freq & ESP_A2D_SBC_CIE_SF_44K) {
        return 44100;
    }
    return sbc->samp_freq & ESP_A2D_SBC_CIE_SF_32K ? 32000 : 16000;
}

static void a2dp_cb(esp_a2d_cb_event_t event, esp_a2d_cb_param_t *param)
{
    switch (event) {
    case ESP_A2D_CONNECTION_STATE_EVT:
        if (param->conn_stat.state == ESP_A2D_CONNECTION_STATE_CONNECTED) {
            app_event_t e = {.id = APP_EVT_LINK_UP};
            memcpy(e.bda, param->conn_stat.remote_bda, sizeof(e.bda));
            app_event_post(&e);
        } else if (param->conn_stat.state == ESP_A2D_CONNECTION_STATE_DISCONNECTED) {
            bool lost = param->conn_stat.disc_rsn == ESP_A2D_DISC_RSN_ABNORMAL;
            app_event_post(&(app_event_t){.id = APP_EVT_LINK_DOWN, .flag = lost});
        }
        break;
    case ESP_A2D_AUDIO_STATE_EVT:
        app_event_post(&(app_event_t){.id = APP_EVT_STREAM, .flag = param->audio_stat.state == ESP_A2D_AUDIO_STATE_STARTED});
        break;
    case ESP_A2D_AUDIO_CFG_EVT:
        if (param->audio_cfg.mcc.type == ESP_A2D_MCT_SBC) {
            const esp_a2d_cie_sbc_t *sbc = &param->audio_cfg.mcc.cie.sbc_info;
            audio_out_set_format(sbc_sample_rate(sbc), sbc->ch_mode & ESP_A2D_SBC_CIE_CH_MODE_MONO ? 1 : 2);
        }
        break;
    default:
        break;
    }
}

static void a2dp_data_cb(const uint8_t *data, uint32_t len)
{
    audio_out_write(data, len);
}

static void avrc_ct_cb(esp_avrc_ct_cb_event_t event, esp_avrc_ct_cb_param_t *param)
{
    switch (event) {
    case ESP_AVRC_CT_CONNECTION_STATE_EVT:
        s_avrc_up = param->conn_stat.connected;
        if (param->conn_stat.connected) {
            esp_avrc_ct_send_get_rn_capabilities_cmd(next_label());
        } else {
            s_peer_events.bits = 0;
            s_volume_watched = false;
        }
        break;
    case ESP_AVRC_CT_GET_RN_CAPABILITIES_RSP_EVT:
        s_peer_events = param->get_rn_caps_rsp.evt_set;
        watch(ESP_AVRC_RN_TRACK_CHANGE);
        watch(ESP_AVRC_RN_PLAY_STATUS_CHANGE);
        request_track_info();
        break;
    case ESP_AVRC_CT_METADATA_RSP_EVT:
        if (param->meta_rsp.attr_id == ESP_AVRC_MD_ATTR_TITLE) {
            app_event_post_text(APP_EVT_TITLE, param->meta_rsp.attr_text, param->meta_rsp.attr_length);
        } else if (param->meta_rsp.attr_id == ESP_AVRC_MD_ATTR_ARTIST) {
            app_event_post_text(APP_EVT_ARTIST, param->meta_rsp.attr_text, param->meta_rsp.attr_length);
        }
        break;
    case ESP_AVRC_CT_CHANGE_NOTIFY_EVT:
        // A notification fires once, so register again every time
        if (param->change_ntf.event_id == ESP_AVRC_RN_TRACK_CHANGE) {
            request_track_info();
        } else if (param->change_ntf.event_id == ESP_AVRC_RN_PLAY_STATUS_CHANGE) {
            bool playing = param->change_ntf.event_parameter.playback == ESP_AVRC_PLAYBACK_PLAYING;
            app_event_post(&(app_event_t){.id = APP_EVT_PLAYBACK, .flag = playing});
        }
        watch(param->change_ntf.event_id);
        break;
    default:
        break;
    }
}

static void avrc_tg_cb(esp_avrc_tg_cb_event_t event, esp_avrc_tg_cb_param_t *param)
{
    switch (event) {
    case ESP_AVRC_TG_SET_ABSOLUTE_VOLUME_CMD_EVT:
        s_volume = param->set_abs_vol.volume & 0x7F;
        app_event_post(&(app_event_t){.id = APP_EVT_VOLUME, .value = s_volume});
        break;
    case ESP_AVRC_TG_REGISTER_NOTIFICATION_EVT:
        if (param->reg_ntf.event_id == ESP_AVRC_RN_VOLUME_CHANGE) {
            esp_avrc_rn_param_t rn = {.volume = s_volume};
            esp_avrc_tg_send_rn_rsp(ESP_AVRC_RN_VOLUME_CHANGE, ESP_AVRC_RN_RSP_INTERIM, &rn);
            s_volume_watched = true;
        }
        break;
    default:
        break;
    }
}

void bt_audio_init(const char *name, uint8_t volume)
{
    s_volume = volume;

    ESP_ERROR_CHECK(esp_bt_controller_mem_release(ESP_BT_MODE_BLE));
    esp_bt_controller_config_t cfg = BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_bt_controller_init(&cfg));
    ESP_ERROR_CHECK(esp_bt_controller_enable(ESP_BT_MODE_CLASSIC_BT));
    ESP_ERROR_CHECK(esp_bluedroid_init());
    ESP_ERROR_CHECK(esp_bluedroid_enable());

    ESP_ERROR_CHECK(esp_bt_gap_register_callback(gap_cb));
    esp_bt_io_cap_t iocap = ESP_BT_IO_CAP_NONE;
    ESP_ERROR_CHECK(esp_bt_gap_set_security_param(ESP_BT_SP_IOCAP_MODE, &iocap, sizeof(iocap)));
    ESP_ERROR_CHECK(esp_bt_gap_set_device_name(name));
    // Loudspeaker icon on the phone
    esp_bt_cod_t cod = {
        .service = ESP_BT_COD_SRVC_RENDERING | ESP_BT_COD_SRVC_AUDIO,
        .major = ESP_BT_COD_MAJOR_DEV_AV,
        .minor = 5,
    };
    ESP_ERROR_CHECK(esp_bt_gap_set_cod(cod, ESP_BT_INIT_COD));

    // AVRCP has to be up before A2DP
    ESP_ERROR_CHECK(esp_avrc_ct_register_callback(avrc_ct_cb));
    ESP_ERROR_CHECK(esp_avrc_ct_init());
    ESP_ERROR_CHECK(esp_avrc_tg_register_callback(avrc_tg_cb));
    ESP_ERROR_CHECK(esp_avrc_tg_init());
    esp_avrc_rn_evt_cap_mask_t events = {0};
    esp_avrc_rn_evt_bit_mask_operation(ESP_AVRC_BIT_MASK_OP_SET, &events, ESP_AVRC_RN_VOLUME_CHANGE);
    ESP_ERROR_CHECK(esp_avrc_tg_set_rn_evt_cap(&events));

    ESP_ERROR_CHECK(esp_a2d_register_callback(a2dp_cb));
    ESP_ERROR_CHECK(esp_a2d_sink_register_data_callback(a2dp_data_cb));
    ESP_ERROR_CHECK(esp_a2d_sink_init());

    const uint8_t *mac = esp_bt_dev_get_address();
    ESP_LOGI(TAG, "\"%s\" ready, address %02x:%02x:%02x:%02x:%02x:%02x", name, mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

void bt_audio_set_visibility(bool connectable, bool discoverable)
{
    s_pairable = discoverable;
    esp_err_t err = esp_bt_gap_set_scan_mode(connectable ? ESP_BT_CONNECTABLE : ESP_BT_NON_CONNECTABLE,
                                             discoverable ? ESP_BT_GENERAL_DISCOVERABLE : ESP_BT_NON_DISCOVERABLE);
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "scan mode: %s", esp_err_to_name(err));
    }
}

void bt_audio_connect(const uint8_t bda[6])
{
    esp_bd_addr_t addr;
    memcpy(addr, bda, sizeof(addr));
    ESP_LOGI(TAG, "calling the last phone");
    if (esp_a2d_sink_connect(addr) != ESP_OK) {
        app_event_post(&(app_event_t){.id = APP_EVT_LINK_DOWN, .flag = false});
    }
}

void bt_audio_disconnect(const uint8_t bda[6])
{
    esp_bd_addr_t addr;
    memcpy(addr, bda, sizeof(addr));
    esp_a2d_sink_disconnect(addr);
}

void bt_audio_send_key(bt_key_t key)
{
    static const uint8_t CODE[] = {
        [BT_KEY_PLAY] = ESP_AVRC_PT_CMD_PLAY,
        [BT_KEY_PAUSE] = ESP_AVRC_PT_CMD_PAUSE,
        [BT_KEY_NEXT] = ESP_AVRC_PT_CMD_FORWARD,
        [BT_KEY_PREV] = ESP_AVRC_PT_CMD_BACKWARD,
    };
    if (!s_avrc_up) {
        return;
    }
    esp_avrc_ct_send_passthrough_cmd(next_label(), CODE[key], ESP_AVRC_PT_CMD_STATE_PRESSED);
    esp_avrc_ct_send_passthrough_cmd(next_label(), CODE[key], ESP_AVRC_PT_CMD_STATE_RELEASED);
}

void bt_audio_report_volume(uint8_t volume)
{
    s_volume = volume;
    if (atomic_exchange(&s_volume_watched, false)) {
        esp_avrc_rn_param_t rn = {.volume = volume};
        esp_avrc_tg_send_rn_rsp(ESP_AVRC_RN_VOLUME_CHANGE, ESP_AVRC_RN_RSP_CHANGED, &rn);
    }
}
