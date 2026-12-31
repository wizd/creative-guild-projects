idf_component_register(
    SRCS
        "stepper_driver.cpp"
        "led_pwm.cpp"
        "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES zensand_core driver esp_http_server esp_timer nvs_flash esp_wifi esp_netif spiffs
)
