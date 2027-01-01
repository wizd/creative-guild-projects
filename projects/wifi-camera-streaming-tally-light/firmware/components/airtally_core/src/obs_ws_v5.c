#include "obs_ws_v5.h"
#include "sha256.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void obs_ws_client_init(obs_ws_client_t *cli) {
    if (!cli) return;
    memset(cli, 0, sizeof(*cli));
    cli->state = OBS_CONN_DISCONNECTED;
    cli->rpc_version = 1;
    cli->next_backoff_ms = 1000u;
}

bool obs_ws_v5_compute_auth(
    const char *password,
    const char *salt,
    const char *challenge,
    char *out_auth,
    size_t out_cap
) {
    if (!password || !salt || !challenge || !out_auth || out_cap < 45) {
        return false;
    }
    uint8_t digest1[AIRTALLY_SHA256_DIGEST_LEN];
    airtally_sha256_ctx_t ctx;
    airtally_sha256_init(&ctx);
    airtally_sha256_update(&ctx, (const uint8_t *)password, strlen(password));
    airtally_sha256_update(&ctx, (const uint8_t *)salt, strlen(salt));
    airtally_sha256_final(&ctx, digest1);

    char secret_b64[64];
    size_t secret_len = airtally_base64_encode(digest1, sizeof(digest1), secret_b64, sizeof(secret_b64));
    if (secret_len == 0) {
        return false;
    }

    uint8_t digest2[AIRTALLY_SHA256_DIGEST_LEN];
    airtally_sha256_init(&ctx);
    airtally_sha256_update(&ctx, (const uint8_t *)secret_b64, secret_len);
    airtally_sha256_update(&ctx, (const uint8_t *)challenge, strlen(challenge));
    airtally_sha256_final(&ctx, digest2);

    return airtally_base64_encode(digest2, sizeof(digest2), out_auth, out_cap) > 0;
}

/* Lightweight bounded JSON field helpers for embedded zero-heap parsing */
static const char *find_json_key_value(const char *json, size_t len, const char *key) {
    size_t klen = strlen(key);
    if (!json || klen == 0 || len < klen + 3) return NULL;

    for (size_t i = 0; i + klen + 2 < len; ++i) {
        if (json[i] == '"' && memcmp(json + i + 1, key, klen) == 0 && json[i + 1 + klen] == '"') {
            size_t j = i + 2 + klen;
            while (j < len && isspace((unsigned char)json[j])) ++j;
            if (j < len && json[j] == ':') {
                ++j;
                while (j < len && isspace((unsigned char)json[j])) ++j;
                if (j < len) return json + j;
            }
        }
    }
    return NULL;
}

static bool json_get_int(const char *json, size_t len, const char *key, int *out_val) {
    const char *p = find_json_key_value(json, len, key);
    if (!p) return false;
    const char *end = json + len;
    if (p >= end || (!isdigit((unsigned char)*p) && *p != '-')) return false;
    char buf[24];
    size_t n = 0;
    while (p + n < end && n < sizeof(buf) - 1 && (isdigit((unsigned char)p[n]) || (n == 0 && p[n] == '-'))) {
        buf[n] = p[n];
        ++n;
    }
    buf[n] = '\0';
    *out_val = (int)strtol(buf, NULL, 10);
    return n > 0;
}

static bool json_get_bool(const char *json, size_t len, const char *key, bool *out_val) {
    const char *p = find_json_key_value(json, len, key);
    if (!p) return false;
    size_t rem = (size_t)((json + len) - p);
    if (rem >= 4 && memcmp(p, "true", 4) == 0) {
        *out_val = true;
        return true;
    }
    if (rem >= 5 && memcmp(p, "false", 5) == 0) {
        *out_val = false;
        return true;
    }
    return false;
}

static bool json_get_string(const char *json, size_t len, const char *key, char *out, size_t out_cap) {
    const char *p = find_json_key_value(json, len, key);
    if (!p || !out || out_cap == 0) return false;
    const char *end = json + len;
    if (p >= end || *p != '"') return false;
    ++p;
    size_t o = 0;
    while (p < end && *p != '"') {
        if (*p == '\\' && p + 1 < end) {
            ++p;
        }
        if (o + 1 < out_cap) {
            out[o++] = *p;
        }
        ++p;
    }
    if (p >= end || *p != '"') return false;
    out[o] = '\0';
    return true;
}

int obs_ws_v5_handle_message(
    obs_ws_client_t *cli,
    const char *json,
    size_t json_len,
    const char *password,
    char *out_reply,
    size_t out_reply_cap
) {
    if (!cli || !json || json_len == 0) return -1;
    if (out_reply && out_reply_cap > 0) out_reply[0] = '\0';

    int op = -1;
    if (!json_get_int(json, json_len, "op", &op)) {
        return -1;
    }

    if (op == OBS_OP_HELLO) {
        int rpc_ver = 1;
        json_get_int(json, json_len, "rpcVersion", &rpc_ver);
        cli->rpc_version = (uint32_t)(rpc_ver > 0 ? rpc_ver : 1);
        cli->state = OBS_CONN_WAIT_IDENTIFIED;

        char challenge[128] = {0};
        char salt[128] = {0};
        bool needs_auth = json_get_string(json, json_len, "challenge", challenge, sizeof(challenge))
                       && json_get_string(json, json_len, "salt", salt, sizeof(salt));

        if (out_reply && out_reply_cap > 0) {
            if (needs_auth) {
                char auth_token[64] = {0};
                const char *pw = password ? password : "";
                if (!obs_ws_v5_compute_auth(pw, salt, challenge, auth_token, sizeof(auth_token))) {
                    return -1;
                }
                snprintf(
                    out_reply, out_reply_cap,
                    "{\"op\":1,\"d\":{\"rpcVersion\":%u,\"authentication\":\"%s\",\"eventSubscriptions\":%u}}",
                    cli->rpc_version, auth_token, OBS_SUB_AIRTALLY_MASK
                );
            } else {
                snprintf(
                    out_reply, out_reply_cap,
                    "{\"op\":1,\"d\":{\"rpcVersion\":%u,\"eventSubscriptions\":%u}}",
                    cli->rpc_version, OBS_SUB_AIRTALLY_MASK
                );
            }
        }
        return op;
    }

    if (op == OBS_OP_IDENTIFIED) {
        obs_ws_on_connected(cli);
        return op;
    }

    if (op == OBS_OP_EVENT) {
        char event_type[64] = {0};
        if (!json_get_string(json, json_len, "eventType", event_type, sizeof(event_type))) {
            return op;
        }
        if (strcmp(event_type, "CurrentProgramSceneChanged") == 0) {
            json_get_string(json, json_len, "sceneName", cli->studio.program_scene, sizeof(cli->studio.program_scene));
        } else if (strcmp(event_type, "CurrentPreviewSceneChanged") == 0) {
            json_get_string(json, json_len, "sceneName", cli->studio.preview_scene, sizeof(cli->studio.preview_scene));
        } else if (strcmp(event_type, "StudioModeStateChanged") == 0) {
            bool enabled = false;
            if (json_get_bool(json, json_len, "studioModeEnabled", &enabled)) {
                cli->studio.studio_mode = enabled;
                if (!enabled) cli->studio.preview_scene[0] = '\0';
            }
        } else if (strcmp(event_type, "StreamStateChanged") == 0) {
            bool active = false;
            if (json_get_bool(json, json_len, "outputActive", &active)) {
                cli->studio.streaming = active;
            }
        } else if (strcmp(event_type, "RecordStateChanged") == 0) {
            bool active = false;
            if (json_get_bool(json, json_len, "outputActive", &active)) {
                cli->studio.recording = active;
            }
        } else if (strcmp(event_type, "InputMuteStateChanged") == 0) {
            bool muted = false;
            if (json_get_bool(json, json_len, "inputMuted", &muted)) {
                cli->studio.mic_muted = muted;
                json_get_string(json, json_len, "inputName", cli->studio.muted_input_name, sizeof(cli->studio.muted_input_name));
            }
        }
        return op;
    }

    if (op == OBS_OP_REQUEST_RESPONSE) {
        char req_type[64] = {0};
        if (json_get_string(json, json_len, "requestType", req_type, sizeof(req_type))) {
            if (strcmp(req_type, "GetSceneList") == 0) {
                json_get_string(json, json_len, "currentProgramSceneName", cli->studio.program_scene, sizeof(cli->studio.program_scene));
                json_get_string(json, json_len, "currentPreviewSceneName", cli->studio.preview_scene, sizeof(cli->studio.preview_scene));
            } else if (strcmp(req_type, "GetStreamStatus") == 0) {
                json_get_bool(json, json_len, "outputActive", &cli->studio.streaming);
            } else if (strcmp(req_type, "GetRecordStatus") == 0) {
                json_get_bool(json, json_len, "outputActive", &cli->studio.recording);
            }
        }
        return op;
    }

    return op;
}

uint32_t obs_ws_next_reconnect_ms(obs_ws_client_t *cli) {
    if (!cli) return 1000u;
    uint32_t delay = cli->next_backoff_ms ? cli->next_backoff_ms : 1000u;
    cli->reconnect_attempt++;
    uint32_t doubled = delay * 2u;
    cli->next_backoff_ms = doubled > 30000u ? 30000u : doubled;
    return delay;
}

void obs_ws_on_connected(obs_ws_client_t *cli) {
    if (!cli) return;
    cli->state = OBS_CONN_CONNECTED;
    cli->reconnect_attempt = 0;
    cli->next_backoff_ms = 1000u;
}

void obs_ws_on_disconnected(obs_ws_client_t *cli) {
    if (!cli) return;
    cli->state = OBS_CONN_DISCONNECTED;
}

size_t ws_frame_encode_masked(
    uint8_t opcode,
    bool fin,
    const uint8_t *payload,
    size_t payload_len,
    const uint8_t mask_key[4],
    uint8_t *out_buf,
    size_t out_cap
) {
    if (!out_buf || !mask_key || (payload_len > 0 && !payload)) return 0;

    size_t hdr_len = 2u + 4u;
    if (payload_len >= 126u && payload_len <= 65535u) {
        hdr_len += 2u;
    } else if (payload_len > 65535u) {
        hdr_len += 8u;
    }

    if (out_cap < hdr_len + payload_len) return 0;

    size_t pos = 0;
    out_buf[pos++] = (uint8_t)((fin ? 0x80u : 0x00u) | (opcode & 0x0Fu));
    if (payload_len < 126u) {
        out_buf[pos++] = (uint8_t)(0x80u | payload_len);
    } else if (payload_len <= 65535u) {
        out_buf[pos++] = (uint8_t)(0x80u | 126u);
        out_buf[pos++] = (uint8_t)((payload_len >> 8) & 0xFFu);
        out_buf[pos++] = (uint8_t)(payload_len & 0xFFu);
    } else {
        out_buf[pos++] = (uint8_t)(0x80u | 127u);
        uint64_t len64 = (uint64_t)payload_len;
        for (int i = 7; i >= 0; --i) {
            out_buf[pos++] = (uint8_t)((len64 >> (i * 8)) & 0xFFu);
        }
    }

    memcpy(out_buf + pos, mask_key, 4u);
    pos += 4u;

    for (size_t i = 0; i < payload_len; ++i) {
        out_buf[pos + i] = payload[i] ^ mask_key[i & 3u];
    }
    return pos + payload_len;
}

ws_decode_status_t ws_frame_decode(
    const uint8_t *buf,
    size_t buf_len,
    ws_frame_view_t *out_view
) {
    if (!buf || !out_view) return WS_DECODE_ERR_PROTOCOL;
    if (buf_len < 2u) return WS_DECODE_INCOMPLETE;

    uint8_t b0 = buf[0];
    uint8_t b1 = buf[1];
    /* RSV1/2/3 must be zero when no extensions are negotiated */
    if ((b0 & 0x70u) != 0) return WS_DECODE_ERR_PROTOCOL;

    bool fin = (b0 & 0x80u) != 0;
    uint8_t opcode = b0 & 0x0Fu;
    bool masked = (b1 & 0x80u) != 0;
    uint64_t plen = b1 & 0x7Fu;

    /* Control frames (0x8..0xF) must not be fragmented and payload <= 125 */
    if ((opcode & 0x08u) != 0 && (!fin || plen > 125u)) {
        return WS_DECODE_ERR_PROTOCOL;
    }

    size_t pos = 2u;
    if (plen == 126u) {
        if (buf_len < pos + 2u) return WS_DECODE_INCOMPLETE;
        plen = ((uint64_t)buf[pos] << 8) | (uint64_t)buf[pos + 1];
        pos += 2u;
    } else if (plen == 127u) {
        if (buf_len < pos + 8u) return WS_DECODE_INCOMPLETE;
        if ((buf[pos] & 0x80u) != 0) return WS_DECODE_ERR_PROTOCOL; /* MSB must be 0 per RFC 6455 */
        plen = 0;
        for (int i = 0; i < 8; ++i) {
            plen = (plen << 8) | (uint64_t)buf[pos + (size_t)i];
        }
        pos += 8u;
    }

    if (masked) {
        if (buf_len < pos + 4u) return WS_DECODE_INCOMPLETE;
        pos += 4u;
    }

    if (plen > buf_len - pos) {
        return WS_DECODE_INCOMPLETE;
    }

    out_view->fin = fin;
    out_view->opcode = opcode;
    out_view->masked = masked;
    out_view->payload = buf + pos;
    out_view->payload_len = (size_t)plen;
    out_view->consumed_bytes = pos + (size_t)plen;
    return WS_DECODE_OK;
}
