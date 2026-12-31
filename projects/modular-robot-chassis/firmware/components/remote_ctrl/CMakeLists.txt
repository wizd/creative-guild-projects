idf_component_register(
    SRCS "remote_ctrl.c" "ble_gatt_esp32.c"
    INCLUDE_DIRS "include"
    REQUIRES bt nvs_flash
)
