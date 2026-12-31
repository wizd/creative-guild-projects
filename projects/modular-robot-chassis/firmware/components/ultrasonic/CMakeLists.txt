idf_component_register(
    SRCS "ultrasonic.c" "ultrasonic_esp32.c"
    INCLUDE_DIRS "include"
    REQUIRES driver esp_timer
)
