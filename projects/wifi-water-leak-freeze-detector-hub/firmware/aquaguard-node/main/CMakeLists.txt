idf_component_register(
    SRCS "app_main.c"
    INCLUDE_DIRS "."
    REQUIRES aquaguard_core driver esp_wifi esp_http_client nvs_flash esp_adc esp_timer
)
