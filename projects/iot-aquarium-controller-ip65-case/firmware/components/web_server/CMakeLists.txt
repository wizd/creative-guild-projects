idf_component_register(
    SRCS "src/api_router.c" "src/web_server.c"
    INCLUDE_DIRS "include"
    REQUIRES esp_http_server aquarium_ctrl wifi_ntp
)
