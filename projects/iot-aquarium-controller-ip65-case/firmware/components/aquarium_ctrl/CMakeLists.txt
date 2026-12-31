idf_component_register(
    SRCS
        "src/thermostat.c"
        "src/pump_ctrl.c"
        "src/light_ctrl.c"
        "src/feeder_ctrl.c"
        "src/alarm_mgr.c"
        "src/aquarium_engine.c"
    INCLUDE_DIRS "include"
    REQUIRES aquarium_hal ds18b20 ph_sensor
)
