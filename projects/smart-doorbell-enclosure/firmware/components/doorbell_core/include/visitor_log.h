#ifndef VISITOR_LOG_H
#define VISITOR_LOG_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define VISITOR_ID_MAX_LEN       32
#define VISITOR_FILENAME_MAX_LEN 64
#define VISITOR_NOTE_MAX_LEN     96

typedef enum {
    VISITOR_EVT_BUTTON = 0,
    VISITOR_EVT_PIR    = 1,
    VISITOR_EVT_MANUAL = 2,
} visitor_event_type_t;

typedef struct {
    char                 id[VISITOR_ID_MAX_LEN];
    visitor_event_type_t type;
    uint64_t             timestamp_s;    /* Unix epoch seconds (or uptime if NTP unsynced) */
    uint32_t             image_bytes;    /* JPEG byte length */
    char                 filename[VISITOR_FILENAME_MAX_LEN];
    bool                 notified;       /* Whether push notification succeeded */
    char                 note[VISITOR_NOTE_MAX_LEN];
} visitor_record_t;

const char *visitor_event_type_str(visitor_event_type_t type);
bool visitor_event_type_from_str(const char *str, visitor_event_type_t *out);

/**
 * Build deterministic event ID and safe filename (no path traversal).
 * Example: id="1735603200_0001", filename="evt_1735603200_0001.jpg"
 */
bool visitor_make_id(uint64_t timestamp_s, uint32_t seq, char *id_out, size_t id_cap,
                     char *file_out, size_t file_cap);

/** Validate that an event ID contains only [A-Za-z0-9_-] to prevent path traversal. */
bool visitor_id_is_safe(const char *id);

/** Escape UTF-8 string into JSON string body (without surrounding quotes). Returns chars needed or -1 on error. */
int visitor_json_escape(const char *src, char *dst, size_t dst_cap);

/** Serialize a visitor_record_t to a single-line JSON object (JSONL compatible). Returns bytes written or -1. */
int visitor_record_to_json(const visitor_record_t *rec, char *out, size_t out_cap);

/** Parse a single-line JSON object back into visitor_record_t. Returns true on success. */
bool visitor_record_from_json(const char *json_line, visitor_record_t *out);

/**
 * Ring-buffer FIFO eviction planner.
 * Given an ordered array of records (oldest first) and storage limits, returns how many
 * oldest records must be evicted before inserting a new image of `incoming_bytes`.
 */
size_t visitor_plan_eviction(const visitor_record_t *records,
                             size_t count,
                             size_t max_records,
                             uint64_t max_total_bytes,
                             uint32_t incoming_bytes);

#ifdef __cplusplus
}
#endif

#endif /* VISITOR_LOG_H */
