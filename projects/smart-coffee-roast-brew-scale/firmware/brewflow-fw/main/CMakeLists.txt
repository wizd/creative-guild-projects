idf_component_register(
    SRCS
        "app_main.cpp"
        "hx711_driver.cpp"
        "oled_ssd1306.cpp"
        "ble_gatt_server.cpp"
        "ws_telemetry.cpp"
    INCLUDE_DIRS "."
    REQUIRES brewflow_core driver esp_adc esp_wifi esp_event nvs_flash bt esp_websocket_client
)
