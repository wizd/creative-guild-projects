idf_component_register(
    SRCS "app_main.c"
    INCLUDE_DIRS "."
    REQUIRES quadmic_dsp quadmic_protocol quadmic_hal quadmic_uac
)
