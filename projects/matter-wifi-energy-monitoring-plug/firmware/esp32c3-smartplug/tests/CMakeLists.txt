cmake_minimum_required(VERSION 3.16)
project(smartplug_meter_tests LANGUAGES CXX)

enable_testing()
add_subdirectory(../components/meter_core meter_core_build)

add_executable(test_meter_core test_meter_core.cpp)
target_link_libraries(test_meter_core PRIVATE meter_core)
target_include_directories(test_meter_core PRIVATE ../main)
target_compile_options(test_meter_core PRIVATE -Wall -Wextra -Werror -O2)

add_test(NAME meter_core_unit_tests COMMAND test_meter_core)
