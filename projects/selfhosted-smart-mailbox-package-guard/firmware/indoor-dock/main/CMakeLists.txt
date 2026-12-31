idf_component_register(
    SRCS
        "app_main.c"
        "servo_led.c"
        "hub_bridge.c"
    INCLUDE_DIRS "."
    REQUIRES common driver esp_wifi esp_http_client nvs_flash esp_netif esp_event
)
