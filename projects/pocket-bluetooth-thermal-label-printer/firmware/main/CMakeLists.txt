idf_component_register(
    SRCS
        "main.c"
        "hal_tph_spi.c"
        "ble_gatt_service.c"
    INCLUDE_DIRS "."
    REQUIRES labelsnp_core driver esp_adc esp_timer bt nvs_flash
)
