#include "fmlink_core.h"

#include <string.h>

bool fmlink_freq_is_valid(uint32_t freq_khz) {
    if (freq_khz < FMLINK_FREQ_MIN_KHZ || freq_khz > FMLINK_FREQ_MAX_KHZ) {
        return false;
    }
    return ((freq_khz - FMLINK_FREQ_MIN_KHZ) % FMLINK_FREQ_STEP_KHZ) == 0U;
}

uint32_t fmlink_freq_clamp_and_snap(uint32_t freq_khz) {
    if (freq_khz <= FMLINK_FREQ_MIN_KHZ) {
        return FMLINK_FREQ_MIN_KHZ;
    }
    if (freq_khz >= FMLINK_FREQ_MAX_KHZ) {
        return FMLINK_FREQ_MAX_KHZ;
    }
    uint32_t offset = freq_khz - FMLINK_FREQ_MIN_KHZ;
    uint32_t snapped = ((offset + (FMLINK_FREQ_STEP_KHZ / 2U)) / FMLINK_FREQ_STEP_KHZ) * FMLINK_FREQ_STEP_KHZ;
    uint32_t result = FMLINK_FREQ_MIN_KHZ + snapped;
    if (result > FMLINK_FREQ_MAX_KHZ) {
        result = FMLINK_FREQ_MAX_KHZ;
    }
    return result;
}

bool qn8027_calc_regs(uint32_t freq_khz,
                      uint8_t tx_power_level,
                      bool stereo,
                      uint8_t preemphasis_us,
                      qn8027_regs_t *out) {
    if (out == NULL || !fmlink_freq_is_valid(freq_khz)) {
        return false;
    }
    /* QN8027 formula: F_tx = 76.00 MHz + 0.05 MHz * CH */
    uint16_t ch = (uint16_t)((freq_khz - 76000U) / 50U);
    if (ch > 0x03FFU) {
        return false;
    }
    uint8_t safe_pac = (tx_power_level > QN8027_PAC_MAX_SAFE) ? QN8027_PAC_MAX_SAFE : tx_power_level;
    uint8_t preemph_bit = (preemphasis_us == 75U) ? 0x80U : 0x00U;
    /* SYSTEM (0x00): bit5=TXREQ(1), bit4=MONO(1 if mono), bits[1:0]=CH[9:8] */
    uint8_t sys = 0x20U | (stereo ? 0x00U : 0x10U) | (uint8_t)((ch >> 8) & 0x03U);
    /* GPLT (0x02): bit7=TC (0=50us, 1=75us), bits[6:4]=0x3 (pilot dev 9%), bits[3:0]=0x9 */
    uint8_t gplt = preemph_bit | 0x39U;

    out->freq_khz = freq_khz;
    out->ch = ch;
    out->reg_system_00 = sys;
    out->reg_ch1_01 = (uint8_t)(ch & 0xFFU);
    out->reg_gplt_02 = gplt;
    out->reg_pac_04 = (uint8_t)(safe_pac & 0x7FU);
    out->stereo = stereo;
    out->preemphasis_us = (preemphasis_us == 75U) ? 75U : 50U;
    return true;
}

bool kt0803l_calc_regs(uint32_t freq_khz,
                       uint8_t bass_boost,
                       uint8_t rf_gain,
                       bool stereo,
                       uint8_t preemphasis_us,
                       kt0803l_regs_t *out) {
    if (out == NULL || !fmlink_freq_is_valid(freq_khz)) {
        return false;
    }
    /* KT0803L formula: CHSEL[11:0] = freq_khz / 50 */
    uint16_t chsel = (uint16_t)(freq_khz / 50U);
    uint8_t safe_gain = (rf_gain > KT0803L_RFGAIN_MAX_SAFE) ? KT0803L_RFGAIN_MAX_SAFE : rf_gain;
    uint8_t safe_bass = (bass_boost > 3U) ? 3U : bass_boost;

    out->freq_khz = freq_khz;
    out->chsel = chsel;
    out->reg_00 = (uint8_t)((chsel >> 1) & 0xFFU);
    out->reg_01 = (uint8_t)(((chsel & 0x01U) << 7) | ((safe_gain & 0x07U) << 3) | 0x03U);
    out->reg_02 = (uint8_t)(((preemphasis_us == 75U) ? 0x00U : 0x80U) | ((chsel >> 9) & 0x07U));
    out->reg_04 = (uint8_t)((stereo ? 0x00U : 0x40U) | (safe_bass & 0x03U));
    return true;
}

static char sanitize_rds_char(char c) {
    if (c >= 0x20 && c <= 0x7E) {
        return c;
    }
    return ' ';
}

void fmlink_rds_sanitize_ps(const char *src, char dst[9]) {
    size_t i = 0;
    if (src != NULL) {
        while (i < 8U && src[i] != '\0') {
            dst[i] = sanitize_rds_char(src[i]);
            i++;
        }
    }
    while (i < 8U) {
        dst[i++] = ' ';
    }
    dst[8] = '\0';
}

void fmlink_rds_sanitize_rt(const char *src, char dst[65]) {
    size_t i = 0;
    if (src != NULL) {
        while (i < 64U && src[i] != '\0') {
            dst[i] = sanitize_rds_char(src[i]);
            i++;
        }
    }
    while (i < 64U) {
        dst[i++] = ' ';
    }
    dst[64] = '\0';
}

static void pack_rds_bytes(fmlink_rds_group_t *g) {
    g->bytes[0] = (uint8_t)((g->block_a >> 8) & 0xFFU);
    g->bytes[1] = (uint8_t)(g->block_a & 0xFFU);
    g->bytes[2] = (uint8_t)((g->block_b >> 8) & 0xFFU);
    g->bytes[3] = (uint8_t)(g->block_b & 0xFFU);
    g->bytes[4] = (uint8_t)((g->block_c >> 8) & 0xFFU);
    g->bytes[5] = (uint8_t)(g->block_c & 0xFFU);
    g->bytes[6] = (uint8_t)((g->block_d >> 8) & 0xFFU);
    g->bytes[7] = (uint8_t)(g->block_d & 0xFFU);
}

bool fmlink_rds_build_group_0a(const fmlink_rds_config_t *cfg, uint8_t seg_idx, fmlink_rds_group_t *out) {
    if (cfg == NULL || out == NULL || seg_idx >= 4U) {
        return false;
    }
    char ps[9];
    fmlink_rds_sanitize_ps(cfg->ps, ps);

    /* Group 0A: bits[15:12]=0, bit11=0(A), bit10=TP(0), bits[9:5]=PTY, bit4=TA(0), bit3=M/S(1), bits[1:0]=seg */
    out->block_a = cfg->pi_code;
    out->block_b = (uint16_t)((((uint16_t)(cfg->pty & 0x1FU)) << 5) | 0x0008U | (seg_idx & 0x03U));
    out->block_c = 0xE0CDU; /* No AF filler code */
    out->block_d = (uint16_t)(((uint16_t)(uint8_t)ps[seg_idx * 2U] << 8) |
                              (uint16_t)(uint8_t)ps[seg_idx * 2U + 1U]);
    pack_rds_bytes(out);
    return true;
}

bool fmlink_rds_build_group_2a(const fmlink_rds_config_t *cfg, uint8_t seg_idx, fmlink_rds_group_t *out) {
    if (cfg == NULL || out == NULL || seg_idx >= 16U) {
        return false;
    }
    char rt[65];
    fmlink_rds_sanitize_rt(cfg->rt, rt);

    /* Group 2A: bits[15:12]=2, bit11=0(A), bits[9:5]=PTY, bits[3:0]=seg_idx */
    out->block_a = cfg->pi_code;
    out->block_b = (uint16_t)(0x2000U | (((uint16_t)(cfg->pty & 0x1FU)) << 5) | (seg_idx & 0x0FU));
    size_t off = (size_t)seg_idx * 4U;
    out->block_c = (uint16_t)(((uint16_t)(uint8_t)rt[off] << 8) | (uint16_t)(uint8_t)rt[off + 1U]);
    out->block_d = (uint16_t)(((uint16_t)(uint8_t)rt[off + 2U] << 8) | (uint16_t)(uint8_t)rt[off + 3U]);
    pack_rds_bytes(out);
    return true;
}
