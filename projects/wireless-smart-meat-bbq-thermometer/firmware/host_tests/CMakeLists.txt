cmake_minimum_required(VERSION 3.16)
project(roastprobe_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(roast_core STATIC
    ../components/roast_core/src/roast_presets.cpp
    ../components/roast_core/src/sensor_frontend.cpp
    ../components/roast_core/src/thermal_predictor.cpp
    ../components/roast_core/src/ble_protocol.cpp
)
target_include_directories(roast_core PUBLIC ../components/roast_core/include)
target_compile_options(roast_core PRIVATE -Wall -Wextra -Werror -Wpedantic)

add_executable(test_roast_core test_roast_core.cpp)
target_link_libraries(test_roast_core PRIVATE roast_core)
target_compile_options(test_roast_core PRIVATE -Wall -Wextra -Werror -Wpedantic)

enable_testing()
add_test(NAME roast_core_unit_suite COMMAND test_roast_core)
