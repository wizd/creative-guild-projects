cmake_minimum_required(VERSION 3.16)
project(ng_core_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(ng_core STATIC
    ../components/ng_core/src/ng_audio_dsp.c
    ../components/ng_core/src/ng_lan_auth.c
    ../components/ng_core/src/ng_env_monitor.c
)
target_include_directories(ng_core PUBLIC ../components/ng_core/include)
target_compile_options(ng_core PRIVATE -Wall -Wextra -Werror)
target_link_libraries(ng_core PUBLIC m)

add_executable(test_ng_core test_ng_core.c)
target_compile_options(test_ng_core PRIVATE -Wall -Wextra -Werror)
target_link_libraries(test_ng_core PRIVATE ng_core m)

enable_testing()
add_test(NAME ng_core_unit_tests COMMAND test_ng_core)
