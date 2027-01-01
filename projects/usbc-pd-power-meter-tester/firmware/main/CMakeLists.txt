idf_component_register(
    SRCS "app_main.cpp"
    INCLUDE_DIRS "." "drivers"
    REQUIRES driver esp_timer wattmeter_core
)
