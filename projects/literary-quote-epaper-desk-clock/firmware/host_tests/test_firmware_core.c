#include "encoder_input.h"
#include "epd_layout.h"
#include "power_mgr.h"
#include "quote_store.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t *load_file(const char *path, size_t *out_sz) {
    FILE *fp = fopen(path, "rb");
    assert(fp != NULL);
    fseek(fp, 0, SEEK_END);
    long sz = ftell(fp);
    assert(sz > 0);
    rewind(fp);
    uint8_t *buf = malloc((size_t)sz);
    assert(buf != NULL);
    assert(fread(buf, 1, (size_t)sz, fp) == (size_t)sz);
    fclose(fp);
    *out_sz = (size_t)sz;
    return buf;
}

static void test_qbin_reader_and_1440_minutes(const char *qbin_path) {
    size_t sz = 0;
    uint8_t *buf = load_file(qbin_path, &sz);

    qc_store_t store;
    assert(qc_store_init(&store, buf, sz) == 0);
    assert(store.quote_count >= 100);

    /* Verify exact Phase 1 noon hero quote */
    qc_quote_t q;
    assert(qc_store_lookup_minute(&store, QC_LANG_EN, 12, 0, &q) == 0);
    assert(q.match_quality == 0);
    assert(strcmp(q.author, "Virginia Woolf") == 0);
    assert(strcmp(q.title, "Mrs. Dalloway") == 0);
    assert(q.hl_start_byte != QC_HL_NONE && q.hl_len_byte == strlen("twelve o'clock"));
    assert(strncmp(q.quote + q.hl_start_byte, "twelve o'clock", q.hl_len_byte) == 0);

    /* Verify exact Chinese midnight quote */
    assert(qc_store_lookup_minute(&store, QC_LANG_ZH, 0, 0, &q) == 0);
    assert(q.match_quality == 0);
    assert(strstr(q.quote, "夜半") != NULL);
    assert(q.hl_start_byte != QC_HL_NONE && q.hl_len_byte == strlen("夜半"));
    assert(strncmp(q.quote + q.hl_start_byte, "夜半", q.hl_len_byte) == 0);

    /* Exhaustive 1440-minute check in both languages */
    for (uint8_t lang = 0; lang <= 1; ++lang) {
        for (uint16_t mod = 0; mod < 1440; ++mod) {
            assert(qc_store_lookup_minute(&store, lang, (uint8_t)(mod / 60), (uint8_t)(mod % 60), &q) == 0);
            assert(strlen(q.quote) > 0);
            assert(q.hl_start_byte != QC_HL_NONE && q.hl_len_byte > 0);
        }
    }

    /* Verify custom user quote overrides built-in */
    qc_quote_t custom[1] = {{
        .hour = 12, .minute = 0, .lang = QC_LANG_EN,
        .hl_start_byte = 3, .hl_len_byte = 4,
        .quote = "At noon, coffee tastes best at home.",
        .title = "Family Notes",
        .author = "Home",
    }};
    assert(qc_store_lookup_with_custom(&store, custom, 1, QC_LANG_EN, 12, 0, &q) == 0);
    assert(q.match_quality == 3);
    assert(strcmp(q.title, "Family Notes") == 0);

    /* Verify CRC32 corruption is rejected */
    buf[sz - 1] ^= 0x55;
    assert(qc_store_init(&store, buf, sz) == -5);

    free(buf);
    printf("[PASS] test_qbin_reader_and_1440_minutes\n");
}

static void test_epd_layout_and_framebuffer(void) {
    qc_quote_t q = {
        .hour = 12, .minute = 0, .lang = QC_LANG_EN,
        .hl_start_byte = 17, .hl_len_byte = 14,
        .quote = "It was precisely twelve o'clock; twelve by Big Ben;",
        .title = "Mrs. Dalloway",
        .author = "Virginia Woolf",
    };
    static uint8_t fb[QC_EPD_FB_SIZE];
    qc_layout_t layout;
    assert(qc_render_frame_1bit(fb, 12, 0, &q, QC_FONT_LARGE, 85, true, &layout) == 0);
    assert(!layout.clipped);
    assert(layout.line_count >= 1 && layout.line_count <= 4);

    bool any_hl = false;
    for (uint8_t i = 0; i < layout.line_count; ++i) {
        if (layout.lines[i].has_highlight && layout.lines[i].hl_x_width > 0) {
            any_hl = true;
        }
    }
    assert(any_hl);

    /* Count black ink pixels on 400x300 1-bit framebuffer */
    uint32_t black_px = 0;
    for (int y = 0; y < QC_EPD_HEIGHT; ++y) {
        for (int x = 0; x < QC_EPD_WIDTH; ++x) {
            if (qc_fb_get_pixel(fb, x, y)) black_px++;
        }
    }
    assert(black_px > 2000 && black_px < 40000);
    printf("[PASS] test_epd_layout_and_framebuffer (black_px=%u, lines=%u)\n", black_px, layout.line_count);
}

static void test_encoder_fsm(void) {
    qc_enc_fsm_t fsm;
    qc_enc_fsm_init(&fsm, QC_LANG_EN, QC_FONT_MEDIUM);

    /* Direct rotate switches language */
    assert(qc_enc_on_rotate(&fsm, +1, 1000) == QC_ENC_EVENT_LANG_CHANGED);
    assert(fsm.lang == QC_LANG_ZH);
    assert(qc_enc_on_rotate(&fsm, -1, 1500) == QC_ENC_EVENT_LANG_CHANGED);
    assert(fsm.lang == QC_LANG_EN);

    /* Tap then rotate adjusts font size */
    assert(qc_enc_on_button_release(&fsm, 220, 2000) == QC_ENC_EVENT_FONT_MODE_ENTER);
    assert(qc_enc_on_rotate(&fsm, +1, 2500) == QC_ENC_EVENT_FONT_CHANGED);
    assert(fsm.font_size == QC_FONT_LARGE);
    assert(qc_enc_on_rotate(&fsm, +1, 3000) == QC_ENC_EVENT_FONT_CHANGED);
    assert(fsm.font_size == QC_FONT_SMALL);

    /* After 5s timeout, rotate returns to language switching */
    assert(qc_enc_on_rotate(&fsm, +1, 9500) == QC_ENC_EVENT_LANG_CHANGED);
    assert(fsm.lang == QC_LANG_ZH);

    /* Hold 1.8s -> manual full refresh; Hold 5.5s -> Captive Portal */
    assert(qc_enc_on_button_release(&fsm, 1800, 12000) == QC_ENC_EVENT_MANUAL_FULL_REFRESH);
    assert(qc_enc_on_button_release(&fsm, 5500, 20000) == QC_ENC_EVENT_START_CAPTIVE_PORTAL);
    printf("[PASS] test_encoder_fsm\n");
}

static void test_power_manager(void) {
    assert(qc_battery_mv_to_pct(4200) == 100);
    assert(qc_battery_mv_to_pct(3700) == 30);
    assert(qc_battery_mv_to_pct(3300) == 0);

    qc_power_policy_t pol = {.quiet_hours_enabled = true, .quiet_start_hour = 0, .quiet_end_hour = 6, .full_refresh_every = 60};
    assert(qc_next_sleep_seconds(12, 5, 12, &pol) == 48);
    assert(qc_next_sleep_seconds(1, 0, 0, &pol) == 5 * 3600); /* Sleep until 06:00 */

    assert(qc_needs_full_refresh(0, true, false, &pol) == true);
    assert(qc_needs_full_refresh(59, false, false, &pol) == false);
    assert(qc_needs_full_refresh(60, false, false, &pol) == true);

    float days_24h = qc_estimate_battery_days(2000, false);
    float days_quiet = qc_estimate_battery_days(2000, true);
    assert(days_24h >= 28.0f && days_24h <= 45.0f);
    assert(days_quiet > days_24h);
    printf("[PASS] test_power_manager (2000mAh est: %.1f days 24/7, %.1f days w/ quiet hours)\n", days_24h, days_quiet);
}

int main(int argc, char **argv) {
    const char *qbin = (argc > 1) ? argv[1] : "../../data/built/quoteclock.qbin";
    test_qbin_reader_and_1440_minutes(qbin);
    test_epd_layout_and_framebuffer();
    test_encoder_fsm();
    test_power_manager();
    printf("ALL C11 FIRMWARE CORE UNIT TESTS PASSED.\n");
    return 0;
}
