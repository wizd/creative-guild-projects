idf_component_register(
    SRCS "src/led_strip_ws2812.c"
    INCLUDE_DIRS "include"
    REQUIRES driver clock_core
)
