idf_component_register(
    SRCS "src/wifi_ntp.c"
    INCLUDE_DIRS "include"
    REQUIRES esp_wifi esp_netif esp_event nvs_flash lwip aquarium_ctrl
)
