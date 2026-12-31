idf_component_register(
    SRCS
        "main.c"
        "hal_lcd_cam_capture.c"
        "net_servers.c"
    INCLUDE_DIRS "."
    REQUIRES airprobe_core esp_wifi esp_http_server esp_adc driver nvs_flash esp_netif esp_event
)
