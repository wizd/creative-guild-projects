cmake_minimum_required(VERSION 3.16)
project(dockpower_power_engine_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(power_engine STATIC
    ../components/power_engine/src/power_allocator.cpp
    ../components/power_engine/src/thermal_manager.cpp
    ../components/power_engine/src/trickle_monitor.cpp
)
target_include_directories(power_engine PUBLIC ../components/power_engine/include)
target_compile_options(power_engine PRIVATE -Wall -Wextra -Werror)

add_executable(test_power_engine test_power_engine.cpp)
target_link_libraries(test_power_engine PRIVATE power_engine)
target_compile_options(test_power_engine PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_test(NAME power_engine_unit_tests COMMAND test_power_engine)
