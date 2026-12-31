idf_component_register(
    SRCS "main.c" "board.c" "display.c" "ring.c" "net.c" "web.c" "store.c"
    INCLUDE_DIRS "."
    PRIV_REQUIRES pomo_core nvs_flash esp_driver_gpio esp_driver_i2c esp_driver_rmt esp_driver_ledc
                  esp_lcd esp_adc esp_wifi esp_eth esp_netif esp_http_server esp_timer esp_app_format
    EMBED_TXTFILES "web/index.html")
