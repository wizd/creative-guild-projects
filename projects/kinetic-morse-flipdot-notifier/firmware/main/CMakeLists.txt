idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES morsedot_core morsedot_hal nvs_flash esp_wifi esp_event esp_netif
)
