cmake_minimum_required(VERSION 3.16)
project(spindrive_mini_firmware VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(SPINDRIVE_TARGET_RP2040 "Build RP2040 UF2 target using Pico SDK" OFF)

add_library(spindrive_core STATIC
    src/current_filter.cpp
    src/nvm_store.cpp
    src/torque_fsm.cpp
    src/cdc_protocol.cpp
)
target_include_directories(spindrive_core PUBLIC include)
target_compile_options(spindrive_core PRIVATE -Wall -Wextra -Werror -Wpedantic)

if(SPINDRIVE_TARGET_RP2040)
    # Requires PICO_SDK_PATH configured in environment
    include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
    pico_sdk_init()
    add_executable(spindrive_mini_rp2040 src/hal_rp2040.cpp)
    target_link_libraries(spindrive_mini_rp2040
        spindrive_core
        pico_stdlib
        hardware_pwm
        hardware_adc
        hardware_flash
        hardware_sync
    )
    pico_enable_stdio_usb(spindrive_mini_rp2040 1)
    pico_enable_stdio_uart(spindrive_mini_rp2040 0)
    pico_add_extra_outputs(spindrive_mini_rp2040)
else()
    enable_testing()

    add_executable(test_spindrive tests/test_spindrive.cpp)
    target_link_libraries(test_spindrive PRIVATE spindrive_core)
    target_compile_options(test_spindrive PRIVATE -Wall -Wextra -Werror -Wpedantic)
    add_test(NAME spindrive_unit_tests COMMAND test_spindrive)

    add_executable(spindrive_sim src/sim_cli.cpp)
    target_link_libraries(spindrive_sim PRIVATE spindrive_core)
    target_compile_options(spindrive_sim PRIVATE -Wall -Wextra -Werror -Wpedantic)
endif()
