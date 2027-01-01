cmake_minimum_required(VERSION 3.16)
project(labelsnp_firmware_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_subdirectory(../components/labelsnp_core labelsnp_core_build)

add_executable(test_firmware_all test_firmware_all.c)
target_link_libraries(test_firmware_all PRIVATE labelsnp_core m)
target_compile_options(test_firmware_all PRIVATE
    -Wall -Wextra -Werror -O1 -g -fsanitize=address,undefined
)
target_link_options(test_firmware_all PRIVATE -fsanitize=address,undefined)

enable_testing()
add_test(NAME labelsnp_core_unit_tests COMMAND test_firmware_all)
