idf_component_register(
    SRCS
        "app_main.c"
        "vl53l0x_min.c"
        "transport.c"
    INCLUDE_DIRS "."
    REQUIRES common driver esp_adc esp_wifi esp_http_client mqtt nvs_flash esp_netif esp_event
)
