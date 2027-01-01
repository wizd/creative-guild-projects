cmake_minimum_required(VERSION 3.16)
project(lasertape_core_host_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(lasertape_core STATIC
    ../components/lasertape_core/src/kalman_filter.c
    ../components/lasertape_core/src/geometry_calc.c
    ../components/lasertape_core/src/level_bubble.c
    ../components/lasertape_core/src/ble_protocol.c
)
target_include_directories(lasertape_core PUBLIC
    ../components/lasertape_core/include
)
target_compile_options(lasertape_core PRIVATE -Wall -Wextra -Werror -Wpedantic)
target_link_libraries(lasertape_core PUBLIC m)

add_executable(test_lasertape_core test_lasertape_core.c)
target_compile_options(test_lasertape_core PRIVATE -Wall -Wextra -Werror -Wpedantic)
target_link_libraries(test_lasertape_core PRIVATE lasertape_core m)

enable_testing()
add_test(NAME lasertape_core_unit_tests COMMAND test_lasertape_core)
