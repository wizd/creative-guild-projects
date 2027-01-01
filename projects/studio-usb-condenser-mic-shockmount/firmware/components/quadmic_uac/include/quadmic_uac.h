/*
 * QuadMic USB — TinyUSB UAC1 (48 kHz / 24-bit) + CDC Control Interface
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

#ifndef QUADMIC_UAC_H
#define QUADMIC_UAC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define QUADMIC_UAC_SAMPLE_RATE    48000U
#define QUADMIC_UAC_BIT_DEPTH      24U
#define QUADMIC_UAC_TX_CHANNELS    1U  /* Studio Mono Broadcast Mic */
#define QUADMIC_UAC_RX_CHANNELS    2U  /* Stereo Direct Monitor Return */
#define QUADMIC_UAC_PACKET_FRAMES  48U /* 1 ms USB Full-Speed isochronous frame */

int  quadmic_uac_init(void);
bool quadmic_uac_is_enumerated(void);
void quadmic_uac_submit_mic_block(const float *mono_f32, size_t frames);
size_t quadmic_uac_read_pc_return(float *left_f32, float *right_f32, size_t max_frames);
size_t quadmic_uac_cdc_read_line(char *buf, size_t buf_size);
void quadmic_uac_cdc_write_str(const char *str);

#ifdef __cplusplus
}
#endif

#endif /* QUADMIC_UAC_H */
