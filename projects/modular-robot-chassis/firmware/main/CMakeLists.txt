idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES
        nvs_flash
        esp_event
        esp_wifi
        esp_netif
        esp_timer
        driver
        pid_controller
        kinematics
        motor_driver
        encoder
        ultrasonic
        ir_line
        remote_ctrl
        web_panel
        expansion_bus
)
