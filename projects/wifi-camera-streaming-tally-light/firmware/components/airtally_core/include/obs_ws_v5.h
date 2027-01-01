#ifndef AIRTALLY_OBS_WS_V5_H
#define AIRTALLY_OBS_WS_V5_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* OBS WebSocket v5 OpCodes */
#define OBS_OP_HELLO            0
#define OBS_OP_IDENTIFY         1
#define OBS_OP_IDENTIFIED       2
#define OBS_OP_REIDENTIFY       3
#define OBS_OP_EVENT            5
#define OBS_OP_REQUEST          6
#define OBS_OP_REQUEST_RESPONSE 7

/* OBS EventSubscription bitmasks (Scenes=1<<2, Inputs=1<<3, Outputs=1<<6, Ui=1<<10) */
#define OBS_SUB_SCENES          (1u << 2)
#define OBS_SUB_INPUTS          (1u << 3)
#define OBS_SUB_OUTPUTS         (1u << 6)
#define OBS_SUB_UI              (1u << 10)
#define OBS_SUB_AIRTALLY_MASK   (OBS_SUB_SCENES | OBS_SUB_INPUTS | OBS_SUB_OUTPUTS | OBS_SUB_UI)

/* RFC 6455 WebSocket Opcodes */
#define WS_OP_CONT   0x0
#define WS_OP_TEXT   0x1
#define WS_OP_BIN    0x2
#define WS_OP_CLOSE  0x8
#define WS_OP_PING   0x9
#define WS_OP_PONG   0xA

typedef enum {
    OBS_CONN_DISCONNECTED = 0,
    OBS_CONN_WAIT_HELLO,
    OBS_CONN_WAIT_IDENTIFIED,
    OBS_CONN_CONNECTED
} obs_conn_state_t;

typedef struct {
    bool fin;
    uint8_t opcode;
    bool masked;
    const uint8_t *payload;
    size_t payload_len;
    size_t consumed_bytes;
} ws_frame_view_t;

typedef enum {
    WS_DECODE_OK = 0,
    WS_DECODE_INCOMPLETE = 1,
    WS_DECODE_ERR_PROTOCOL = -1
} ws_decode_status_t;

typedef struct {
    char program_scene[96];
    char preview_scene[96];
    bool studio_mode;
    bool streaming;
    bool recording;
    bool mic_muted;
    char muted_input_name[64];
} obs_studio_state_t;

typedef struct {
    obs_conn_state_t state;
    uint32_t rpc_version;
    uint32_t reconnect_attempt;
    uint32_t next_backoff_ms;
    obs_studio_state_t studio;
} obs_ws_client_t;

void obs_ws_client_init(obs_ws_client_t *cli);

/**
 * Compute OBS Studio WebSocket v5 SHA-256 authentication token:
 *   secret = base64(sha256(password + salt))
 *   auth   = base64(sha256(secret + challenge))
 * Returns true on success (out_auth holds 44-char base64 + NUL).
 */
bool obs_ws_v5_compute_auth(
    const char *password,
    const char *salt,
    const char *challenge,
    char *out_auth,
    size_t out_cap
);

/**
 * Parse an incoming OBS WebSocket v5 JSON text message.
 * When Op 0 (Hello) arrives, writes the Op 1 (Identify) JSON into out_reply (if provided).
 * Returns parsed opcode (>=0) or -1 on malformed JSON.
 */
int obs_ws_v5_handle_message(
    obs_ws_client_t *cli,
    const char *json,
    size_t json_len,
    const char *password,
    char *out_reply,
    size_t out_reply_cap
);

/**
 * Exponential backoff reconnect scheduler: 1s -> 2s -> 4s -> 8s -> 16s -> 30s max.
 */
uint32_t obs_ws_next_reconnect_ms(obs_ws_client_t *cli);
void obs_ws_on_connected(obs_ws_client_t *cli);
void obs_ws_on_disconnected(obs_ws_client_t *cli);

/**
 * Encode an RFC 6455 client-to-server masked frame.
 * Returns total encoded frame byte length, or 0 on buffer overflow.
 */
size_t ws_frame_encode_masked(
    uint8_t opcode,
    bool fin,
    const uint8_t *payload,
    size_t payload_len,
    const uint8_t mask_key[4],
    uint8_t *out_buf,
    size_t out_cap
);

/**
 * Decode one RFC 6455 frame from a streaming receive buffer.
 * Note: For masked frames, caller may unmask in-place via ws_frame_unmask_inplace().
 */
ws_decode_status_t ws_frame_decode(
    const uint8_t *buf,
    size_t buf_len,
    ws_frame_view_t *out_view
);

#ifdef __cplusplus
}
#endif

#endif /* AIRTALLY_OBS_WS_V5_H */
