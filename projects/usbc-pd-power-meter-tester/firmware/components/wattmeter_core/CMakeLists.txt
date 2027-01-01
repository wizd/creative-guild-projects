if(DEFINED IDF_PATH)
    idf_component_register(
        SRCS
            "src/ina228_math.cpp"
            "src/pd_protocol.cpp"
            "src/telemetry_proto.cpp"
        INCLUDE_DIRS "include"
    )
else()
    add_library(wattmeter_core STATIC
        src/ina228_math.cpp
        src/pd_protocol.cpp
        src/telemetry_proto.cpp
    )
    target_include_directories(wattmeter_core PUBLIC "${CMAKE_CURRENT_LIST_DIR}/include")
    target_compile_options(wattmeter_core PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
