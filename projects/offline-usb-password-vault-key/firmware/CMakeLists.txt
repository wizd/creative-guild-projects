cmake_minimum_required(VERSION 3.16)

option(ZEROVAULT_TARGET_PICO "Build RP2040 UF2 firmware with Raspberry Pi Pico SDK" OFF)

if(ZEROVAULT_TARGET_PICO)
    if(NOT DEFINED ENV{PICO_SDK_PATH})
        message(FATAL_ERROR "PICO_SDK_PATH must be set when ZEROVAULT_TARGET_PICO=ON")
    endif()
    include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
endif()

project(zerovault_firmware C)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(ZV_CORE_SOURCES
    src/zv_crypto.c
    src/zv_totp.c
    src/zv_hid.c
    src/zv_vault.c
)

add_library(zerovault_core STATIC ${ZV_CORE_SOURCES})
target_include_directories(zerovault_core PUBLIC include)

if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(zerovault_core PRIVATE -Wall -Wextra -Werror -Wpedantic -O2)
endif()

if(ZEROVAULT_TARGET_PICO)
    pico_sdk_init()
    add_executable(zerovault_usb
        src/main_rp2040.c
        src/hal_rp2040.c
    )
    target_compile_definitions(zerovault_usb PRIVATE ZEROVAULT_TARGET_PICO=1)
    target_link_libraries(zerovault_usb
        zerovault_core
        pico_stdlib
        hardware_i2c
        hardware_gpio
        hardware_flash
        tinyusb_device
        tinyusb_board
    )
    pico_add_extra_outputs(zerovault_usb)
else()
    enable_testing()

    add_executable(test_firmware tests/test_firmware.c)
    target_link_libraries(test_firmware PRIVATE zerovault_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(test_firmware PRIVATE -Wall -Wextra -Werror)
    endif()
    add_test(NAME zerovault_firmware_unit_tests COMMAND test_firmware)

    add_executable(zv_verify_vault tools/zv_verify_vault.c)
    target_link_libraries(zv_verify_vault PRIVATE zerovault_core)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(zv_verify_vault PRIVATE -Wall -Wextra -Werror)
    endif()
endif()
