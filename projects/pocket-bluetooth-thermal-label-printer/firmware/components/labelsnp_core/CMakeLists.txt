if(DEFINED ESP_PLATFORM)
    idf_component_register(
        SRCS
            "src/bitmap_packer.c"
            "src/escpos_parser.c"
            "src/thermal_planner.c"
            "src/safety_fsm.c"
        INCLUDE_DIRS
            "include"
    )
else()
    add_library(labelsnp_core STATIC
        src/bitmap_packer.c
        src/escpos_parser.c
        src/thermal_planner.c
        src/safety_fsm.c
    )
    target_include_directories(labelsnp_core PUBLIC include)
    target_link_libraries(labelsnp_core PUBLIC m)
    target_compile_options(labelsnp_core PRIVATE -Wall -Wextra -Werror)
endif()
