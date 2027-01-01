idf_component_register(
    SRCS "main.cpp"
    INCLUDE_DIRS "."
    REQUIRES streamkey_core driver esp_lcd esp_timer nvs_flash
)
