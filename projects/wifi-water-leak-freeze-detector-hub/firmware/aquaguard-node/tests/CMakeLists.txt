cmake_minimum_required(VERSION 3.16)
project(aquaguard_core_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(aquaguard_core STATIC
    ../components/aquaguard_core/src/aquaguard_fsm.c
    ../components/aquaguard_core/src/aquaguard_sht40.c
    ../components/aquaguard_core/src/aquaguard_power.c
    ../components/aquaguard_core/src/aquaguard_protocol.c
)
target_include_directories(aquaguard_core PUBLIC
    ../components/aquaguard_core/include
)
target_compile_options(aquaguard_core PRIVATE -Wall -Wextra -Werror -O2 -g -fsanitize=address,undefined)
target_link_options(aquaguard_core PUBLIC -fsanitize=address,undefined)

add_executable(test_aquaguard_core test_aquaguard_core.c)
target_link_libraries(test_aquaguard_core PRIVATE aquaguard_core)
target_compile_options(test_aquaguard_core PRIVATE -Wall -Wextra -Werror -O2 -g -fsanitize=address,undefined)

enable_testing()
add_test(NAME aquaguard_core_unit_tests COMMAND test_aquaguard_core)
