idf_component_register(
    SRCS "app_main.c"
    INCLUDE_DIRS "."
    REQUIRES ng_core esp_http_server esp_wifi nvs_flash driver esp_netif esp_adc
)
