cmake_minimum_required(VERSION 3.16)
project(biassync_core_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(biassync_core STATIC
    ../components/biassync_core/src/color_pipeline.cpp
    ../components/biassync_core/src/adalight.cpp
    ../components/biassync_core/src/network_sync.cpp
    ../components/biassync_core/src/effects.cpp
    ../components/biassync_core/src/audio_dsp.cpp
)
target_include_directories(biassync_core PUBLIC ../components/biassync_core/include)
target_compile_options(biassync_core PRIVATE -Wall -Wextra -Werror)

add_executable(test_biassync_core test_biassync_core.cpp)
target_link_libraries(test_biassync_core PRIVATE biassync_core)
target_compile_options(test_biassync_core PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_test(NAME biassync_core_unit_tests COMMAND test_biassync_core)
