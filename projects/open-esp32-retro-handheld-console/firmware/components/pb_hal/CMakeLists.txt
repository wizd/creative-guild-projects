idf_component_register(
    SRCS "hal_esp32s3.cpp"
    INCLUDE_DIRS "."
    REQUIRES driver esp_adc fatfs sdmmc
)
