#ifndef QUOTECLOCK_ENCODER_INPUT_H
#define QUOTECLOCK_ENCODER_INPUT_H

#include "epd_layout.h"
#include "quote_store.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    QC_ENC_EVENT_NONE = 0,
    QC_ENC_EVENT_LANG_CHANGED,
    QC_ENC_EVENT_FONT_MODE_ENTER,
    QC_ENC_EVENT_FONT_CHANGED,
    QC_ENC_EVENT_MANUAL_FULL_REFRESH,
    QC_ENC_EVENT_START_CAPTIVE_PORTAL
} qc_enc_event_t;

typedef struct {
    uint8_t lang;             /* QC_LANG_EN or QC_LANG_ZH */
    qc_font_size_t font_size; /* SMALL / MEDIUM / LARGE */
    bool font_adjust_active;
    uint32_t font_mode_deadline_ms;
} qc_enc_fsm_t;

void qc_enc_fsm_init(qc_enc_fsm_t *fsm, uint8_t init_lang, qc_font_size_t init_font);

/* Feed rotary detent (+1 CW, -1 CCW) at timestamp now_ms. */
qc_enc_event_t qc_enc_on_rotate(qc_enc_fsm_t *fsm, int8_t delta, uint32_t now_ms);

/* Feed button release with press duration_ms at timestamp now_ms.
 * Matches Phase 1 MECHANICAL_INTERFACE.json encoder.intent:
 *   - rotate: select language
 *   - tap (<800ms) then rotate (within 5s): font size
 *   - hold (1500..4999ms): manual full refresh
 *   - long hold (>=5000ms): enter WiFi Captive Portal setup mode
 */
qc_enc_event_t qc_enc_on_button_release(qc_enc_fsm_t *fsm, uint32_t press_duration_ms, uint32_t now_ms);

#ifdef __cplusplus
}
#endif

#endif /* QUOTECLOCK_ENCODER_INPUT_H */
