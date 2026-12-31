idf_component_register(
    SRCS "web_panel_esp32.c"
    INCLUDE_DIRS "include"
    REQUIRES esp_http_server remote_ctrl
    EMBED_TXTFILES "www/index.html" "www/style.css" "www/app.js"
)
