# ESP-IDF component registration when built inside ESP-IDF, or static library on host
if(DEFINED IDF_TARGET)
    idf_component_register(
        SRCS
            "src/mailguard_protocol.c"
            "src/mailguard_sensor_fsm.c"
            "src/mailguard_dock_fsm.c"
        INCLUDE_DIRS "include"
    )
else()
    add_library(mailguard_common STATIC
        src/mailguard_protocol.c
        src/mailguard_sensor_fsm.c
        src/mailguard_dock_fsm.c
    )
    target_include_directories(mailguard_common PUBLIC include)
    target_compile_options(mailguard_common PRIVATE -Wall -Wextra -Werror)
endif()
