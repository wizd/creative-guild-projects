#include "audio_intercom.h"
#include "audio_dsp.h"
#include "aw9523_io.h"
#include "board_config.h"

#include "driver/i2s_std.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "sdkconfig.h"

#include <string.h>

static const char *TAG = "audio_intercom";

#ifndef CONFIG_DOORBELL_DEFAULT_SPEAKER_VOL
#define CONFIG_DOORBELL_DEFAULT_SPEAKER_VOL 75
#endif

static i2s_chan_handle_t s_tx_chan = NULL;
static i2s_chan_handle_t s_rx_chan = NULL;
static SemaphoreHandle_t s_tx_lock = NULL;

static audio_mic_frame_cb_t s_mic_cb  = NULL;
static void                *s_mic_ctx = NULL;
static volatile bool        s_session_active = false;
static volatile bool        s_ptt_speaking   = false;
static volatile bool        s_chime_pending  = false;
static volatile uint8_t     s_volume_pct     = CONFIG_DOORBELL_DEFAULT_SPEAKER_VOL;

static void write_pcm16_as_i2s32(const int16_t *pcm, size_t samples)
{
    if (!s_tx_chan || !pcm || samples == 0) {
        return;
    }
    int16_t scaled[AUDIO_FRAME_SAMPLES];
    int32_t slot32[AUDIO_FRAME_SAMPLES];
    uint8_t vol = s_volume_pct;

    size_t pos = 0;
    while (pos < samples) {
        size_t chunk = samples - pos;
        if (chunk > AUDIO_FRAME_SAMPLES) {
            chunk = AUDIO_FRAME_SAMPLES;
        }
        audio_apply_volume_pcm16(pcm + pos, scaled, chunk, vol);
        /*
         * Full-duplex I2S0 shares 32-bit BCLK slots (required by INMP441).
         * Left-aligning 16-bit PCM into 32-bit slots feeds MAX98357A cleanly.
         */
        for (size_t i = 0; i < chunk; ++i) {
            slot32[i] = ((int32_t)scaled[i]) << 16;
        }
        size_t bytes_written = 0;
        xSemaphoreTake(s_tx_lock, portMAX_DELAY);
        (void)i2s_channel_write(s_tx_chan, slot32, chunk * sizeof(int32_t), &bytes_written, pdMS_TO_TICKS(100));
        xSemaphoreGive(s_tx_lock);
        pos += chunk;
    }
}

static void audio_worker_task(void *arg)
{
    (void)arg;
    int32_t rx_raw[AUDIO_FRAME_SAMPLES];
    int16_t mic_pcm[AUDIO_FRAME_SAMPLES];
    int16_t chime_pcm[AUDIO_FRAME_SAMPLES];
    audio_dc_blocker_t dc;
    audio_dc_blocker_init(&dc);

    bool amp_on = false;

    for (;;) {
        /* 1. Play Ding-Dong chime if requested */
        if (s_chime_pending) {
            s_chime_pending = false;
            if (!amp_on) {
                (void)aw9523_io_set_amp_enable(true);
                vTaskDelay(pdMS_TO_TICKS(12)); /* MAX98357A wake settle time */
                amp_on = true;
            }
            audio_chime_gen_t gen;
            audio_chime_init(&gen, AUDIO_SAMPLE_RATE_HZ, s_volume_pct);
            size_t n = 0;
            while ((n = audio_chime_render(&gen, chime_pcm, AUDIO_FRAME_SAMPLES)) > 0) {
                write_pcm16_as_i2s32(chime_pcm, n);
            }
            /* Flush short silence tail to avoid speaker click */
            memset(chime_pcm, 0, sizeof(chime_pcm));
            write_pcm16_as_i2s32(chime_pcm, AUDIO_FRAME_SAMPLES);
            if (!s_session_active) {
                (void)aw9523_io_set_amp_enable(false);
                amp_on = false;
            }
            continue;
        }

        /* 2. Active intercom microphone capture (INMP441 -> WS /ws/audio) */
        if (s_session_active) {
            if (!amp_on) {
                (void)aw9523_io_set_amp_enable(true);
                vTaskDelay(pdMS_TO_TICKS(10));
                amp_on = true;
            }
            size_t bytes_read = 0;
            esp_err_t err = i2s_channel_read(s_rx_chan,
                                             rx_raw,
                                             sizeof(rx_raw),
                                             &bytes_read,
                                             pdMS_TO_TICKS(60));
            if (err == ESP_OK && bytes_read >= sizeof(int32_t)) {
                size_t count = bytes_read / sizeof(int32_t);
                if (!s_ptt_speaking) {
                    audio_inmp441_to_pcm16(&dc, rx_raw, mic_pcm, count, 384U /* 1.5x mic gain */);
                    uint16_t rms = audio_compute_rms_pcm16(mic_pcm, count);
                    if (s_mic_cb) {
                        s_mic_cb(mic_pcm, count, rms, s_mic_ctx);
                    }
                }
            }
        } else {
            if (amp_on) {
                (void)aw9523_io_set_amp_enable(false);
                amp_on = false;
            }
            vTaskDelay(pdMS_TO_TICKS(25));
        }
    }
}

esp_err_t audio_intercom_init(void)
{
    s_tx_lock = xSemaphoreCreateMutex();
    if (!s_tx_lock) {
        return ESP_ERR_NO_MEM;
    }

    /* Full-duplex I2S0 channel: TX (MAX98357A) + RX (INMP441) sharing BCLK & WS */
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    chan_cfg.dma_desc_num  = 6;
    chan_cfg.dma_frame_num = AUDIO_FRAME_SAMPLES;
    chan_cfg.auto_clear    = true;

    esp_err_t err = i2s_new_channel(&chan_cfg, &s_tx_chan, &s_rx_chan);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "i2s_new_channel failed: %s", esp_err_to_name(err));
        return err;
    }

    i2s_std_config_t std_cfg = {
        .clk_cfg  = I2S_STD_CLK_DEFAULT_CONFIG(AUDIO_SAMPLE_RATE_HZ),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = I2S_PIN_BCLK,
            .ws   = I2S_PIN_WS,
            .dout = I2S_PIN_DOUT,
            .din  = I2S_PIN_DIN,
            .invert_flags = {
                .mclk_inv = false,
                .bclk_inv = false,
                .ws_inv   = false,
            },
        },
    };
    /* INMP441 has L/R tied to GND (Left channel) */
    std_cfg.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;

    err = i2s_channel_init_std_mode(s_tx_chan, &std_cfg);
    if (err == ESP_OK) {
        err = i2s_channel_init_std_mode(s_rx_chan, &std_cfg);
    }
    if (err == ESP_OK) {
        err = i2s_channel_enable(s_tx_chan);
    }
    if (err == ESP_OK) {
        err = i2s_channel_enable(s_rx_chan);
    }
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "I2S full-duplex init failed: %s", esp_err_to_name(err));
        return err;
    }

    xTaskCreatePinnedToCore(audio_worker_task, "audio_i2s", 4096, NULL, 6, NULL, 1);
    ESP_LOGI(TAG, "I2S full-duplex audio ready (16kHz mono, BCLK=%d WS=%d DOUT=%d DIN=%d)",
             I2S_PIN_BCLK, I2S_PIN_WS, I2S_PIN_DOUT, I2S_PIN_DIN);
    return ESP_OK;
}

void audio_intercom_set_mic_cb(audio_mic_frame_cb_t cb, void *ctx)
{
    s_mic_cb  = cb;
    s_mic_ctx = ctx;
}

void audio_intercom_set_volume(uint8_t volume_pct)
{
    s_volume_pct = volume_pct > 100U ? 100U : volume_pct;
}

uint8_t audio_intercom_get_volume(void)
{
    return s_volume_pct;
}

esp_err_t audio_intercom_play_chime(void)
{
    s_chime_pending = true;
    return ESP_OK;
}

esp_err_t audio_intercom_set_session(bool active, bool ptt_speaking)
{
    s_session_active = active;
    s_ptt_speaking   = ptt_speaking;
    return ESP_OK;
}

esp_err_t audio_intercom_feed_speaker(const int16_t *pcm, size_t samples)
{
    if (!s_session_active || !pcm || samples == 0) {
        return ESP_ERR_INVALID_STATE;
    }
    write_pcm16_as_i2s32(pcm, samples);
    return ESP_OK;
}

bool audio_intercom_is_active(void)
{
    return s_session_active;
}
