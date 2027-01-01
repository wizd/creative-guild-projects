idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "."
    REQUIRES roast_core driver esp_timer nvs_flash esp_wifi esp_http_server bt
)
