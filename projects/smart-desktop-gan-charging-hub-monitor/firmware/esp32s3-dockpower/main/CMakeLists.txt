idf_component_register(
    SRCS
        "app_main.cpp"
        "drivers.cpp"
    INCLUDE_DIRS "."
    REQUIRES power_engine driver esp_adc esp_http_client
)
