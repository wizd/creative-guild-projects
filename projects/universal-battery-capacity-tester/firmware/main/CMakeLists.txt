idf_component_register(
    SRCS
        "app_main.cpp"
        "cellcheck_algo.cpp"
        "cellcheck_protocol.cpp"
        "hal_esp32c3.cpp"
    INCLUDE_DIRS "."
    REQUIRES driver esp_adc esp_timer
)
