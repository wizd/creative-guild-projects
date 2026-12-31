cmake_minimum_required(VERSION 3.16)
project(r150_firmware_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_executable(r150_unit_tests
    test_all.c
    ../components/pid_controller/pid_controller.c
    ../components/kinematics/kinematics.c
    ../components/motor_driver/motor_driver.c
    ../components/ultrasonic/ultrasonic.c
    ../components/ir_line/ir_line.c
    ../components/remote_ctrl/remote_ctrl.c
)

target_include_directories(r150_unit_tests PRIVATE
    ../main
    ../components/pid_controller/include
    ../components/kinematics/include
    ../components/motor_driver/include
    ../components/ultrasonic/include
    ../components/ir_line/include
    ../components/remote_ctrl/include
)

target_compile_options(r150_unit_tests PRIVATE
    -Wall -Wextra -Werror -Wshadow -Wconversion -Wno-sign-conversion
    -fsanitize=address,undefined -g
)
target_link_options(r150_unit_tests PRIVATE -fsanitize=address,undefined)
target_link_libraries(r150_unit_tests PRIVATE m)

enable_testing()
add_test(NAME r150_unit_and_sim_tests COMMAND r150_unit_tests)
