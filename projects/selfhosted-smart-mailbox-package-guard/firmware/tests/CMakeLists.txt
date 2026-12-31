cmake_minimum_required(VERSION 3.16)
project(mailguard_firmware_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_subdirectory(../common common_build)

add_executable(test_mailguard_fsm test_mailguard_fsm.c)
target_link_libraries(test_mailguard_fsm PRIVATE mailguard_common)
target_compile_options(test_mailguard_fsm PRIVATE -Wall -Wextra -Werror -fsanitize=address,undefined -g)
target_link_options(test_mailguard_fsm PRIVATE -fsanitize=address,undefined)
