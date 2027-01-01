idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES thermostat_core driver esp_timer nvs_flash mqtt
)
