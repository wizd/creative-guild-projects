#ifndef ESP_SNTP_H_STUB
#define ESP_SNTP_H_STUB
typedef enum { ESP_SNTP_OPMODE_POLL = 0 } esp_sntp_operatingmode_t;
void esp_sntp_setoperatingmode(esp_sntp_operatingmode_t mode);
void esp_sntp_setservername(uint8_t idx, const char *server);
void esp_sntp_init(void);
#endif
