set(srcs main.c events.c settings.c link.c setup_page.c power.c calibrate.c)
if(CONFIG_BOARD_QEMU)
    list(APPEND srcs platform_qemu.c)
else()
    list(APPEND srcs display.c touch.c wifi.c)
endif()

set(assets ../components/board_ui/assets)
idf_component_register(
    SRCS ${srcs}
    PRIV_REQUIRES bootloader_support board_core board_ui nvs_flash esp_wifi esp_eth esp_lcd esp_http_server esp_timer
                  mbedtls esp_driver_gpio esp_driver_spi esp_driver_uart
    EMBED_FILES ${assets}/font12.bin ${assets}/font16.bin ${assets}/font20.bin ${assets}/font48.bin
                ${assets}/icons.bin)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wno-unused-parameter)
