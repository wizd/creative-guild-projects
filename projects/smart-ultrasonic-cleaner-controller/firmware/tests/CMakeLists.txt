cmake_minimum_required(VERSION 3.16)
project(cleantimer_unit_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

enable_testing()

add_executable(test_cleantimer
    test_cleantimer.c
    ../main/recipes.c
    ../main/pid_heater.c
    ../main/safety_interlock.c
    ../main/controller_fsm.c
    ../main/oled_ui.c
)

target_include_directories(test_cleantimer PRIVATE ../main)
target_compile_options(test_cleantimer PRIVATE -Wall -Wextra -Werror -Wpedantic)
target_link_libraries(test_cleantimer PRIVATE m)

add_test(NAME cleantimer_core_suite COMMAND test_cleantimer)
