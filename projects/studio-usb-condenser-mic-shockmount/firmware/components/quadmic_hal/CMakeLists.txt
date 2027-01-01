idf_component_register(
    SRCS "src/quadmic_hal.c"
    INCLUDE_DIRS "include" "../../main"
    REQUIRES driver quadmic_protocol
)
