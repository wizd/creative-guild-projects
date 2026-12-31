cmake_minimum_required(VERSION 3.16)
project(brewflow_fw_tests LANGUAGES CXX)

enable_testing()
add_subdirectory(../components/brewflow_core ${CMAKE_BINARY_DIR}/brewflow_core)

add_executable(test_brewflow_core test_brewflow_core.cpp)
target_link_libraries(test_brewflow_core PRIVATE brewflow_core)
target_compile_options(test_brewflow_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_test(NAME brewflow_core_unit_tests COMMAND test_brewflow_core)
