idf_component_register(
    SRCS "main.cpp" "pocketmeter_core.cpp"
    INCLUDE_DIRS "."
    REQUIRES driver esp_timer nvs_flash bt
)
