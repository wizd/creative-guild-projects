if(DEFINED IDF_VER)
    idf_component_register(
        SRCS
            "src/weight_filter.cpp"
            "src/flow_estimator.cpp"
            "src/brew_fsm.cpp"
            "src/ble_protocol.cpp"
            "src/ws_protocol.cpp"
            "src/battery_monitor.cpp"
        INCLUDE_DIRS "include"
    )
else()
    add_library(brewflow_core STATIC
        src/weight_filter.cpp
        src/flow_estimator.cpp
        src/brew_fsm.cpp
        src/ble_protocol.cpp
        src/ws_protocol.cpp
        src/battery_monitor.cpp
    )
    target_include_directories(brewflow_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
    target_compile_features(brewflow_core PUBLIC cxx_std_17)
endif()
