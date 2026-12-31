cmake_minimum_required(VERSION 3.16)
project(pipo_core_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(pipo_core STATIC
    ../components/pipo_core/src/ahrs.cpp
    ../components/pipo_core/src/gesture.cpp
    ../components/pipo_core/src/mapper.cpp
    ../components/pipo_core/src/midi_codec.cpp
    ../components/pipo_core/src/osc_codec.cpp
)
target_include_directories(pipo_core PUBLIC ../components/pipo_core/include)
target_compile_options(pipo_core PRIVATE -Wall -Wextra -Werror -O2)

add_executable(test_pipo_core test_pipo_core.cpp)
target_link_libraries(test_pipo_core PRIVATE pipo_core)
target_compile_options(test_pipo_core PRIVATE -Wall -Wextra -Werror -O2)

enable_testing()
add_test(NAME pipo_core_unit_tests COMMAND test_pipo_core)
