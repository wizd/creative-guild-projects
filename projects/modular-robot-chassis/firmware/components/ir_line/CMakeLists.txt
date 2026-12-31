idf_component_register(
    SRCS "ir_line.c" "ir_line_esp32.c"
    INCLUDE_DIRS "include"
    REQUIRES driver pid_controller
)
