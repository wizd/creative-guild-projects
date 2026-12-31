idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES mmwave_parser sleep_engine circadian_led touch_ctrl driver esp_adc esp_http_server nvs_flash esp_wifi esp_netif
)
