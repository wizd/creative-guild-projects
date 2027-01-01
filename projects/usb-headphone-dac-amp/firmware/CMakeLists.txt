cmake_minimum_required(VERSION 3.16)
project(hifidesk_dac_firmware VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(HIFIDESK_ENABLE_SANITIZERS "Enable ASan and UBSan on host tests" ON)

add_library(hifidesk_dsp STATIC
  src/biquad_eq.cpp
  src/crossfeed.cpp
  src/device_state.cpp
  src/protocol.cpp
)
target_include_directories(hifidesk_dsp PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_compile_options(hifidesk_dsp PRIVATE -Wall -Wextra -Werror -Wpedantic)

if(HIFIDESK_ENABLE_SANITIZERS AND NOT DEFINED PICO_BUILD)
  target_compile_options(hifidesk_dsp PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
  target_link_options(hifidesk_dsp PUBLIC -fsanitize=address,undefined)
endif()

add_executable(hifidesk-dsp-cli src/main_cli.cpp)
target_link_libraries(hifidesk-dsp-cli PRIVATE hifidesk_dsp)
target_compile_options(hifidesk-dsp-cli PRIVATE -Wall -Wextra -Werror -Wpedantic)

enable_testing()
add_executable(test_biquad_eq tests/test_biquad_eq.cpp)
target_link_libraries(test_biquad_eq PRIVATE hifidesk_dsp)
target_compile_options(test_biquad_eq PRIVATE -Wall -Wextra -Werror -Wpedantic)
add_test(NAME biquad_eq_and_protocol_suite COMMAND test_biquad_eq)
