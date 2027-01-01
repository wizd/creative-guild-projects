cmake_minimum_required(VERSION 3.16)
project(airgauge_core_tests C)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_executable(test_airgauge_core
    test_airgauge_core.c
    ../components/airgauge_core/src/airgauge_units.c
    ../components/airgauge_core/src/airgauge_presets.c
    ../components/airgauge_core/src/airgauge_filter.c
    ../components/airgauge_core/src/airgauge_fsm.c
    ../components/airgauge_core/src/airgauge_protocol.c
)
target_include_directories(test_airgauge_core PRIVATE ../components/airgauge_core/include)
target_compile_options(test_airgauge_core PRIVATE -Wall -Wextra -Werror -pedantic)
target_link_libraries(test_airgauge_core PRIVATE m)

enable_testing()
add_test(NAME airgauge_core_unit_tests COMMAND test_airgauge_core)
