idf_component_register(
    SRCS
        "rmt_led_driver.cpp"
        "inmp441_mic.cpp"
        "sync_transport.cpp"
        "main.cpp"
    INCLUDE_DIRS "."
    REQUIRES biassync_core driver esp_wifi esp_netif esp_http_server nvs_flash lwip
)
target_compile_features(${COMPONENT_LIB} PRIVATE cxx_std_17)
