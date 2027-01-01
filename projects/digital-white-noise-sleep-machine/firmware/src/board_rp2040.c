/*
 * SoundCalm Mini — RP2040 / ESP32-C3 Board Support & Peripheral Mapping
 * Pin definitions match hardware/kicad/soundcalm_mini.kicad_sch Rev 1.0 (Ø88mm PCB).
 */

#include "soundcalm_dsp.h"

#include <stdint.h>
#include <stdbool.h>

/* RP2040 GPIO Pin Map matching U1 in soundcalm_mini.kicad_sch */
#define PIN_I2S_BCLK      2u
#define PIN_I2S_LRCLK     3u
#define PIN_I2S_DIN       4u
#define PIN_AMP_SD_MODE   5u   /* High = MAX98357A active, Low = muted (headphones plugged) */

#define PIN_HP_L_PWM      6u
#define PIN_HP_R_PWM      7u
#define PIN_HP_DET        8u   /* Low when 3.5mm TRS headphone plug inserted */

#define PIN_ENC_A         9u
#define PIN_ENC_B         10u
#define PIN_ENC_SW        11u

#define PIN_BTN_PWR       12u
#define PIN_BTN_MODE      13u
#define PIN_BTN_TIMER     14u
#define PIN_BTN_LOCK      15u

#define PIN_LED_PWR_N     16u  /* Active-low ultra-dim 595nm amber LED PWM */
#define PIN_LED_T30_N     17u
#define PIN_LED_T60_N     18u
#define PIN_LED_LOCK_N    19u

#define PIN_VBAT_ADC      26u  /* ADC0: 100k/100k divider, Vbat = 2 * Vadc */

typedef struct {
    bool powered_on;
    bool child_locked;
    bool tone_adjust_mode;
    bool headphones_inserted;
    uint8_t timer_preset_idx; /* 0=off, 1=30m, 2=60m, 3=90m */
    uint8_t amber_pwm_duty;   /* 0..255, capped <= 20 for <0.5 nit night vision */
} soundcalm_ui_state_t;

static const uint32_t kTimerPresetsSec[4] = { 0u, 1800u, 3600u, 5400u };

void soundcalm_ui_init(soundcalm_ui_state_t *ui) {
    ui->powered_on = true;
    ui->child_locked = false;
    ui->tone_adjust_mode = false;
    ui->headphones_inserted = false;
    ui->timer_preset_idx = 0u;
    ui->amber_pwm_duty = 12u; /* ~4.7% PWM through 4.7k resistor -> ultra-dim amber */
}

void soundcalm_ui_handle_encoder_step(soundcalm_ui_state_t *ui, soundcalm_dsp_t *dsp, int8_t delta) {
    if (!ui->powered_on || ui->child_locked || delta == 0) {
        return;
    }
    soundcalm_config_t cfg = dsp->cfg;
    if (ui->tone_adjust_mode) {
        cfg.tone_cutoff_hz += (float)delta * 450.0f;
    } else {
        cfg.volume += (float)delta * 0.035f;
    }
    soundcalm_dsp_apply_config(dsp, &cfg);
}

void soundcalm_ui_handle_button(soundcalm_ui_state_t *ui, soundcalm_dsp_t *dsp, uint8_t btn_pin) {
    if (btn_pin == PIN_BTN_LOCK) {
        ui->child_locked = !ui->child_locked;
        return;
    }
    if (ui->child_locked) {
        return;
    }
    soundcalm_config_t cfg = dsp->cfg;
    if (btn_pin == PIN_BTN_PWR) {
        ui->powered_on = !ui->powered_on;
    } else if (btn_pin == PIN_BTN_MODE && ui->powered_on) {
        cfg.soundscape = (soundcalm_soundscape_t)(((unsigned)cfg.soundscape + 1u) % SOUNDCALM_NUM_SOUNDSCAPES);
        soundcalm_dsp_apply_config(dsp, &cfg);
    } else if (btn_pin == PIN_BTN_TIMER && ui->powered_on) {
        ui->timer_preset_idx = (uint8_t)((ui->timer_preset_idx + 1u) % 4u);
        cfg.timer_total_seconds = kTimerPresetsSec[ui->timer_preset_idx];
        cfg.fadeout_seconds = 900u;
        soundcalm_dsp_apply_config(dsp, &cfg);
        soundcalm_dsp_reset_timer(dsp);
    } else if (btn_pin == PIN_ENC_SW && ui->powered_on) {
        ui->tone_adjust_mode = !ui->tone_adjust_mode;
    }
}

bool soundcalm_speaker_amp_enabled(const soundcalm_ui_state_t *ui, const soundcalm_dsp_t *dsp) {
    return ui->powered_on && !ui->headphones_inserted && !dsp->timer_finished;
}
