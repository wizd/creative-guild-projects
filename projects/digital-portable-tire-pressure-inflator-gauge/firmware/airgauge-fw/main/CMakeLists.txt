idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES airgauge_core driver esp_adc nvs_flash esp_timer
)
