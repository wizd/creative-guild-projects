idf_component_register(SRCS "main.c" "app_events.c" "audio_out.c" "bt_audio.c" "buttons.c" "indicators.c" "power.c"
                            "oled.c" "settings.c" "selftest.c"
                       INCLUDE_DIRS "."
                       EMBED_FILES "../assets/font.bin"
                       REQUIRES core bt nvs_flash esp_driver_i2s esp_driver_i2c esp_driver_gpio esp_adc esp_ringbuf
                                esp_timer)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
