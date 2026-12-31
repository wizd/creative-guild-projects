#include "mailguard_protocol.h"

#include <stdio.h>
#include <string.h>

static void write_u16_le(uint8_t *p, uint16_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
}

static void write_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static uint16_t read_u16_le(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}

static uint32_t read_u32_le(const uint8_t *p) {
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint16_t mg_crc16_ccitt(const uint8_t *data, size_t len) {
    uint16_t crc = 0xFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= (uint16_t)data[i] << 8;
        for (int bit = 0; bit < 8; ++bit) {
            if (crc & 0x8000u) {
                crc = (uint16_t)((crc << 1) ^ 0x1021u);
            } else {
                crc <<= 1;
            }
        }
    }
    return crc;
}

uint32_t mg_fnv1a_32(const char *str) {
    uint32_t h = 2166136261u;
    if (!str) return h;
    for (const unsigned char *p = (const unsigned char *)str; *p; ++p) {
        h ^= (uint32_t)(*p);
        h *= 16777619u;
    }
    return h;
}

const char *mg_event_type_str(mg_event_type_t evt) {
    switch (evt) {
        case MG_EVT_HEARTBEAT: return "HEARTBEAT";
        case MG_EVT_DELIVERY: return "DELIVERY";
        case MG_EVT_PICKUP: return "PICKUP";
        case MG_EVT_DOOR_OPEN: return "DOOR_OPEN";
        case MG_EVT_LOW_BATTERY: return "LOW_BATTERY";
        case MG_EVT_RESET: return "RESET";
        case MG_EVT_SENSOR_FAULT: return "SENSOR_FAULT";
        default: return "HEARTBEAT";
    }
}

bool mg_protocol_pack(const mg_telemetry_t *msg, uint8_t out_buf[MG_FRAME_SIZE]) {
    if (!msg || !out_buf) return false;
    memset(out_buf, 0, MG_FRAME_SIZE);
    out_buf[0] = (uint8_t)MG_PROTO_MAGIC_0;
    out_buf[1] = (uint8_t)MG_PROTO_MAGIC_1;
    out_buf[2] = msg->version ? msg->version : MG_PROTO_VERSION;
    out_buf[3] = (uint8_t)msg->event_type;
    out_buf[4] = msg->flags;
    out_buf[5] = msg->battery_pct;
    write_u32_le(&out_buf[6], msg->seq);
    write_u32_le(&out_buf[10], msg->device_hash);
    write_u16_le(&out_buf[14], msg->battery_mv);
    write_u16_le(&out_buf[16], msg->distance_mm);
    write_u16_le(&out_buf[18], msg->baseline_mm);
    out_buf[20] = (uint8_t)msg->rssi_dbm;
    out_buf[21] = (uint8_t)msg->temp_c;
    uint16_t crc = mg_crc16_ccitt(out_buf, MG_FRAME_SIZE - 2u);
    write_u16_le(&out_buf[MG_FRAME_SIZE - 2u], crc);
    return true;
}

bool mg_protocol_unpack(const uint8_t in_buf[MG_FRAME_SIZE], mg_telemetry_t *out_msg) {
    if (!in_buf || !out_msg) return false;
    if (in_buf[0] != (uint8_t)MG_PROTO_MAGIC_0 || in_buf[1] != (uint8_t)MG_PROTO_MAGIC_1) {
        return false;
    }
    if (in_buf[2] != MG_PROTO_VERSION) {
        return false;
    }
    uint16_t expected_crc = mg_crc16_ccitt(in_buf, MG_FRAME_SIZE - 2u);
    uint16_t actual_crc = read_u16_le(&in_buf[MG_FRAME_SIZE - 2u]);
    if (expected_crc != actual_crc) {
        return false;
    }
    if (in_buf[3] > (uint8_t)MG_EVT_SENSOR_FAULT) {
        return false;
    }
    out_msg->version = in_buf[2];
    out_msg->event_type = (mg_event_type_t)in_buf[3];
    out_msg->flags = in_buf[4];
    out_msg->battery_pct = in_buf[5];
    out_msg->seq = read_u32_le(&in_buf[6]);
    out_msg->device_hash = read_u32_le(&in_buf[10]);
    out_msg->battery_mv = read_u16_le(&in_buf[14]);
    out_msg->distance_mm = read_u16_le(&in_buf[16]);
    out_msg->baseline_mm = read_u16_le(&in_buf[18]);
    out_msg->rssi_dbm = (int8_t)in_buf[20];
    out_msg->temp_c = (int8_t)in_buf[21];
    return true;
}

bool mg_replay_accept(mg_replay_guard_t *guard, uint32_t seq) {
    if (!guard) return false;
    if (!guard->initialized) {
        guard->last_seq = seq;
        guard->initialized = true;
        return true;
    }
    /* Signed delta handles 32-bit wrap while rejecting duplicates and stale replays */
    int32_t diff = (int32_t)(seq - guard->last_seq);
    if (diff <= 0) {
        return false;
    }
    guard->last_seq = seq;
    return true;
}

int mg_protocol_format_json(
    const char *device_id,
    const char *source,
    const mg_telemetry_t *msg,
    char *out_json,
    size_t out_cap
) {
    if (!device_id || !source || !msg || !out_json || out_cap == 0) return -1;
    int n = snprintf(
        out_json,
        out_cap,
        "{\"device_id\":\"%s\",\"event_type\":\"%s\",\"seq\":%u,"
        "\"distance_mm\":%u,\"baseline_mm\":%u,\"reed_open\":%s,"
        "\"parcel_present\":%s,\"battery_mv\":%u,\"battery_pct\":%u,"
        "\"rssi\":%d,\"source\":\"%s\"}",
        device_id,
        mg_event_type_str(msg->event_type),
        (unsigned)msg->seq,
        (unsigned)msg->distance_mm,
        (unsigned)msg->baseline_mm,
        (msg->flags & MG_FLAG_REED_OPEN) ? "true" : "false",
        (msg->flags & MG_FLAG_PARCEL_PRESENT) ? "true" : "false",
        (unsigned)msg->battery_mv,
        (unsigned)msg->battery_pct,
        (int)msg->rssi_dbm,
        source
    );
    if (n < 0 || (size_t)n >= out_cap) return -1;
    return n;
}
