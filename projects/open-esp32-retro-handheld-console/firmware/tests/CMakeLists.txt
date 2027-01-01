cmake_minimum_required(VERSION 3.16)
project(pocketbit_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(pocketbit_tests
    test_main.cpp
    ../components/pb_core/framebuffer.cpp
    ../components/pb_core/input.cpp
    ../components/pb_core/cartridge.cpp
    ../components/pb_chip8/chip8.cpp
    ../components/pb_games/games.cpp
    ../components/pb_hal/hal_esp32s3.cpp
)

target_include_directories(pocketbit_tests PRIVATE
    ../components/pb_core
    ../components/pb_chip8
    ../components/pb_games
    ../components/pb_hal
)

target_compile_options(pocketbit_tests PRIVATE
    -Wall -Wextra -Werror -O2 -g
    -fsanitize=address,undefined
)
target_link_options(pocketbit_tests PRIVATE
    -fsanitize=address,undefined
)
