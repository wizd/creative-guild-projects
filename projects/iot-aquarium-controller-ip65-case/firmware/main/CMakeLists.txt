idf_component_register(
    SRCS "app_main.c"
    INCLUDE_DIRS "."
    REQUIRES nvs_flash aquarium_hal ds18b20 ph_sensor aquarium_ctrl wifi_ntp web_server
)
