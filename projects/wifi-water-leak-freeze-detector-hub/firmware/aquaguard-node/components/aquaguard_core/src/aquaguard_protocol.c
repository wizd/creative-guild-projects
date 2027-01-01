#include "aquaguard_protocol.h"
#include "aquaguard_fsm.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---- Minimal standalone RFC 6234 SHA-256 + RFC 2104 HMAC-SHA256 ---- */
typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t  data[64];
    size_t   datalen;
} ag_sha256_ctx_t;

static const uint32_t K256[64] = {
    0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U, 0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
    0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U, 0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
    0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU, 0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
    0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U, 0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
    0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U, 0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
    0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U, 0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
    0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U, 0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
    0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U, 0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
};

static inline uint32_t rotr32(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32U - n));
}

static void sha256_transform(ag_sha256_ctx_t *ctx, const uint8_t data[64]) {
    uint32_t m[64];
    for (int i = 0; i < 16; ++i) {
        m[i] = ((uint32_t)data[i * 4] << 24) |
               ((uint32_t)data[i * 4 + 1] << 16) |
               ((uint32_t)data[i * 4 + 2] << 8) |
               ((uint32_t)data[i * 4 + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        uint32_t s0 = rotr32(m[i - 15], 7) ^ rotr32(m[i - 15], 18) ^ (m[i - 15] >> 3);
        uint32_t s1 = rotr32(m[i - 2], 17) ^ rotr32(m[i - 2], 19) ^ (m[i - 2] >> 10);
        m[i] = m[i - 16] + s0 + m[i - 7] + s1;
    }

    uint32_t a = ctx->state[0], b = ctx->state[1], c = ctx->state[2], d = ctx->state[3];
    uint32_t e = ctx->state[4], f = ctx->state[5], g = ctx->state[6], h = ctx->state[7];

    for (int i = 0; i < 64; ++i) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t temp1 = h + S1 + ch + K256[i] + m[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temp2 = S0 + maj;

        h = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
    }

    ctx->state[0] += a; ctx->state[1] += b; ctx->state[2] += c; ctx->state[3] += d;
    ctx->state[4] += e; ctx->state[5] += f; ctx->state[6] += g; ctx->state[7] += h;
}

static void sha256_init(ag_sha256_ctx_t *ctx) {
    ctx->datalen = 0;
    ctx->bitlen = 0;
    ctx->state[0] = 0x6a09e667U; ctx->state[1] = 0xbb67ae85U;
    ctx->state[2] = 0x3c6ef372U; ctx->state[3] = 0xa54ff53aU;
    ctx->state[4] = 0x510e527fU; ctx->state[5] = 0x9b05688cU;
    ctx->state[6] = 0x1f83d9abU; ctx->state[7] = 0x5be0cd19U;
}

static void sha256_update(ag_sha256_ctx_t *ctx, const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; ++i) {
        ctx->data[ctx->datalen++] = data[i];
        if (ctx->datalen == 64U) {
            sha256_transform(ctx, ctx->data);
            ctx->bitlen += 512ULL;
            ctx->datalen = 0;
        }
    }
}

static void sha256_final(ag_sha256_ctx_t *ctx, uint8_t hash[32]) {
    size_t i = ctx->datalen;
    ctx->bitlen += (uint64_t)ctx->datalen * 8ULL;
    ctx->data[i++] = 0x80U;
    if (i > 56U) {
        while (i < 64U) {
            ctx->data[i++] = 0x00U;
        }
        sha256_transform(ctx, ctx->data);
        i = 0;
    }
    while (i < 56U) {
        ctx->data[i++] = 0x00U;
    }
    for (int j = 7; j >= 0; --j) {
        ctx->data[56 + (7 - j)] = (uint8_t)((ctx->bitlen >> (j * 8)) & 0xFFU);
    }
    sha256_transform(ctx, ctx->data);
    for (int j = 0; j < 8; ++j) {
        hash[j * 4]     = (uint8_t)((ctx->state[j] >> 24) & 0xFFU);
        hash[j * 4 + 1] = (uint8_t)((ctx->state[j] >> 16) & 0xFFU);
        hash[j * 4 + 2] = (uint8_t)((ctx->state[j] >> 8) & 0xFFU);
        hash[j * 4 + 3] = (uint8_t)(ctx->state[j] & 0xFFU);
    }
}

void ag_hmac_sha256_hex(
    const uint8_t *key,
    size_t key_len,
    const uint8_t *msg,
    size_t msg_len,
    char hex_out[65]
) {
    uint8_t k_block[64];
    memset(k_block, 0, sizeof(k_block));
    if (key_len > 64U) {
        ag_sha256_ctx_t kc;
        sha256_init(&kc);
        sha256_update(&kc, key, key_len);
        sha256_final(&kc, k_block);
    } else if (key && key_len > 0U) {
        memcpy(k_block, key, key_len);
    }

    uint8_t o_pad[64], i_pad[64];
    for (size_t i = 0; i < 64U; ++i) {
        o_pad[i] = k_block[i] ^ 0x5cU;
        i_pad[i] = k_block[i] ^ 0x36U;
    }

    uint8_t inner_hash[32], outer_hash[32];
    ag_sha256_ctx_t ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, i_pad, 64U);
    if (msg && msg_len > 0U) {
        sha256_update(&ctx, msg, msg_len);
    }
    sha256_final(&ctx, inner_hash);

    sha256_init(&ctx);
    sha256_update(&ctx, o_pad, 64U);
    sha256_update(&ctx, inner_hash, 32U);
    sha256_final(&ctx, outer_hash);

    static const char HEX[] = "0123456789abcdef";
    for (size_t i = 0; i < 32U; ++i) {
        hex_out[i * 2]     = HEX[(outer_hash[i] >> 4) & 0x0FU];
        hex_out[i * 2 + 1] = HEX[outer_hash[i] & 0x0FU];
    }
    hex_out[64] = '\0';
}

int ag_protocol_encode_telemetry(
    char *buf,
    size_t buf_len,
    const char *device_id,
    const char *fw_version,
    const ag_sensor_sample_t *sample,
    const ag_fsm_output_t *out,
    uint32_t seq
) {
    if (!buf || buf_len == 0U || !device_id || !fw_version || !sample || !out) {
        return -1;
    }
    double temp_c = (double)sample->temp_mc / 1000.0;
    double hum_pct = (double)sample->humidity_mrh / 1000.0;
    bool leak_detected = (out->leak_source != AG_LEAK_NONE);

    int written = snprintf(
        buf,
        buf_len,
        "{\"device_id\":\"%s\",\"fw_version\":\"%s\",\"seq\":%u,"
        "\"event_type\":\"%s\",\"wake_reason\":\"%s\",\"wake_latency_ms\":%u,"
        "\"leak_detected\":%s,\"leak_source\":\"%s\","
        "\"temp_c\":%.2f,\"humidity_pct\":%.1f,"
        "\"battery_mv\":%u,\"battery_pct\":%u,\"rssi_dbm\":%d,\"muted\":%s}",
        device_id,
        fw_version,
        seq,
        out->event_type ? out->event_type : "heartbeat",
        ag_wake_reason_str(sample->wake_reason),
        sample->wake_latency_ms,
        leak_detected ? "true" : "false",
        ag_leak_source_str(out->leak_source),
        temp_c,
        hum_pct,
        sample->battery_mv,
        out->battery_pct,
        (int)sample->rssi_dbm,
        out->remote_muted ? "true" : "false"
    );

    if (written < 0 || (size_t)written >= buf_len) {
        return -1;
    }
    return written;
}

bool ag_protocol_parse_reply(const char *json_body, ag_server_reply_t *reply) {
    if (!json_body || !reply) {
        return false;
    }
    reply->ok = (strstr(json_body, "\"ok\":true") != NULL || strstr(json_body, "\"ok\": true") != NULL);
    reply->mute_active = (strstr(json_body, "\"mute_active\":true") != NULL || strstr(json_body, "\"mute_active\": true") != NULL);
    reply->freeze_threshold_mc = AQUAGUARD_DEFAULT_FREEZE_TRIG_MC;

    const char *ft = strstr(json_body, "\"freeze_threshold_c\"");
    if (ft) {
        const char *colon = strchr(ft, ':');
        if (colon) {
            char *endp = NULL;
            double val = strtod(colon + 1, &endp);
            if (endp != colon + 1) {
                reply->freeze_threshold_mc = (int32_t)(val * 1000.0);
            }
        }
    }
    return reply->ok;
}
