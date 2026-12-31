/**
 * @file web_panel.h
 * @brief Embedded ESP-IDF HTTP + WebSocket Control Panel Server.
 */
#ifndef R150_WEB_PANEL_H
#define R150_WEB_PANEL_H

#include <stddef.h>
#include "remote_ctrl.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*web_cmd_callback_t)(const remote_cmd_t *cmd);
typedef size_t (*web_status_json_cb_t)(char *buf, size_t max_len);

int web_panel_start(web_cmd_callback_t on_cmd, web_status_json_cb_t get_status_json);
void web_panel_broadcast_ws(const char *json_str, size_t len);
void web_panel_stop(void);

#ifdef __cplusplus
}
#endif

#endif /* R150_WEB_PANEL_H */
