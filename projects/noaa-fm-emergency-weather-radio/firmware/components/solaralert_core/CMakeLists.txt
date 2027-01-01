if(DEFINED IDF_TARGET)
    idf_component_register(
        SRCS
            "src/band_tuner.c"
            "src/channel_store.c"
            "src/goertzel_1050hz.c"
            "src/radio_scanner.c"
            "src/power_manager.c"
            "src/sos_beacon.c"
        INCLUDE_DIRS "include"
    )
else()
    add_library(solaralert_core STATIC
        src/band_tuner.c
        src/channel_store.c
        src/goertzel_1050hz.c
        src/radio_scanner.c
        src/power_manager.c
        src/sos_beacon.c
    )
    target_include_directories(solaralert_core PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")
    target_link_libraries(solaralert_core PUBLIC m)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(solaralert_core PRIVATE -Wall -Wextra -Werror -std=c11)
    endif()
endif()
