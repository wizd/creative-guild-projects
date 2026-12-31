idf_component_register(SRCS "i2c_bus.c" "bme280.c" "bh1750.c" "pms5003.c" "sh1106.c" "encoder.c"
                       INCLUDE_DIRS "include"
                       REQUIRES envcore esp_driver_i2c esp_driver_uart esp_driver_gpio esp_driver_pcnt esp_timer)
