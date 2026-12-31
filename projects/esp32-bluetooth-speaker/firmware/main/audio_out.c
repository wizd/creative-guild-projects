// SPDX-License-Identifier: MIT
#include "audio_out.h"

#include <stdatomic.h>

#include "board_pins.h"
#include "driver/i2s_std.h"
#include "esp_check.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/ringbuf.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "volume.h"

#define RING_BYTES (24 * 1024)       // about 140 ms at 44.1 kHz stereo
#define PREFILL_BYTES (RING_BYTES / 2)
#define CHUNK_BYTES 1024
#define DMA_DESC 6
#define DMA_FRAMES 240

#if CONFIG_SPEAKER_I2S_APLL
#define CLOCK_SOURCE I2S_CLK_SRC_APLL // exact 44.1 kHz family clocks
#else
#define CLOCK_SOURCE I2S_CLK_SRC_DEFAULT
#endif

static const char *TAG = "audio";
static i2s_chan_handle_t s_tx;
static RingbufHandle_t s_ring;
static SemaphoreHandle_t s_lock; // guards the I2S channel against reconfiguration
static gain_ramp_t s_ramp;
static _Atomic int32_t s_gain;
static _Atomic int s_channels = 2;
static _Atomic uint32_t s_dropped;
static int s_rate = 44100;
static bool s_active;
static bool s_speaker = true;

static void apply_mute(void)
{
    gpio_set_level(PIN_DAC_XSMT, s_active);
    gpio_set_level(PIN_AMP_SD, s_active && s_speaker);
}

static size_t buffered(void)
{
    return RING_BYTES - xRingbufferGetCurFreeSize(s_ring);
}

static void writer_task(void *arg)
{
    (void)arg;
    static int32_t out[CHUNK_BYTES / sizeof(int16_t) * 2]; // worst case: mono in, stereo out
    bool filling = true;
    while (true) {
        if (filling) {
            if (buffered() < PREFILL_BYTES) {
                vTaskDelay(pdMS_TO_TICKS(5)); // DMA auto-clear keeps sending silence meanwhile
                continue;
            }
            filling = false;
        }
        size_t len = 0;
        int16_t *pcm = xRingbufferReceiveUpTo(s_ring, &len, pdMS_TO_TICKS(30), CHUNK_BYTES);
        if (!pcm) {
            filling = true; // underrun or end of stream
            continue;
        }
        int ch = s_channels;
        size_t frames = len / (sizeof(int16_t) * ch);
        s_ramp.target = s_gain;
        pcm_render(&s_ramp, pcm, ch, out, frames);
        vRingbufferReturnItem(s_ring, pcm);

        size_t written;
        xSemaphoreTake(s_lock, portMAX_DELAY);
        esp_err_t err = i2s_channel_write(s_tx, out, frames * 2 * sizeof(int32_t), &written, 200);
        xSemaphoreGive(s_lock);
        if (err != ESP_OK) {
            ESP_LOGW(TAG, "i2s write: %s", esp_err_to_name(err));
        }
    }
}

void audio_out_init(uint8_t volume)
{
    const gpio_config_t io = {
        .pin_bit_mask = BIT64(PIN_DAC_XSMT) | BIT64(PIN_AMP_SD),
        .mode = GPIO_MODE_OUTPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&io));
    apply_mute();

    i2s_chan_config_t chan = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    chan.dma_desc_num = DMA_DESC;
    chan.dma_frame_num = DMA_FRAMES;
    chan.auto_clear = true;
    ESP_ERROR_CHECK(i2s_new_channel(&chan, &s_tx, NULL));

    // 32-bit slots give BCLK = 64 fs, which both the PCM5102A PLL and the
    // MAX98357A accept, and keep full resolution at low software volume.
    i2s_std_config_t std = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(s_rate),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = PIN_I2S_BCLK,
            .ws = PIN_I2S_LRCK,
            .dout = PIN_I2S_DIN,
            .din = I2S_GPIO_UNUSED,
        },
    };
    std.clk_cfg.clk_src = CLOCK_SOURCE;
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(s_tx, &std));
    ESP_ERROR_CHECK(i2s_channel_enable(s_tx));

    s_ring = xRingbufferCreate(RING_BYTES, RINGBUF_TYPE_BYTEBUF);
    s_lock = xSemaphoreCreateMutex();
    ESP_ERROR_CHECK(s_ring && s_lock ? ESP_OK : ESP_ERR_NO_MEM);
    audio_out_set_volume(volume);
    BaseType_t ok = xTaskCreatePinnedToCore(writer_task, "audio", 3072, NULL, configMAX_PRIORITIES - 4, NULL, 1);
    ESP_ERROR_CHECK(ok == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
}

void audio_out_set_format(int sample_rate, int channels)
{
    s_channels = channels;
    if (sample_rate == s_rate) {
        return;
    }
    i2s_std_clk_config_t clk = I2S_STD_CLK_DEFAULT_CONFIG(sample_rate);
    clk.clk_src = CLOCK_SOURCE;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    ESP_ERROR_CHECK(i2s_channel_disable(s_tx));
    ESP_ERROR_CHECK(i2s_channel_reconfig_std_clock(s_tx, &clk));
    ESP_ERROR_CHECK(i2s_channel_enable(s_tx));
    xSemaphoreGive(s_lock);
    s_rate = sample_rate;
    ESP_LOGI(TAG, "%d Hz, %d channel(s)", sample_rate, channels);
}

void audio_out_set_volume(uint8_t volume)
{
    s_gain = volume_to_gain(volume);
}

void audio_out_set_speaker(bool on)
{
    s_speaker = on;
    apply_mute();
}

void audio_out_set_active(bool on)
{
    s_active = on;
    apply_mute();
    uint32_t dropped = atomic_exchange(&s_dropped, 0);
    if (!on && dropped) {
        ESP_LOGW(TAG, "%lu bytes dropped, buffer was full", (unsigned long)dropped);
    }
}

void audio_out_write(const uint8_t *pcm, size_t len)
{
    // Called from the Bluetooth stack: drop instead of stalling the radio
    if (xRingbufferSend(s_ring, pcm, len, 0) != pdTRUE) {
        s_dropped += len;
    }
}

void audio_out_shutdown(void)
{
    s_active = false;
    apply_mute();
    xSemaphoreTake(s_lock, portMAX_DELAY);
    i2s_channel_disable(s_tx);
}
