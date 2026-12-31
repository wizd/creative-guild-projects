idf_component_register(
    SRCS
        "app_main.cpp"
        "icm42688.cpp"
        "led_halo.cpp"
        "transports.cpp"
    INCLUDE_DIRS "."
    REQUIRES pipo_core driver esp_adc esp_wifi esp_netif nvs_flash bt
)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
