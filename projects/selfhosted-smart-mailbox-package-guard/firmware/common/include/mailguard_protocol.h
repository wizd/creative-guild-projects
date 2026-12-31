#ifndef MAILGUARD_PROTOCOL_H
#define MAILGUARD_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define MG_PROTO_MAGIC_0 'M'
#define MG_PROTO_MAGIC_1 'G'
#define MG_PROTO_VERSION 1u
#define MG_FRAME_SIZE 32u

#define MG_FLAG_PARCEL_PRESENT (1u << 0)
#define MG_FLAG_REED_OPEN      (1u << 1)
#define MG_FLAG_LOW_BATTERY    (1u << 2)
#define MG_FLAG_SENSOR_FAULT   (1u << 3)

typedef enum {
    MG_EVT_HEARTBEAT = 0,
    MG_EVT_DELIVERY = 1,
    MG_EVT_PICKUP = 2,
    MG_EVT_DOOR_OPEN = 3,
    MG_EVT_LOW_BATTERY = 4,
    MG_EVT_RESET = 5,
    MG_EVT_SENSOR_FAULT = 6,
} mg_event_type_t;

typedef struct {
    uint8_t version;
    mg_event_type_t event_type;
    uint8_t flags;
    uint32_t seq;
    uint32_t device_hash;
    uint16_t battery_mv;
    uint8_t battery_pct;
    uint16_t distance_mm;
    uint16_t baseline_mm;
    int8_t rssi_dbm;
    int8_t temp_c;
} mg_telemetry_t;

typedef struct {
    uint32_t last_seq;
    bool initialized;
} mg_replay_guard_t;

uint16_t mg_crc16_ccitt(const uint8_t *data, size_t len);
uint32_t mg_fnv1a_32(const char *str);
const char *mg_event_type_str(mg_event_type_t evt);

bool mg_protocol_pack(const mg_telemetry_t *msg, uint8_t out_buf[MG_FRAME_SIZE]);
bool mg_protocol_unpack(const uint8_t in_buf[MG_FRAME_SIZE], mg_telemetry_t *out_msg);
bool mg_replay_accept(mg_replay_guard_t *guard, uint32_t seq);

int mg_protocol_format_json(
    const char *device_id,
    const char *source,
    const mg_telemetry_t *msg,
    char *out_json,
    size_t out_cap
);

#ifdef __cplusplus
}
#endif

#endif /* MAILGUARD_PROTOCOL_H */
