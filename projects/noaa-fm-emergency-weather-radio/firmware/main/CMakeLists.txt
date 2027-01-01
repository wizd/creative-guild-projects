idf_component_register(
    SRCS "app_main.cpp" "board_hal_esp32c3.cpp"
    INCLUDE_DIRS "."
    REQUIRES solaralert_core driver esp_adc nvs_flash
)
