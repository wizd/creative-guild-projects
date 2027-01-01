cmake_minimum_required(VERSION 3.16)
project(streamkey_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(streamkey_core STATIC
    ../components/streamkey_core/src/protocol.cpp
    ../components/streamkey_core/src/key_state_machine.cpp
    ../components/streamkey_core/src/hid_mapper.cpp
    ../components/streamkey_core/src/anim_renderer.cpp
)
target_include_directories(streamkey_core PUBLIC
    ../components/streamkey_core/include
    ../main
)
target_compile_options(streamkey_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(test_streamkey_core test_streamkey_core.cpp)
target_link_libraries(test_streamkey_core PRIVATE streamkey_core)
target_compile_options(test_streamkey_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

enable_testing()
add_test(NAME streamkey_core_unit_tests COMMAND test_streamkey_core)
