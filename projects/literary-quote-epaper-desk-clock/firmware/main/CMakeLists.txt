idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES quote_store epd_layout epd_driver rtc_ds3231 encoder_input power_mgr wifi_portal nvs_flash spiffs driver
)
