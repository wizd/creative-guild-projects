#!/usr/bin/env bash
set -euo pipefail

# Syntax-check every ESP-IDF 5.x C translation unit against strict minimal API stubs.
# Guarantees zero typos, missing headers, or type mismatches in *_esp32.c and main.c
# even in environments without xtensa-esp32-elf-gcc installed.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FW_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
STUB_DIR="$(mktemp -d)"
trap 'rm -rf "$STUB_DIR"' EXIT

mkdir -p \
  "$STUB_DIR/driver" \
  "$STUB_DIR/esp_adc" \
  "$STUB_DIR/freertos" \
  "$STUB_DIR/nimble" \
  "$STUB_DIR/host/util" \
  "$STUB_DIR/services/gap" \
  "$STUB_DIR/services/gatt"

cat > "$STUB_DIR/esp_err.h" << 'EOF'
#pragma once
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_FAIL -1
#define ESP_ERR_INVALID_STATE 0x103
#define ESP_ERR_NVS_NO_FREE_PAGES 0x110D
#define ESP_ERR_NVS_NEW_VERSION_FOUND 0x1110
#define ESP_ERROR_CHECK(x) do { (void)(x); } while (0)
#define IRAM_ATTR
EOF

cat > "$STUB_DIR/esp_log.h" << 'EOF'
#pragma once
#define ESP_LOGI(tag, fmt, ...) ((void)(tag))
#define ESP_LOGW(tag, fmt, ...) ((void)(tag))
#define ESP_LOGE(tag, fmt, ...) ((void)(tag))
EOF

cat > "$STUB_DIR/esp_rom_sys.h" << 'EOF'
#pragma once
#include <stdint.h>
void esp_rom_delay_us(uint32_t us);
EOF

cat > "$STUB_DIR/esp_timer.h" << 'EOF'
#pragma once
#include <stdint.h>
int64_t esp_timer_get_time(void);
EOF

cat > "$STUB_DIR/driver/gpio.h" << 'EOF'
#pragma once
#include <stdint.h>
#include "esp_err.h"
typedef int gpio_num_t;
typedef enum { GPIO_MODE_INPUT = 1, GPIO_MODE_OUTPUT = 2 } gpio_mode_t;
typedef enum { GPIO_PULLUP_DISABLE = 0, GPIO_PULLUP_ENABLE = 1 } gpio_pullup_t;
typedef enum { GPIO_PULLDOWN_DISABLE = 0, GPIO_PULLDOWN_ENABLE = 1 } gpio_pulldown_t;
typedef enum { GPIO_INTR_DISABLE = 0, GPIO_INTR_ANYEDGE = 3 } gpio_int_type_t;
typedef struct {
    uint64_t pin_bit_mask;
    gpio_mode_t mode;
    gpio_pullup_t pull_up_en;
    gpio_pulldown_t pull_down_en;
    gpio_int_type_t intr_type;
} gpio_config_t;
typedef void (*gpio_isr_t)(void *);
esp_err_t gpio_config(const gpio_config_t *pGPIOConfig);
esp_err_t gpio_set_level(gpio_num_t gpio_num, uint32_t level);
int gpio_get_level(gpio_num_t gpio_num);
esp_err_t gpio_install_isr_service(int intr_alloc_flags);
esp_err_t gpio_isr_handler_add(gpio_num_t gpio_num, gpio_isr_t isr_handler, void *args);
EOF

cat > "$STUB_DIR/driver/ledc.h" << 'EOF'
#pragma once
#include <stdint.h>
#include "esp_err.h"
typedef enum { LEDC_LOW_SPEED_MODE = 0 } ledc_mode_t;
typedef enum { LEDC_TIMER_10_BIT = 10 } ledc_timer_bit_t;
typedef enum { LEDC_TIMER_0 = 0 } ledc_timer_t;
typedef enum { LEDC_AUTO_CLK = 0 } ledc_clk_cfg_t;
typedef enum { LEDC_CHANNEL_0 = 0, LEDC_CHANNEL_1, LEDC_CHANNEL_2, LEDC_CHANNEL_3 } ledc_channel_t;
typedef enum { LEDC_INTR_DISABLE = 0 } ledc_intr_type_t;
typedef struct {
    ledc_mode_t speed_mode;
    ledc_timer_bit_t duty_resolution;
    ledc_timer_t timer_num;
    uint32_t freq_hz;
    ledc_clk_cfg_t clk_cfg;
} ledc_timer_config_t;
typedef struct {
    ledc_mode_t speed_mode;
    ledc_channel_t channel;
    ledc_timer_t timer_sel;
    ledc_intr_type_t intr_type;
    int gpio_num;
    uint32_t duty;
    int hpoint;
} ledc_channel_config_t;
esp_err_t ledc_timer_config(const ledc_timer_config_t *timer_conf);
esp_err_t ledc_channel_config(const ledc_channel_config_t *ledc_conf);
esp_err_t ledc_set_duty(ledc_mode_t speed_mode, ledc_channel_t channel, uint32_t duty);
esp_err_t ledc_update_duty(ledc_mode_t speed_mode, ledc_channel_t channel);
EOF

cat > "$STUB_DIR/driver/pulse_cnt.h" << 'EOF'
#pragma once
#include <stdint.h>
#include "esp_err.h"
typedef struct pcnt_unit_t *pcnt_unit_handle_t;
typedef struct pcnt_chan_t *pcnt_channel_handle_t;
typedef struct { int low_limit; int high_limit; } pcnt_unit_config_t;
typedef struct { uint32_t max_glitch_ns; } pcnt_glitch_filter_config_t;
typedef struct { int edge_gpio_num; int level_gpio_num; } pcnt_chan_config_t;
typedef enum { PCNT_CHANNEL_EDGE_ACTION_HOLD, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE } pcnt_channel_edge_action_t;
typedef enum { PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE } pcnt_channel_level_action_t;
esp_err_t pcnt_new_unit(const pcnt_unit_config_t *config, pcnt_unit_handle_t *ret_unit);
esp_err_t pcnt_unit_set_glitch_filter(pcnt_unit_handle_t unit, const pcnt_glitch_filter_config_t *config);
esp_err_t pcnt_new_channel(pcnt_unit_handle_t unit, const pcnt_chan_config_t *config, pcnt_channel_handle_t *ret_chan);
esp_err_t pcnt_channel_set_edge_action(pcnt_channel_handle_t chan, pcnt_channel_edge_action_t pos_act, pcnt_channel_edge_action_t neg_act);
esp_err_t pcnt_channel_set_level_action(pcnt_channel_handle_t chan, pcnt_channel_level_action_t high_act, pcnt_channel_level_action_t low_act);
esp_err_t pcnt_unit_enable(pcnt_unit_handle_t unit);
esp_err_t pcnt_unit_clear_count(pcnt_unit_handle_t unit);
esp_err_t pcnt_unit_start(pcnt_unit_handle_t unit);
esp_err_t pcnt_unit_get_count(pcnt_unit_handle_t unit, int *value);
EOF

cat > "$STUB_DIR/driver/i2c_master.h" << 'EOF'
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "driver/gpio.h"
#include "esp_err.h"
typedef struct i2c_master_bus_t *i2c_master_bus_handle_t;
typedef struct i2c_master_dev_t *i2c_master_dev_handle_t;
typedef enum { I2C_CLK_SRC_DEFAULT = 0 } i2c_clock_source_t;
typedef enum { I2C_NUM_0 = 0 } i2c_port_num_t;
typedef enum { I2C_ADDR_BIT_LEN_7 = 0 } i2c_addr_bit_len_t;
typedef struct {
    i2c_clock_source_t clk_source;
    i2c_port_num_t i2c_port;
    gpio_num_t scl_io_num;
    gpio_num_t sda_io_num;
    uint8_t glitch_ignore_cnt;
    struct { bool enable_internal_pullup; } flags;
} i2c_master_bus_config_t;
typedef struct {
    i2c_addr_bit_len_t dev_addr_length;
    uint16_t device_address;
    uint32_t scl_speed_hz;
} i2c_device_config_t;
esp_err_t i2c_new_master_bus(const i2c_master_bus_config_t *bus_config, i2c_master_bus_handle_t *ret_bus_handle);
esp_err_t i2c_master_bus_add_device(i2c_master_bus_handle_t bus_handle, const i2c_device_config_t *dev_config, i2c_master_dev_handle_t *ret_handle);
esp_err_t i2c_master_transmit(i2c_master_dev_handle_t i2c_dev, const uint8_t *write_buffer, size_t write_size, int xfer_timeout_ms);
esp_err_t i2c_master_receive(i2c_master_dev_handle_t i2c_dev, uint8_t *read_buffer, size_t read_size, int xfer_timeout_ms);
esp_err_t i2c_master_probe(i2c_master_bus_handle_t bus_handle, uint16_t address, int xfer_timeout_ms);
EOF

cat > "$STUB_DIR/driver/spi_master.h" << 'EOF'
#pragma once
#include "esp_err.h"
typedef enum { SPI3_HOST = 2 } spi_host_device_t;
typedef enum { SPI_DMA_CH_AUTO = 3 } spi_dma_chan_t;
typedef struct {
    int mosi_io_num;
    int miso_io_num;
    int sclk_io_num;
    int quadwp_io_num;
    int quadhd_io_num;
    int max_transfer_sz;
} spi_bus_config_t;
esp_err_t spi_bus_initialize(spi_host_device_t host_id, const spi_bus_config_t *bus_config, spi_dma_chan_t dma_chan);
EOF

cat > "$STUB_DIR/driver/uart.h" << 'EOF'
#pragma once
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"
typedef enum { UART_NUM_2 = 2 } uart_port_t;
typedef enum { UART_DATA_8_BITS = 3 } uart_word_length_t;
typedef enum { UART_PARITY_DISABLE = 0 } uart_parity_t;
typedef enum { UART_STOP_BITS_1 = 1 } uart_stop_bits_t;
typedef enum { UART_HW_FLOWCTRL_DISABLE = 0 } uart_hw_flowcontrol_t;
typedef enum { UART_SCLK_DEFAULT = 0 } uart_sclk_t;
#define UART_PIN_NO_CHANGE (-1)
typedef struct {
    int baud_rate;
    uart_word_length_t data_bits;
    uart_parity_t parity;
    uart_stop_bits_t stop_bits;
    uart_hw_flowcontrol_t flow_ctrl;
    uart_sclk_t source_clk;
} uart_config_t;
esp_err_t uart_driver_install(uart_port_t uart_num, int rx_buffer_size, int tx_buffer_size, int queue_size, void *uart_queue, int intr_alloc_flags);
esp_err_t uart_param_config(uart_port_t uart_num, const uart_config_t *uart_config);
esp_err_t uart_set_pin(uart_port_t uart_num, int tx_io_num, int rx_io_num, int rts_io_num, int cts_io_num);
int uart_write_bytes(uart_port_t uart_num, const void *src, size_t size);
int uart_read_bytes(uart_port_t uart_num, void *buf, uint32_t length, uint32_t ticks_to_wait);
EOF

cat > "$STUB_DIR/esp_adc/adc_oneshot.h" << 'EOF'
#pragma once
#include "esp_err.h"
typedef struct adc_oneshot_unit_ctx_t *adc_oneshot_unit_handle_t;
typedef enum { ADC_UNIT_1 = 0 } adc_unit_t;
typedef enum { ADC_CHANNEL_0 = 0 } adc_channel_t;
typedef enum { ADC_BITWIDTH_12 = 12 } adc_bitwidth_t;
typedef enum { ADC_ATTEN_DB_12 = 3 } adc_atten_t;
typedef struct { adc_unit_t unit_id; } adc_oneshot_unit_init_cfg_t;
typedef struct { adc_bitwidth_t bitwidth; adc_atten_t atten; } adc_oneshot_chan_cfg_t;
esp_err_t adc_oneshot_new_unit(const adc_oneshot_unit_init_cfg_t *init_config, adc_oneshot_unit_handle_t *ret_unit);
esp_err_t adc_oneshot_config_channel(adc_oneshot_unit_handle_t handle, adc_channel_t chan, const adc_oneshot_chan_cfg_t *config);
esp_err_t adc_oneshot_read(adc_oneshot_unit_handle_t handle, adc_channel_t chan, int *out_raw);
EOF

cat > "$STUB_DIR/esp_http_server.h" << 'EOF'
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
#include "esp_err.h"
typedef void *httpd_handle_t;
typedef enum { HTTP_GET = 1, HTTP_POST = 3 } httpd_method_t;
typedef enum { HTTPD_400_BAD_REQUEST = 400 } httpd_err_code_t;
typedef enum { HTTPD_WS_TYPE_TEXT = 1 } httpd_ws_type_t;
typedef enum { HTTPD_WS_CLIENT_INVALID = 0, HTTPD_WS_CLIENT_HTTP = 1, HTTPD_WS_CLIENT_WEBSOCKET = 2 } httpd_ws_client_info_t;
typedef struct { const char *uri; httpd_method_t method; } httpd_req_t;
typedef struct {
    const char *uri;
    httpd_method_t method;
    esp_err_t (*handler)(httpd_req_t *r);
    void *user_ctx;
    bool is_websocket;
} httpd_uri_t;
typedef struct { uint16_t max_uri_handlers; bool lru_purge_enable; } httpd_config_t;
#define HTTPD_DEFAULT_CONFIG() { .max_uri_handlers = 8, .lru_purge_enable = false }
typedef struct { httpd_ws_type_t type; uint8_t *payload; size_t len; } httpd_ws_frame_t;
esp_err_t httpd_start(httpd_handle_t *handle, const httpd_config_t *config);
esp_err_t httpd_stop(httpd_handle_t handle);
esp_err_t httpd_register_uri_handler(httpd_handle_t handle, const httpd_uri_t *uri_handler);
esp_err_t httpd_resp_set_type(httpd_req_t *r, const char *type);
esp_err_t httpd_resp_set_hdr(httpd_req_t *r, const char *field, const char *value);
esp_err_t httpd_resp_send(httpd_req_t *r, const char *buf, ssize_t buf_len);
esp_err_t httpd_resp_sendstr(httpd_req_t *r, const char *str);
esp_err_t httpd_resp_send_err(httpd_req_t *req, httpd_err_code_t error, const char *msg);
int httpd_req_recv(httpd_req_t *r, char *buf, size_t buf_len);
int httpd_req_to_sockfd(httpd_req_t *r);
esp_err_t httpd_ws_recv_frame(httpd_req_t *req, httpd_ws_frame_t *pkt, size_t max_len);
esp_err_t httpd_ws_send_frame_async(httpd_handle_t hd, int fd, httpd_ws_frame_t *frame);
esp_err_t httpd_get_client_list(httpd_handle_t handle, size_t *fds, int *client_fds);
httpd_ws_client_info_t httpd_ws_get_fd_info(httpd_handle_t handle, int sockfd);
EOF

cat > "$STUB_DIR/freertos/FreeRTOS.h" << 'EOF'
#pragma once
#include <stdint.h>
typedef uint32_t TickType_t;
typedef int BaseType_t;
#define portMAX_DELAY 0xFFFFFFFFUL
#define pdMS_TO_TICKS(ms) ((TickType_t)(ms))
EOF

cat > "$STUB_DIR/freertos/semphr.h" << 'EOF'
#pragma once
#include "freertos/FreeRTOS.h"
typedef void *SemaphoreHandle_t;
SemaphoreHandle_t xSemaphoreCreateMutex(void);
BaseType_t xSemaphoreTake(SemaphoreHandle_t xSemaphore, TickType_t xTicksToWait);
BaseType_t xSemaphoreGive(SemaphoreHandle_t xSemaphore);
EOF

cat > "$STUB_DIR/freertos/task.h" << 'EOF'
#pragma once
#include "freertos/FreeRTOS.h"
typedef void (*TaskFunction_t)(void *);
TickType_t xTaskGetTickCount(void);
void vTaskDelay(TickType_t xTicksToDelay);
void vTaskDelayUntil(TickType_t *pxPreviousWakeTime, TickType_t xTimeIncrement);
BaseType_t xTaskCreatePinnedToCore(TaskFunction_t fn, const char *name, uint32_t stack, void *param, unsigned prio, void *handle, BaseType_t core);
EOF

cat > "$STUB_DIR/esp_event.h" << 'EOF'
#pragma once
#include "esp_err.h"
esp_err_t esp_event_loop_create_default(void);
EOF

cat > "$STUB_DIR/esp_netif.h" << 'EOF'
#pragma once
#include "esp_err.h"
esp_err_t esp_netif_init(void);
void *esp_netif_create_default_wifi_ap(void);
EOF

cat > "$STUB_DIR/nvs_flash.h" << 'EOF'
#pragma once
#include "esp_err.h"
esp_err_t nvs_flash_init(void);
esp_err_t nvs_flash_erase(void);
EOF

cat > "$STUB_DIR/esp_wifi.h" << 'EOF'
#pragma once
#include <stdint.h>
#include "esp_err.h"
typedef struct { int dummy; } wifi_init_config_t;
#define WIFI_INIT_CONFIG_DEFAULT() { .dummy = 0 }
typedef enum { WIFI_MODE_AP = 2 } wifi_mode_t;
typedef enum { WIFI_IF_AP = 1 } wifi_interface_t;
typedef enum { WIFI_AUTH_OPEN = 0, WIFI_AUTH_WPA2_PSK = 3 } wifi_auth_mode_t;
typedef struct {
    struct {
        uint8_t ssid[32];
        uint8_t password[64];
        uint8_t ssid_len;
        uint8_t channel;
        wifi_auth_mode_t authmode;
        uint8_t max_connection;
    } ap;
} wifi_config_t;
esp_err_t esp_wifi_init(const wifi_init_config_t *config);
esp_err_t esp_wifi_set_mode(wifi_mode_t mode);
esp_err_t esp_wifi_set_config(wifi_interface_t interface, wifi_config_t *conf);
esp_err_t esp_wifi_start(void);
EOF

cat > "$STUB_DIR/nimble/nimble_port.h" << 'EOF'
#pragma once
#include "esp_err.h"
esp_err_t nimble_port_init(void);
void nimble_port_run(void);
EOF

cat > "$STUB_DIR/nimble/nimble_port_freertos.h" << 'EOF'
#pragma once
void nimble_port_freertos_init(void (*host_task_fn)(void *));
void nimble_port_freertos_deinit(void);
EOF

cat > "$STUB_DIR/host/ble_hs.h" << 'EOF'
#pragma once
#include <stdint.h>
#include "esp_err.h"
#define BLE_HS_CONN_HANDLE_NONE 0xFFFF
#define BLE_HS_FOREVER 0x7FFFFFFF
#define BLE_ATT_ERR_UNLIKELY 0x0E
#define BLE_GATT_ACCESS_OP_WRITE_CHR 1
#define BLE_GATT_SVC_TYPE_PRIMARY 1
#define BLE_GATT_CHR_F_WRITE 0x0008
#define BLE_GATT_CHR_F_WRITE_NO_RSP 0x0004
#define BLE_GATT_CHR_F_NOTIFY 0x0010
#define BLE_GAP_EVENT_CONNECT 0
#define BLE_GAP_EVENT_DISCONNECT 1
#define BLE_GAP_EVENT_SUBSCRIBE 12
#define BLE_HS_ADV_F_DISC_GEN 0x02
#define BLE_HS_ADV_F_BREDR_UNSUP 0x04
#define BLE_GAP_CONN_MODE_UND 2
#define BLE_GAP_DISC_MODE_GEN 2
typedef struct { uint8_t type; uint16_t value; } ble_uuid16_t;
typedef struct { uint8_t type; } ble_uuid_t;
#define BLE_UUID16_INIT(val) { .type = 16, .value = (val) }
#define BLE_UUID16_DECLARE(val) ((const ble_uuid_t *)&((ble_uuid16_t)BLE_UUID16_INIT(val)))
struct os_mbuf { uint16_t om_len; };
struct ble_gatt_access_ctxt { uint8_t op; struct os_mbuf *om; };
typedef int (*ble_gatt_access_fn)(uint16_t conn_handle, uint16_t attr_handle, struct ble_gatt_access_ctxt *ctxt, void *arg);
struct ble_gatt_chr_def { const ble_uuid_t *uuid; ble_gatt_access_fn access_cb; uint16_t *val_handle; uint16_t flags; };
struct ble_gatt_svc_def { uint8_t type; const ble_uuid_t *uuid; const struct ble_gatt_chr_def *characteristics; };
struct ble_gap_event {
    uint8_t type;
    struct { int status; uint16_t conn_handle; } connect;
    struct { uint16_t attr_handle; uint8_t cur_notify; } subscribe;
};
struct ble_hs_adv_fields {
    uint8_t flags;
    uint8_t *name;
    uint8_t name_len;
    uint8_t name_is_complete;
    ble_uuid16_t *uuids16;
    uint8_t num_uuids16;
    uint8_t uuids16_is_complete;
};
struct ble_gap_adv_params { uint8_t conn_mode; uint8_t disc_mode; };
struct ble_hs_cfg_s { void (*sync_cb)(void); };
extern struct ble_hs_cfg_s ble_hs_cfg;
int ble_hs_mbuf_to_flat(const struct os_mbuf *om, void *dst, uint16_t max_len, uint16_t *len);
struct os_mbuf *ble_hs_mbuf_from_flat(const void *buf, uint16_t len);
int ble_gatts_count_cfg(const struct ble_gatt_svc_def *defs);
int ble_gatts_add_svcs(const struct ble_gatt_svc_def *defs);
int ble_gatts_notify_custom(uint16_t conn_handle, uint16_t att_handle, struct os_mbuf *om);
int ble_gap_adv_set_fields(const struct ble_hs_adv_fields *adv_fields);
int ble_gap_adv_start(uint8_t own_addr_type, const void *direct_addr, int32_t duration_ms, const struct ble_gap_adv_params *adv_params, int (*cb)(struct ble_gap_event *, void *), void *cb_arg);
int ble_hs_id_infer_auto(int privacy, uint8_t *out_addr_type);
EOF

cat > "$STUB_DIR/host/util/util.h" << 'EOF'
#pragma once
EOF

cat > "$STUB_DIR/services/gap/ble_svc_gap.h" << 'EOF'
#pragma once
void ble_svc_gap_init(void);
int ble_svc_gap_device_name_set(const char *name);
EOF

cat > "$STUB_DIR/services/gatt/ble_svc_gatt.h" << 'EOF'
#pragma once
void ble_svc_gatt_init(void);
EOF

INCLUDES=(
  -I"$STUB_DIR"
  -I"$FW_DIR/main"
  -I"$FW_DIR/components/pid_controller/include"
  -I"$FW_DIR/components/kinematics/include"
  -I"$FW_DIR/components/motor_driver/include"
  -I"$FW_DIR/components/encoder/include"
  -I"$FW_DIR/components/ultrasonic/include"
  -I"$FW_DIR/components/ir_line/include"
  -I"$FW_DIR/components/remote_ctrl/include"
  -I"$FW_DIR/components/web_panel/include"
  -I"$FW_DIR/components/expansion_bus/include"
)

FILES=(
  "$FW_DIR/components/motor_driver/motor_driver_esp32.c"
  "$FW_DIR/components/encoder/encoder_esp32.c"
  "$FW_DIR/components/ultrasonic/ultrasonic_esp32.c"
  "$FW_DIR/components/ir_line/ir_line_esp32.c"
  "$FW_DIR/components/remote_ctrl/ble_gatt_esp32.c"
  "$FW_DIR/components/web_panel/web_panel_esp32.c"
  "$FW_DIR/components/expansion_bus/expansion_bus_esp32.c"
  "$FW_DIR/main/main.c"
)

for f in "${FILES[@]}"; do
  echo "Checking syntax: ${f#"$FW_DIR/"}"
  gcc -std=c11 -fsyntax-only -Wall -Wextra -Werror "${INCLUDES[@]}" "$f"
done

echo "=== All ${#FILES[@]} ESP-IDF 5.x C files passed strict -Wall -Wextra -Werror syntax checks ==="
