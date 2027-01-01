cmake_minimum_required(VERSION 3.16)
project(findtag_ble_firmware C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

add_library(findtag_core STATIC
    src/findtag_crypto.c
    src/findtag_adv.c
    src/findtag_gatt.c
    src/findtag_rssi.c
)
target_include_directories(findtag_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_options(findtag_core PRIVATE -Wall -Wextra -Werror -Wpedantic)
target_link_libraries(findtag_core PUBLIC m)

add_executable(findtag_sim
    src/nrf52840_hal_stub.c
    src/main_nrf52840.c
)
target_link_libraries(findtag_sim PRIVATE findtag_core)

enable_testing()
add_executable(test_findtag_firmware tests/test_findtag_firmware.c)
target_link_libraries(test_findtag_firmware PRIVATE findtag_core)
add_test(NAME findtag_firmware_unit_tests COMMAND test_findtag_firmware)
