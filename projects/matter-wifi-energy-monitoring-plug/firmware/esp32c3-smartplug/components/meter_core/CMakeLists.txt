if(DEFINED ESP_PLATFORM)
  idf_component_register(
    SRCS
      "src/energy_integrator.cpp"
      "src/protection_engine.cpp"
      "src/local_scheduler.cpp"
      "src/ha_mqtt_protocol.cpp"
    INCLUDE_DIRS "include"
  )
else()
  add_library(meter_core STATIC
    src/energy_integrator.cpp
    src/protection_engine.cpp
    src/local_scheduler.cpp
    src/ha_mqtt_protocol.cpp
  )
  target_include_directories(meter_core PUBLIC include)
  target_compile_features(meter_core PUBLIC cxx_std_17)
endif()
