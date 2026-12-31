cmake_minimum_required(VERSION 3.16)
project(morsedot_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(morsedot_core STATIC
    ../components/morsedot_core/src/morse_encoder.cpp
    ../components/morsedot_core/src/pca9685_math.cpp
    ../components/morsedot_core/src/webhook_parser.cpp
    ../components/morsedot_core/src/scheduler.cpp
)
target_include_directories(morsedot_core PUBLIC ../components/morsedot_core/include)
target_compile_options(morsedot_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(test_morsedot_core test_morsedot_core.cpp)
target_link_libraries(test_morsedot_core PRIVATE morsedot_core)
target_compile_options(test_morsedot_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

enable_testing()
add_test(NAME morsedot_core_unit_tests COMMAND test_morsedot_core)
