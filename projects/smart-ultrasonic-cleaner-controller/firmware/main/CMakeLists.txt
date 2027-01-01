idf_component_register(
    SRCS
        "app_main.c"
        "recipes.c"
        "pid_heater.c"
        "safety_interlock.c"
        "controller_fsm.c"
        "oled_ui.c"
    INCLUDE_DIRS "."
)
