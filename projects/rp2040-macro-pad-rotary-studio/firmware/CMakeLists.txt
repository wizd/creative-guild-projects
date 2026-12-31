cmake_minimum_required(VERSION 3.16)

if(DEFINED ENV{PICO_SDK_PATH} OR DEFINED PICO_SDK_PATH)
    include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
    project(macrodeck_firmware C CXX ASM)
    set(CMAKE_C_STANDARD 11)
    pico_sdk_init()

    add_executable(macrodeck_firmware
        src/macrodeck_core.c
        src/usb_descriptors.c
        src/main_pico.c
    )
    pico_generate_pio_header(macrodeck_firmware ${CMAKE_CURRENT_LIST_DIR}/src/ws2812.pio)
    target_include_directories(macrodeck_firmware PRIVATE include src)
    target_link_libraries(macrodeck_firmware PRIVATE
        pico_stdlib
        hardware_i2c
        hardware_pio
        hardware_flash
        hardware_sync
        tinyusb_device
        tinyusb_board
    )
    pico_add_extra_outputs(macrodeck_firmware)
else()
    # Host build mode: compiles portable core library & automated unit test suite
    project(macrodeck_core_host C)
    set(CMAKE_C_STANDARD 11)
    enable_testing()

    add_library(macrodeck_core STATIC src/macrodeck_core.c)
    target_include_directories(macrodeck_core PUBLIC include)
    target_compile_options(macrodeck_core PRIVATE -Wall -Wextra -Werror)

    add_executable(test_firmware tests/test_firmware.c)
    target_link_libraries(test_firmware PRIVATE macrodeck_core)
    target_compile_options(test_firmware PRIVATE -Wall -Wextra -Werror)
    add_test(NAME macrodeck_c_unit_tests COMMAND test_firmware)
endif()
