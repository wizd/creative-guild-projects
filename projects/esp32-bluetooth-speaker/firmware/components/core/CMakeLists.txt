idf_component_register(SRCS "button_fsm.c" "battery.c" "volume.c" "pattern.c" "reconnect.c" "canvas.c" "screen.c"
                       INCLUDE_DIRS "include")
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
