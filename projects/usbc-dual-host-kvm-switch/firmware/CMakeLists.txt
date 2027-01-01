cmake_minimum_required(VERSION 3.13)

option(KVM_HOST_TEST "Build host-native C11 unit test suite instead of RP2040 Pico SDK target" OFF)

if(KVM_HOST_TEST)
    project(kvm_switch_2c_firmware_tests C)
    set(CMAKE_C_STANDARD 11)
    set(CMAKE_C_STANDARD_REQUIRED ON)
    enable_testing()

    add_library(kvm_core STATIC
        src/kvm_fsm.c
        src/debounce.c
        src/cdc_proto.c
        src/oled_ui.c
    )
    target_include_directories(kvm_core PUBLIC include)
    target_compile_options(kvm_core PRIVATE -Wall -Wextra -Werror -pedantic)

    add_executable(test_firmware
        tests/hal_mock.c
        tests/test_firmware.c
    )
    target_link_libraries(test_firmware PRIVATE kvm_core)
    target_compile_options(test_firmware PRIVATE -Wall -Wextra -Werror -pedantic)

    add_test(NAME kvm_firmware_unit_tests COMMAND test_firmware)
else()
    # Raspberry Pi Pico SDK build (requires PICO_SDK_PATH and arm-none-eabi-gcc)
    include(pico_sdk_import.cmake)
    project(kvm_switch_2c C CXX ASM)
    set(CMAKE_C_STANDARD 11)
    set(CMAKE_CXX_STANDARD 17)
    pico_sdk_init()

    add_executable(kvm_switch_2c
        src/main.c
        src/hal_pico.c
        src/kvm_fsm.c
        src/debounce.c
        src/cdc_proto.c
        src/oled_ui.c
    )
    target_include_directories(kvm_switch_2c PRIVATE include)
    target_link_libraries(kvm_switch_2c
        pico_stdlib
        hardware_i2c
        hardware_gpio
    )
    pico_enable_stdio_usb(kvm_switch_2c 1)
    pico_enable_stdio_uart(kvm_switch_2c 0)
    pico_add_extra_outputs(kvm_switch_2c)
endif()
