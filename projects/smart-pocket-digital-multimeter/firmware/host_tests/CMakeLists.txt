cmake_minimum_required(VERSION 3.16)
project(pocketmeter_host_tests CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(test_pocketmeter_core
    test_pocketmeter_core.cpp
    ../main/pocketmeter_core.cpp
)
target_include_directories(test_pocketmeter_core PRIVATE ../main)
target_compile_options(test_pocketmeter_core PRIVATE -Wall -Wextra -Werror -O2)

enable_testing()
add_test(NAME pocketmeter_core_suite COMMAND test_pocketmeter_core)
