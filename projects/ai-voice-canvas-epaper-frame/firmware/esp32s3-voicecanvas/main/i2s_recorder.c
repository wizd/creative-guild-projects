#include "i2s_recorder.h"

#include <stdlib.h>
#include "board_config.h"
#include "voicecanvas_protocol.h"
#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "i2s_mic";

esp_err_t i2s_record_ptt_wav(uint32_t max_seconds, uint8_t **out_wav_buf, size_t *out_wav_len) {
    const size_t max_samples = (size_t)VC_AUDIO_SAMPLE_RATE * max_seconds;
    const size_t max_pcm_bytes = max_samples * sizeof(int16_t);
    const size_t total_alloc = VC_WAV_HEADER_BYTES + max_pcm_bytes;

    uint8_t *wav_buf = heap_caps_malloc(total_alloc, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!wav_buf) {
        ESP_LOGE(TAG, "Failed to allocate %u bytes in PSRAM for audio", (unsigned)total_alloc);
        return ESP_ERR_NO_MEM;
    }

    /* Power on INMP441 sub-board via PMOS Q2 (active-LOW) */
    gpio_set_direction(VC_PIN_MIC_PWR_EN, GPIO_MODE_OUTPUT);
    gpio_set_level(VC_PIN_MIC_PWR_EN, 0);
    vTaskDelay(pdMS_TO_TICKS(40)); /* Allow INMP441 startup stabilization */

    i2s_chan_handle_t rx_chan = NULL;
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    ESP_ERROR_CHECK(i2s_new_channel(&chan_cfg, NULL, &rx_chan));

    /* INMP441 outputs 24-bit left-justified data in 32-bit I2S Philips slots (L/R = GND -> LEFT) */
    i2s_std_config_t std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(VC_AUDIO_SAMPLE_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = VC_PIN_I2S_SCK,
            .ws = VC_PIN_I2S_WS,
            .dout = I2S_GPIO_UNUSED,
            .din = VC_PIN_I2S_SD,
            .invert_flags = { .mclk_inv = false, .bclk_inv = false, .ws_inv = false },
        },
    };
    std_cfg.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(rx_chan, &std_cfg));
    ESP_ERROR_CHECK(i2s_channel_enable(rx_chan));

    int32_t raw_chunk[256];
    int16_t *pcm_out = (int16_t *)(wav_buf + VC_WAV_HEADER_BYTES);
    size_t samples_captured = 0;
    int32_t dc_prev_in = 0;
    int32_t dc_prev_out = 0;

    ESP_LOGI(TAG, "Recording from INMP441 while PTT (GPIO%d) is held...", VC_PIN_PTT_BTN);
    while (samples_captured < max_samples) {
        size_t bytes_read = 0;
        esp_err_t r = i2s_channel_read(rx_chan, raw_chunk, sizeof(raw_chunk), &bytes_read, pdMS_TO_TICKS(150));
        if (r == ESP_OK && bytes_read > 0) {
            size_t count = bytes_read / sizeof(int32_t);
            for (size_t i = 0; i < count && samples_captured < max_samples; i++) {
                /* Shift 24-bit signed sample (in upper bits of 32-bit word) with +12 dB voice gain */
                int32_t s = raw_chunk[i] >> 14;
                /* Simple 1st-order DC blocking high-pass filter */
                int32_t hp = s - dc_prev_in + ((dc_prev_out * 250) >> 8);
                dc_prev_in = s;
                dc_prev_out = hp;
                if (hp > 32767) hp = 32767;
                if (hp < -32768) hp = -32768;
                pcm_out[samples_captured++] = (int16_t)hp;
            }
        }
        /* Stop once user releases PTT after at least 0.5s */
        if (samples_captured >= VC_AUDIO_SAMPLE_RATE / 2 && gpio_get_level(VC_PIN_PTT_BTN) == 1) {
            break;
        }
    }

    i2s_channel_disable(rx_chan);
    i2s_del_channel(rx_chan);
    gpio_set_level(VC_PIN_MIC_PWR_EN, 1); /* Cut INMP441 power immediately */

    uint32_t pcm_bytes = (uint32_t)(samples_captured * sizeof(int16_t));
    vc_wav_write_header(wav_buf, VC_AUDIO_SAMPLE_RATE, VC_AUDIO_CHANNELS, VC_AUDIO_BITS, pcm_bytes);

    *out_wav_buf = wav_buf;
    *out_wav_len = VC_WAV_HEADER_BYTES + pcm_bytes;
    ESP_LOGI(TAG, "Captured %.2f s (%u bytes WAV)", (float)samples_captured / VC_AUDIO_SAMPLE_RATE, (unsigned)*out_wav_len);
    return ESP_OK;
}
