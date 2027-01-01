cmake_minimum_required(VERSION 3.16)
project(autoscan_obd2_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(obd2_core STATIC
    ../components/obd2_core/src/isotp.c
    ../components/obd2_core/src/obd2_pid.c
    ../components/obd2_core/src/obd2_dtc.c
    ../components/obd2_core/src/elm327.c
)
target_include_directories(obd2_core PUBLIC ../components/obd2_core/include)
target_compile_options(obd2_core PRIVATE -Wall -Wextra -Werror)

add_executable(test_obd2_core test_obd2_core.c)
target_link_libraries(test_obd2_core PRIVATE obd2_core m)
target_compile_options(test_obd2_core PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_test(NAME obd2_core_unit_tests COMMAND test_obd2_core)
