#include "encoder_input.h"

#define QC_FONT_WINDOW_MS      5000u
#define QC_TAP_MAX_MS          800u
#define QC_HOLD_REFRESH_MIN_MS 1500u
#define QC_HOLD_PORTAL_MIN_MS  5000u

void qc_enc_fsm_init(qc_enc_fsm_t *fsm, uint8_t init_lang, qc_font_size_t init_font) {
    if (!fsm) return;
    fsm->lang = (init_lang == QC_LANG_ZH) ? QC_LANG_ZH : QC_LANG_EN;
    fsm->font_size = init_font;
    fsm->font_adjust_active = false;
    fsm->font_mode_deadline_ms = 0;
}

qc_enc_event_t qc_enc_on_rotate(qc_enc_fsm_t *fsm, int8_t delta, uint32_t now_ms) {
    if (!fsm || delta == 0) return QC_ENC_EVENT_NONE;

    if (fsm->font_adjust_active && now_ms <= fsm->font_mode_deadline_ms) {
        int next = (int)fsm->font_size + (delta > 0 ? 1 : -1);
        if (next < (int)QC_FONT_SMALL) next = (int)QC_FONT_LARGE;
        if (next > (int)QC_FONT_LARGE) next = (int)QC_FONT_SMALL;
        fsm->font_size = (qc_font_size_t)next;
        fsm->font_mode_deadline_ms = now_ms + QC_FONT_WINDOW_MS;
        return QC_ENC_EVENT_FONT_CHANGED;
    }

    fsm->font_adjust_active = false;
    fsm->lang = (fsm->lang == QC_LANG_EN) ? QC_LANG_ZH : QC_LANG_EN;
    return QC_ENC_EVENT_LANG_CHANGED;
}

qc_enc_event_t qc_enc_on_button_release(qc_enc_fsm_t *fsm, uint32_t press_duration_ms, uint32_t now_ms) {
    if (!fsm) return QC_ENC_EVENT_NONE;

    if (press_duration_ms >= QC_HOLD_PORTAL_MIN_MS) {
        fsm->font_adjust_active = false;
        return QC_ENC_EVENT_START_CAPTIVE_PORTAL;
    }
    if (press_duration_ms >= QC_HOLD_REFRESH_MIN_MS) {
        fsm->font_adjust_active = false;
        return QC_ENC_EVENT_MANUAL_FULL_REFRESH;
    }
    if (press_duration_ms <= QC_TAP_MAX_MS) {
        fsm->font_adjust_active = true;
        fsm->font_mode_deadline_ms = now_ms + QC_FONT_WINDOW_MS;
        return QC_ENC_EVENT_FONT_MODE_ENTER;
    }
    return QC_ENC_EVENT_NONE;
}
