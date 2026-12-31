if(DEFINED ESP_PLATFORM)
    idf_component_register(
        SRCS
            "src/thr_parser.cpp"
            "src/kinematics.cpp"
            "src/motion_planner.cpp"
            "src/homing.cpp"
            "src/patterns.cpp"
        INCLUDE_DIRS "include"
    )
else()
    add_library(zensand_core STATIC
        src/thr_parser.cpp
        src/kinematics.cpp
        src/motion_planner.cpp
        src/homing.cpp
        src/patterns.cpp
    )
    target_include_directories(zensand_core PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/include
    )
    target_compile_features(zensand_core PUBLIC cxx_std_17)
    target_compile_options(zensand_core PRIVATE -Wall -Wextra -Werror -Wpedantic)
endif()
