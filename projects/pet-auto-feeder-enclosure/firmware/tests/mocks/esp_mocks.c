#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_event.h"
#include "esp_http_server.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_netif_sntp.h"
#include "esp_wifi.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

/* Embedded HTML symbol stubs for linking web_server.c on host */
const char _binary_index_html_start[] = "<html><body>mock</body></html>";
const char _binary_index_html_end[]   = "";

/* --- FreeRTOS Mocks --- */
static int s_dummy_sem = 1;
void vTaskDelay(TickType_t ticks) { (void)ticks; }
void vTaskDelete(TaskHandle_t handle) { (void)handle; }
BaseType_t xTaskCreate(TaskFunction_t fn, const char *name, uint32_t stack,
                       void *param, uint32_t prio, TaskHandle_t *out)
{
    (void)fn; (void)name; (void)stack; (void)param; (void)prio;
    if (out) *out = &s_dummy_sem;
    return pdPASS;
}
SemaphoreHandle_t xSemaphoreCreateMutex(void) { return &s_dummy_sem; }
BaseType_t xSemaphoreTake(SemaphoreHandle_t sem, TickType_t ticks)
{
    (void)sem; (void)ticks;
    return pdTRUE;
}
BaseType_t xSemaphoreGive(SemaphoreHandle_t sem) { (void)sem; return pdTRUE; }

/* --- In-Memory NVS Mock --- */
#define MOCK_NVS_SLOTS 16
typedef struct {
    bool   used;
    char   key[32];
    void  *data;
    size_t len;
} nvs_slot_t;

static nvs_slot_t s_nvs[MOCK_NVS_SLOTS];

void mock_nvs_reset(void)
{
    for (int i = 0; i < MOCK_NVS_SLOTS; i++) {
        free(s_nvs[i].data);
        memset(&s_nvs[i], 0, sizeof(s_nvs[i]));
    }
}

esp_err_t nvs_flash_init(void) { return ESP_OK; }
esp_err_t nvs_flash_erase(void) { mock_nvs_reset(); return ESP_OK; }
esp_err_t nvs_open(const char *ns, nvs_open_mode_t mode, nvs_handle_t *out)
{
    (void)ns; (void)mode;
    if (out) *out = 1;
    return ESP_OK;
}
esp_err_t nvs_get_blob(nvs_handle_t h, const char *key, void *out, size_t *len)
{
    (void)h;
    for (int i = 0; i < MOCK_NVS_SLOTS; i++) {
        if (s_nvs[i].used && strcmp(s_nvs[i].key, key) == 0) {
            if (!out) { *len = s_nvs[i].len; return ESP_OK; }
            if (*len < s_nvs[i].len) return ESP_ERR_INVALID_ARG;
            memcpy(out, s_nvs[i].data, s_nvs[i].len);
            *len = s_nvs[i].len;
            return ESP_OK;
        }
    }
    return ESP_ERR_NVS_NOT_FOUND;
}
esp_err_t nvs_set_blob(nvs_handle_t h, const char *key, const void *val, size_t len)
{
    (void)h;
    int free_idx = -1;
    for (int i = 0; i < MOCK_NVS_SLOTS; i++) {
        if (s_nvs[i].used && strcmp(s_nvs[i].key, key) == 0) {
            free_idx = i;
            break;
        }
        if (!s_nvs[i].used && free_idx < 0) free_idx = i;
    }
    if (free_idx < 0) return ESP_ERR_NO_MEM;
    free(s_nvs[free_idx].data);
    s_nvs[free_idx].data = malloc(len);
    if (!s_nvs[free_idx].data) return ESP_ERR_NO_MEM;
    memcpy(s_nvs[free_idx].data, val, len);
    s_nvs[free_idx].len = len;
    strncpy(s_nvs[free_idx].key, key, sizeof(s_nvs[free_idx].key) - 1);
    s_nvs[free_idx].used = true;
    return ESP_OK;
}
esp_err_t nvs_erase_key(nvs_handle_t h, const char *key)
{
    (void)h;
    for (int i = 0; i < MOCK_NVS_SLOTS; i++) {
        if (s_nvs[i].used && strcmp(s_nvs[i].key, key) == 0) {
            free(s_nvs[i].data);
            memset(&s_nvs[i], 0, sizeof(s_nvs[i]));
            return ESP_OK;
        }
    }
    return ESP_ERR_NVS_NOT_FOUND;
}
esp_err_t nvs_commit(nvs_handle_t h) { (void)h; return ESP_OK; }
void      nvs_close(nvs_handle_t h) { (void)h; }

/* --- LEDC Mock --- */
static uint32_t s_ledc_duty = 0;
static uint32_t s_ledc_updates = 0;
esp_err_t ledc_timer_config(const ledc_timer_config_t *cfg) { (void)cfg; return ESP_OK; }
esp_err_t ledc_channel_config(const ledc_channel_config_t *cfg) { (void)cfg; return ESP_OK; }
esp_err_t ledc_set_duty(ledc_mode_t mode, ledc_channel_t ch, uint32_t duty)
{
    (void)mode; (void)ch;
    s_ledc_duty = duty;
    return ESP_OK;
}
esp_err_t ledc_update_duty(ledc_mode_t mode, ledc_channel_t ch)
{
    (void)mode; (void)ch;
    s_ledc_updates++;
    return ESP_OK;
}
uint32_t mock_ledc_last_duty(void) { return s_ledc_duty; }
uint32_t mock_ledc_update_count(void) { return s_ledc_updates; }
void     mock_ledc_reset(void) { s_ledc_duty = 0; s_ledc_updates = 0; }

/* --- GPIO & ADC Mock --- */
static int s_gpio_in[40];
static int s_gpio_out[40];
static int s_adc_raw = 500;
static int s_adc_unit = 1;

void mock_gpio_reset(void)
{
    memset(s_gpio_in, 0, sizeof(s_gpio_in));
    memset(s_gpio_out, 0, sizeof(s_gpio_out));
    s_gpio_in[27] = 1; /* Active-low button idle HIGH */
}
void mock_gpio_set_input(int gpio, int level) { if (gpio >= 0 && gpio < 40) s_gpio_in[gpio] = level; }
int  mock_gpio_get_output(int gpio) { return (gpio >= 0 && gpio < 40) ? s_gpio_out[gpio] : 0; }
esp_err_t gpio_config(const gpio_config_t *cfg) { (void)cfg; return ESP_OK; }
int gpio_get_level(gpio_num_t gpio) { return (gpio >= 0 && gpio < 40) ? s_gpio_in[gpio] : 0; }
esp_err_t gpio_set_level(gpio_num_t gpio, uint32_t level)
{
    if (gpio >= 0 && gpio < 40) s_gpio_out[gpio] = (int)level;
    return ESP_OK;
}

void mock_adc_set_raw(int raw) { s_adc_raw = raw; }
esp_err_t adc_oneshot_new_unit(const adc_oneshot_unit_init_cfg_t *cfg, adc_oneshot_unit_handle_t *out)
{
    (void)cfg;
    if (out) *out = &s_adc_unit;
    return ESP_OK;
}
esp_err_t adc_oneshot_config_channel(adc_oneshot_unit_handle_t h, adc_channel_t ch, const adc_oneshot_chan_cfg_t *cfg)
{
    (void)h; (void)ch; (void)cfg;
    return ESP_OK;
}
esp_err_t adc_oneshot_read(adc_oneshot_unit_handle_t h, adc_channel_t ch, int *out_raw)
{
    (void)h; (void)ch;
    if (out_raw) *out_raw = s_adc_raw;
    return ESP_OK;
}

/* --- Event / Netif / WiFi / SNTP / HTTP Server Mocks --- */
esp_event_base_t WIFI_EVENT = "WIFI_EVENT";
esp_event_base_t IP_EVENT   = "IP_EVENT";
static int s_netif_sta = 1, s_netif_ap = 2, s_httpd = 3;

esp_err_t esp_event_loop_create_default(void) { return ESP_OK; }
esp_err_t esp_event_handler_instance_register(esp_event_base_t b, int32_t id, esp_event_handler_t h,
                                              void *a, esp_event_handler_instance_t *i)
{
    (void)b; (void)id; (void)h; (void)a; (void)i;
    return ESP_OK;
}
esp_err_t esp_read_mac(uint8_t *mac, esp_mac_type_t type)
{
    (void)type;
    uint8_t def[6] = {0x24, 0x6F, 0x28, 0x11, 0xAB, 0xCD};
    memcpy(mac, def, 6);
    return ESP_OK;
}
esp_err_t esp_netif_init(void) { return ESP_OK; }
esp_netif_t *esp_netif_create_default_wifi_sta(void) { return &s_netif_sta; }
esp_netif_t *esp_netif_create_default_wifi_ap(void)  { return &s_netif_ap; }
esp_err_t esp_netif_get_ip_info(esp_netif_t *n, esp_netif_ip_info_t *info)
{
    (void)n;
    info->ip.addr = 0x0104A8C0U; /* 192.168.4.1 */
    return ESP_OK;
}
esp_err_t esp_netif_sntp_init(const esp_sntp_config_t *c) { (void)c; return ESP_OK; }

esp_err_t esp_wifi_init(const wifi_init_config_t *c) { (void)c; return ESP_OK; }
esp_err_t esp_wifi_set_mode(wifi_mode_t m) { (void)m; return ESP_OK; }
esp_err_t esp_wifi_set_config(wifi_interface_t i, wifi_config_t *c) { (void)i; (void)c; return ESP_OK; }
esp_err_t esp_wifi_start(void) { return ESP_OK; }
esp_err_t esp_wifi_stop(void) { return ESP_OK; }
esp_err_t esp_wifi_connect(void) { return ESP_OK; }
esp_err_t esp_wifi_scan_start(const wifi_scan_config_t *c, bool b) { (void)c; (void)b; return ESP_OK; }
esp_err_t esp_wifi_scan_get_ap_records(uint16_t *num, wifi_ap_record_t *r)
{
    if (*num > 0) {
        strcpy((char *)r[0].ssid, "MakerGuild-2.4G");
        r[0].rssi = -48;
        r[0].authmode = WIFI_AUTH_WPA2_PSK;
        *num = 1;
    }
    return ESP_OK;
}
esp_err_t esp_wifi_sta_get_ap_info(wifi_ap_record_t *a)
{
    a->rssi = -52;
    return ESP_OK;
}

esp_err_t httpd_start(httpd_handle_t *h, const httpd_config_t *c) { (void)c; *h = &s_httpd; return ESP_OK; }
esp_err_t httpd_stop(httpd_handle_t h) { (void)h; return ESP_OK; }
esp_err_t httpd_register_uri_handler(httpd_handle_t h, const httpd_uri_t *u) { (void)h; (void)u; return ESP_OK; }
esp_err_t httpd_resp_set_status(httpd_req_t *r, const char *s) { (void)r; (void)s; return ESP_OK; }
esp_err_t httpd_resp_set_type(httpd_req_t *r, const char *t) { (void)r; (void)t; return ESP_OK; }
esp_err_t httpd_resp_set_hdr(httpd_req_t *r, const char *f, const char *v) { (void)r; (void)f; (void)v; return ESP_OK; }
esp_err_t httpd_resp_send(httpd_req_t *r, const char *b, ssize_t l) { (void)r; (void)b; (void)l; return ESP_OK; }
esp_err_t httpd_resp_sendstr(httpd_req_t *r, const char *s) { (void)r; (void)s; return ESP_OK; }
esp_err_t httpd_resp_send_err(httpd_req_t *r, httpd_err_code_t e, const char *m) { (void)r; (void)e; (void)m; return ESP_OK; }
int httpd_req_recv(httpd_req_t *r, char *b, size_t l) { (void)r; (void)b; (void)l; return 0; }
esp_err_t httpd_req_get_hdr_value_str(httpd_req_t *r, const char *f, char *v, size_t s) { (void)r; (void)f; (void)v; (void)s; return ESP_ERR_NOT_FOUND; }
esp_err_t httpd_req_get_url_query_str(httpd_req_t *r, char *b, size_t s) { (void)r; (void)b; (void)s; return ESP_ERR_NOT_FOUND; }
esp_err_t httpd_query_key_value(const char *q, const char *k, char *v, size_t s) { (void)q; (void)k; (void)v; (void)s; return ESP_ERR_NOT_FOUND; }
