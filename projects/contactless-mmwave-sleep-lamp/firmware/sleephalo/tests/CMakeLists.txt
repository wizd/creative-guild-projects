cmake_minimum_required(VERSION 3.16)
project(sleephalo_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(sleephalo_core STATIC
    ../components/mmwave_parser/src/mmwave_parser.cpp
    ../components/sleep_engine/src/sleep_engine.cpp
    ../components/circadian_led/src/circadian_led.cpp
    ../components/touch_ctrl/src/touch_ctrl.cpp
)

target_include_directories(sleephalo_core PUBLIC
    ../components/mmwave_parser/include
    ../components/sleep_engine/include
    ../components/circadian_led/include
    ../components/touch_ctrl/include
)

target_compile_options(sleephalo_core PRIVATE -Wall -Wextra -Werror -O2 -fsanitize=address,undefined)
target_link_options(sleephalo_core PUBLIC -fsanitize=address,undefined)

add_executable(test_sleephalo test_main.cpp)
target_link_libraries(test_sleephalo PRIVATE sleephalo_core)
target_compile_options(test_sleephalo PRIVATE -Wall -Wextra -Werror -O2 -fsanitize=address,undefined)

add_executable(sim_night sim_night.cpp)
target_link_libraries(sim_night PRIVATE sleephalo_core)
target_compile_options(sim_night PRIVATE -Wall -Wextra -Werror -O2 -fsanitize=address,undefined)
