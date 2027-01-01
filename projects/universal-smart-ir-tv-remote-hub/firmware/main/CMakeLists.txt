idf_component_register(
    SRCS
        "app_main.cpp"
        "ir_rmt_driver.cpp"
        "sht40_driver.cpp"
        "mqtt_ha_discovery.cpp"
        "http_rest_api.cpp"
    INCLUDE_DIRS "."
    REQUIRES ir_protocols ir_hub_core driver esp_http_server mqtt nvs_flash esp_wifi esp_netif esp_event json
)
