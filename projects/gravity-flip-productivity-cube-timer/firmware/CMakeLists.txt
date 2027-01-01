cmake_minimum_required(VERSION 3.16)
project(studyfocus_flip_firmware VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(BUILD_HOST_TESTS "Build hardware-independent core library and host unit tests" ON)

add_library(studyfocus_core STATIC
    src/core/orientation.cpp
    src/core/timer_fsm.cpp
    src/core/session_store.cpp
    src/core/protocol.cpp
)

target_include_directories(studyfocus_core PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)

target_compile_options(studyfocus_core PRIVATE
    -Wall -Wextra -Wpedantic -Werror
)

if(BUILD_HOST_TESTS)
    enable_testing()
    add_executable(test_studyfocus tests/test_studyfocus.cpp)
    target_link_libraries(test_studyfocus PRIVATE studyfocus_core)
    target_compile_options(test_studyfocus PRIVATE -Wall -Wextra -Wpedantic -Werror)
    add_test(NAME studyfocus_unit_tests COMMAND test_studyfocus)
endif()

# RP2040 Pico SDK build target (activated when PICO_SDK_PATH is set and BUILD_HOST_TESTS=OFF)
if(DEFINED ENV{PICO_SDK_PATH} AND NOT BUILD_HOST_TESTS)
    include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
    pico_sdk_init()
    add_executable(studyfocus_rp2040 src/hal/rp2040_main.cpp)
    target_compile_definitions(studyfocus_rp2040 PRIVATE PICO_BUILD=1)
    target_link_libraries(studyfocus_rp2040
        studyfocus_core
        pico_stdlib
        hardware_i2c
        hardware_spi
        hardware_pwm
        hardware_adc
        hardware_flash
    )
    pico_enable_stdio_usb(studyfocus_rp2040 1)
    pico_enable_stdio_uart(studyfocus_rp2040 0)
    pico_add_extra_outputs(studyfocus_rp2040)
endif()
