cmake_minimum_required(VERSION 3.16)
project(soundcalm_mini_firmware C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(soundcalm_dsp STATIC
    src/soundcalm_dsp.c
    src/board_rp2040.c
)
target_include_directories(soundcalm_dsp PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_options(soundcalm_dsp PRIVATE -Wall -Wextra -Werror)
target_link_libraries(soundcalm_dsp PUBLIC m)

add_executable(test_dsp_render tests/test_dsp_render.c)
target_link_libraries(test_dsp_render PRIVATE soundcalm_dsp)

enable_testing()
add_test(NAME dsp_render_all_10_soundscapes COMMAND test_dsp_render ${CMAKE_CURRENT_BINARY_DIR}/wav)
