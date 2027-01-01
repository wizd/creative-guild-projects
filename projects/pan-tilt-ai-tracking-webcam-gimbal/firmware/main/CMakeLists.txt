idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES trackcam_core driver nvs_flash esp_timer
)
