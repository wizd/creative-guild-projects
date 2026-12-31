cmake_minimum_required(VERSION 3.16)
project(minipsu_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(minipsu_core STATIC
    ../main/src/tps55288_codec.cpp
    ../main/src/ina226_codec.cpp
    ../main/src/energy_meter.cpp
    ../main/src/preset_manager.cpp
    ../main/src/protection_fsm.cpp
    ../main/src/protocol.cpp
)
target_include_directories(minipsu_core PUBLIC ../main/include)
target_compile_options(minipsu_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(minipsu_unit_tests test_main.cpp)
target_link_libraries(minipsu_unit_tests PRIVATE minipsu_core)
target_compile_options(minipsu_unit_tests PRIVATE -Wall -Wextra -Wpedantic -Werror)

enable_testing()
add_test(NAME minipsu_unit_tests COMMAND minipsu_unit_tests)
