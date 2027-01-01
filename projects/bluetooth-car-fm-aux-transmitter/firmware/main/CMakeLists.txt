idf_component_register(
    SRCS "app_main.c"
    INCLUDE_DIRS "."
    REQUIRES fmlink_core nvs_flash bt driver esp_adc
)
