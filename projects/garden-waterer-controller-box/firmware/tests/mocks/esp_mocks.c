#include "esp_mocks.h"
#include "board_pins.h"

#include <stdlib.h>
#include <string.h>

#define MAX_NVS_ITEMS 16

typedef struct {
    char ns[32];
    char key[32];
    uint8_t *data;
    size_t len;
} nvs_item_t;

static nvs_item_t s_nvs[MAX_NVS_ITEMS];
static int s_gpio_levels[64];
static uint16_t s_adc_mv[16];
static int64_t s_epoch = 1798675200ll; /* 2026-12-31T00:00:00Z */
static uint32_t s_last_sleep = 0;
static int s_sleep_count = 0;

void mock_reset_all(void) {
    for (int i = 0; i < MAX_NVS_ITEMS; i++) {
        free(s_nvs[i].data);
        memset(&s_nvs[i], 0, sizeof(s_nvs[i]));
    }
    memset(s_gpio_levels, 0, sizeof(s_gpio_levels));
    s_gpio_levels[GROW02_PIN_BTN_WAKE_CFG] = 1; /* Pull-up idle */
    s_gpio_levels[GROW02_PIN_RAIN_SENSE] = 1;   /* Dry idle */

    memset(s_adc_mv, 0, sizeof(s_adc_mv));
    s_adc_mv[GROW02_ADC_CH_SOIL_1] = 2200; /* ~30% */
    s_adc_mv[GROW02_ADC_CH_SOIL_2] = 1750; /* ~60% */
    s_adc_mv[GROW02_ADC_CH_SOIL_3] = 2400; /* ~17% */
    s_adc_mv[GROW02_ADC_CH_SOIL_4] = 1500; /* ~77% */
    s_adc_mv[GROW02_ADC_CH_VBAT] = 2308;   /* ~12.8V pack */

    s_epoch = 1798675200ll;
    s_last_sleep = 0;
    s_sleep_count = 0;
}

bool mock_nvs_init(void) { return true; }

bool mock_nvs_set_blob(const char *ns, const char *key, const void *data, size_t len) {
    if (!ns || !key || !data) return false;
    int free_idx = -1;
    for (int i = 0; i < MAX_NVS_ITEMS; i++) {
        if (s_nvs[i].data && strcmp(s_nvs[i].ns, ns) == 0 && strcmp(s_nvs[i].key, key) == 0) {
            uint8_t *buf = malloc(len);
            if (!buf) return false;
            memcpy(buf, data, len);
            free(s_nvs[i].data);
            s_nvs[i].data = buf;
            s_nvs[i].len = len;
            return true;
        }
        if (!s_nvs[i].data && free_idx < 0) free_idx = i;
    }
    if (free_idx < 0) return false;
    uint8_t *buf = malloc(len);
    if (!buf) return false;
    memcpy(buf, data, len);
    strncpy(s_nvs[free_idx].ns, ns, sizeof(s_nvs[free_idx].ns) - 1);
    strncpy(s_nvs[free_idx].key, key, sizeof(s_nvs[free_idx].key) - 1);
    s_nvs[free_idx].data = buf;
    s_nvs[free_idx].len = len;
    return true;
}

bool mock_nvs_get_blob(const char *ns, const char *key, void *out, size_t *inout_len) {
    if (!ns || !key || !out || !inout_len) return false;
    for (int i = 0; i < MAX_NVS_ITEMS; i++) {
        if (s_nvs[i].data && strcmp(s_nvs[i].ns, ns) == 0 && strcmp(s_nvs[i].key, key) == 0) {
            if (*inout_len < s_nvs[i].len) return false;
            memcpy(out, s_nvs[i].data, s_nvs[i].len);
            *inout_len = s_nvs[i].len;
            return true;
        }
    }
    return false;
}

void mock_gpio_set_level(int pin, int level) {
    if (pin >= 0 && pin < 64) s_gpio_levels[pin] = level ? 1 : 0;
}

int mock_gpio_get_level(int pin) {
    if (pin >= 0 && pin < 64) return s_gpio_levels[pin];
    return 0;
}

void mock_adc_set_mv(int channel, uint16_t mv) {
    if (channel >= 0 && channel < 16) s_adc_mv[channel] = mv;
}

uint16_t mock_adc_read_mv(int channel) {
    if (channel >= 0 && channel < 16) return s_adc_mv[channel];
    return 0;
}

void mock_set_epoch(int64_t epoch) { s_epoch = epoch; }
int64_t mock_get_epoch(void) { return s_epoch; }

void mock_record_deep_sleep(uint32_t sleep_sec) {
    s_last_sleep = sleep_sec;
    s_sleep_count++;
}

uint32_t mock_get_last_deep_sleep(void) { return s_last_sleep; }
int mock_get_deep_sleep_count(void) { return s_sleep_count; }
