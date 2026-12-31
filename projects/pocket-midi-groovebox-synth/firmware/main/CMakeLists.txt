idf_component_register(
    SRCS
        "app_main.c"
        "dsp_engine.c"
        "sequencer.c"
        "sysex_patch.c"
        "oled_ui.c"
        "hw_drivers.c"
    INCLUDE_DIRS "."
    REQUIRES driver esp_adc
)
