#ifndef WEB_API_H
#define WEB_API_H

#include <stdbool.h>
#include <stddef.h>
#include "feeder_types.h"
#include "wifi_ntp.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Returns heap-allocated JSON strings (caller must free()). */
char *web_api_build_status_json(const net_status_t *net,
                                const ir_status_t *ir,
                                const servo_status_t *servo,
                                const feed_stats_t *stats,
                                const next_schedule_info_t *next,
                                const feeder_settings_t *cfg);

char *web_api_build_schedules_json(const feed_schedule_t *list, size_t count);
char *web_api_build_logs_json(const feed_log_entry_t *list, size_t count, const feed_stats_t *stats);
char *web_api_build_settings_json(const feeder_settings_t *cfg);
char *web_api_build_feed_result_json(feed_result_t res, const feed_log_entry_t *entry);
char *web_api_build_wifi_scan_json(const wifi_ap_info_t *aps, size_t count);

/* Request payload parsers (return true on valid JSON & fields). */
bool web_api_parse_feed_req(const char *json, uint8_t *out_portions, feed_source_t *out_source);
bool web_api_parse_schedule_req(const char *json, feed_schedule_t *out_sched);
bool web_api_parse_settings_req(const char *json, const feeder_settings_t *current, feeder_settings_t *out_cfg);
bool web_api_parse_servo_test_req(const char *json, const feeder_settings_t *cfg, uint16_t *out_angle);
bool web_api_parse_wifi_connect_req(const char *json, char *ssid_out, size_t ssid_cap,
                                    char *pass_out, size_t pass_cap);

/* Constant-time API token check (returns true if token not configured or matches). */
bool web_api_check_token(const char *configured_token, const char *provided_token);

#ifdef __cplusplus
}
#endif

#endif /* WEB_API_H */
