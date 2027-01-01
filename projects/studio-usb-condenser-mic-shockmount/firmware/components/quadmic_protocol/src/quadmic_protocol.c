/*
 * QuadMic USB — Zero-Heap USB CDC JSON Control Protocol
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#include "quadmic_protocol.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void quadmic_ui_init_defaults(quadmic_device_ui_t *ui) {
    if (!ui) return;
    /* Default Mint-Cyan live ring (#5ef2c8), Red muted, 75% brightness */
    ui->rgb_r           = 0x5E;
    ui->rgb_g           = 0xF2;
    ui->rgb_b           = 0xC8;
    ui->brightness_pct  = 75U;
    ui->mute_led_mode   = QUADMIC_MUTE_LED_RED;
    ui->monitor_mix_pct = 50U;
    ui->hp_volume_pct   = 65U;
}

static bool extract_number(const char *json, const char *key, float *out_val) {
    char pat[48];
    int n = snprintf(pat, sizeof(pat), "\"%s\":", key);
    if (n <= 0 || (size_t)n >= sizeof(pat)) return false;
    const char *p = strstr(json, pat);
    if (!p) return false;
    p += n;
    while (*p == ' ' || *p == '\t') p++;
    if (!(*p == '-' || *p == '+' || isdigit((unsigned char)*p))) return false;
    char *endp = NULL;
    float v = strtof(p, &endp);
    if (endp == p) return false;
    *out_val = v;
    return true;
}

static bool extract_string(const char *json, const char *key, char *out, size_t out_sz) {
    char pat[48];
    int n = snprintf(pat, sizeof(pat), "\"%s\":", key);
    if (n <= 0 || (size_t)n >= sizeof(pat)) return false;
    const char *p = strstr(json, pat);
    if (!p) return false;
    p += n;
    while (*p == ' ' || *p == '\t') p++;
    if (*p != '"') return false;
    p++;
    size_t i = 0;
    while (*p && *p != '"' && i + 1 < out_sz) {
        out[i++] = *p++;
    }
    if (*p != '"') return false;
    out[i] = '\0';
    return true;
}

static int hex_nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return 10 + (c - 'a');
    if (c >= 'A' && c <= 'F') return 10 + (c - 'A');
    return -1;
}

static bool parse_hex_rgb(const char *hex, uint8_t *r, uint8_t *g, uint8_t *b) {
    if (!hex || hex[0] != '#' || strlen(hex) != 7) return false;
    int vals[6];
    for (int i = 0; i < 6; i++) {
        vals[i] = hex_nibble(hex[i + 1]);
        if (vals[i] < 0) return false;
    }
    *r = (uint8_t)((vals[0] << 4) | vals[1]);
    *g = (uint8_t)((vals[2] << 4) | vals[3]);
    *b = (uint8_t)((vals[4] << 4) | vals[5]);
    return true;
}

int quadmic_protocol_format_state(
    const quadmic_dsp_t *dsp,
    const quadmic_device_ui_t *ui,
    char *out_buf,
    size_t out_size
) {
    if (!dsp || !ui || !out_buf || out_size == 0) return -1;
    const char *polar_str = (dsp->polar_mode == QUADMIC_POLAR_OMNI) ? "omni" : "cardioid";
    const char *mled_str  = (ui->mute_led_mode == QUADMIC_MUTE_LED_OFF) ? "off"
                          : (ui->mute_led_mode == QUADMIC_MUTE_LED_AMBER ? "amber" : "red");
    return snprintf(
        out_buf, out_size,
        "{\"type\":\"state\",\"hpf\":%d,\"hpf_hz\":%.0f,\"comp\":%d,\"comp_thresh\":%.1f,"
        "\"comp_ratio\":%.1f,\"comp_makeup\":%.1f,\"gate\":%d,\"gate_thresh\":%.1f,"
        "\"polar\":\"%s\",\"gain_db\":%.1f,\"mute\":%d,\"rgb\":\"#%02x%02x%02x\","
        "\"mute_led\":\"%s\",\"bright\":%u,\"mon_mix\":%u,\"hp_vol\":%u}\n",
        dsp->hpf.enabled ? 1 : 0, (double)dsp->hpf.cutoff_hz,
        dsp->comp.enabled ? 1 : 0, (double)dsp->comp.threshold_db,
        (double)dsp->comp.ratio, (double)dsp->comp.makeup_db,
        dsp->gate.enabled ? 1 : 0, (double)dsp->gate.threshold_db,
        polar_str, (double)dsp->gain.target_db,
        dsp->mute.muted ? 1 : 0,
        (unsigned)ui->rgb_r, (unsigned)ui->rgb_g, (unsigned)ui->rgb_b,
        mled_str, (unsigned)ui->brightness_pct,
        (unsigned)ui->monitor_mix_pct, (unsigned)ui->hp_volume_pct
    );
}

int quadmic_protocol_format_meter(
    const quadmic_dsp_t *dsp,
    char *out_buf,
    size_t out_size
) {
    if (!dsp || !out_buf || out_size == 0) return -1;
    return snprintf(
        out_buf, out_size,
        "{\"type\":\"meter\",\"in_rms\":%.1f,\"in_peak\":%.1f,\"out_rms\":%.1f,"
        "\"out_peak\":%.1f,\"gr\":%.1f,\"clips\":%u,\"gate_open\":%d,\"mute\":%d,\"gain_db\":%.1f}\n",
        (double)dsp->meter.in_rms_dbfs, (double)dsp->meter.in_peak_dbfs,
        (double)dsp->meter.out_rms_dbfs, (double)dsp->meter.out_peak_dbfs,
        (double)dsp->meter.gain_reduction_db, (unsigned)dsp->meter.clipped_samples,
        dsp->meter.gate_open ? 1 : 0, dsp->meter.muted ? 1 : 0,
        (double)dsp->gain.target_db
    );
}

bool quadmic_protocol_handle_line(
    const char *line,
    quadmic_dsp_t *dsp,
    quadmic_device_ui_t *ui,
    char *resp_buf,
    size_t resp_size
) {
    if (!line || !dsp || !ui) return false;
    char cmd[24];
    if (!extract_string(line, "cmd", cmd, sizeof(cmd))) {
        if (resp_buf && resp_size > 0) {
            snprintf(resp_buf, resp_size, "{\"type\":\"err\",\"msg\":\"missing_cmd\"}\n");
        }
        return false;
    }

    if (strcmp(cmd, "get") == 0) {
        if (resp_buf && resp_size > 0) {
            quadmic_protocol_format_state(dsp, ui, resp_buf, resp_size);
        }
        return true;
    }

    if (strcmp(cmd, "set") == 0) {
        float v = 0.0f;
        char str[24];

        bool hpf_en = dsp->hpf.enabled;
        float hpf_hz = dsp->hpf.cutoff_hz;
        if (extract_number(line, "hpf", &v)) hpf_en = (v >= 0.5f);
        if (extract_number(line, "hpf_hz", &v)) hpf_hz = v;
        quadmic_dsp_set_hpf(dsp, hpf_en, hpf_hz);

        bool comp_en = dsp->comp.enabled;
        float comp_th = dsp->comp.threshold_db;
        float comp_ra = dsp->comp.ratio;
        float comp_mk = dsp->comp.makeup_db;
        if (extract_number(line, "comp", &v)) comp_en = (v >= 0.5f);
        if (extract_number(line, "comp_thresh", &v)) comp_th = v;
        if (extract_number(line, "comp_ratio", &v)) comp_ra = v;
        if (extract_number(line, "comp_makeup", &v)) comp_mk = v;
        quadmic_dsp_set_comp(dsp, comp_en, comp_th, comp_ra, comp_mk);

        bool gate_en = dsp->gate.enabled;
        float gate_th = dsp->gate.threshold_db;
        if (extract_number(line, "gate", &v)) gate_en = (v >= 0.5f);
        if (extract_number(line, "gate_thresh", &v)) gate_th = v;
        quadmic_dsp_set_gate(dsp, gate_en, gate_th);

        if (extract_string(line, "polar", str, sizeof(str))) {
            if (strcmp(str, "omni") == 0) {
                quadmic_dsp_set_polar(dsp, QUADMIC_POLAR_OMNI);
            } else if (strcmp(str, "cardioid") == 0) {
                quadmic_dsp_set_polar(dsp, QUADMIC_POLAR_CARDIOID);
            }
        }

        if (extract_number(line, "gain_db", &v)) {
            quadmic_dsp_set_gain_db(dsp, v);
        }
        if (extract_number(line, "mute", &v)) {
            quadmic_dsp_set_mute(dsp, v >= 0.5f);
        }
        if (extract_string(line, "rgb", str, sizeof(str))) {
            uint8_t r, g, b;
            if (parse_hex_rgb(str, &r, &g, &b)) {
                ui->rgb_r = r;
                ui->rgb_g = g;
                ui->rgb_b = b;
            }
        }
        if (extract_string(line, "mute_led", str, sizeof(str))) {
            if (strcmp(str, "off") == 0) ui->mute_led_mode = QUADMIC_MUTE_LED_OFF;
            else if (strcmp(str, "amber") == 0) ui->mute_led_mode = QUADMIC_MUTE_LED_AMBER;
            else ui->mute_led_mode = QUADMIC_MUTE_LED_RED;
        }
        if (extract_number(line, "bright", &v)) {
            if (v < 0.0f) v = 0.0f;
            if (v > 100.0f) v = 100.0f;
            ui->brightness_pct = (uint8_t)v;
        }
        if (extract_number(line, "mon_mix", &v)) {
            if (v < 0.0f) v = 0.0f;
            if (v > 100.0f) v = 100.0f;
            ui->monitor_mix_pct = (uint8_t)v;
        }
        if (extract_number(line, "hp_vol", &v)) {
            if (v < 0.0f) v = 0.0f;
            if (v > 100.0f) v = 100.0f;
            ui->hp_volume_pct = (uint8_t)v;
        }

        if (resp_buf && resp_size > 0) {
            quadmic_protocol_format_state(dsp, ui, resp_buf, resp_size);
        }
        return true;
    }

    if (resp_buf && resp_size > 0) {
        snprintf(resp_buf, resp_size, "{\"type\":\"err\",\"msg\":\"unknown_cmd\"}\n");
    }
    return false;
}
