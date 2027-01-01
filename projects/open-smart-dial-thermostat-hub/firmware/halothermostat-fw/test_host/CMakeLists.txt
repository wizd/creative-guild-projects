cmake_minimum_required(VERSION 3.16)
project(halothermostat_core_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(thermostat_core STATIC
    ../components/thermostat_core/src/hvac_controller.cpp
    ../components/thermostat_core/src/schedule_engine.cpp
    ../components/thermostat_core/src/sensor_fusion.cpp
    ../components/thermostat_core/src/rotary_input.cpp
    ../components/thermostat_core/src/dock_protocol.cpp
)

target_include_directories(thermostat_core PUBLIC
    ../components/thermostat_core/include
)

target_compile_options(thermostat_core PRIVATE -Wall -Wextra -Werror)

add_executable(test_thermostat_core test_thermostat_core.cpp)
target_link_libraries(test_thermostat_core PRIVATE thermostat_core)
target_compile_options(test_thermostat_core PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_test(NAME thermostat_core_suite COMMAND test_thermostat_core)
