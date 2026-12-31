cmake_minimum_required(VERSION 3.16)
project(meshdeck_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(COMP_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../components")

add_library(meshdeck_core STATIC
  "${COMP_DIR}/mesh_crypto/src/mesh_crypto.cpp"
  "${COMP_DIR}/mesh_protocol/src/mesh_protocol.cpp"
  "${COMP_DIR}/mesh_router/src/mesh_router.cpp"
  "${COMP_DIR}/epd_ui/src/epd_ui.cpp"
  "${COMP_DIR}/kbd_matrix/src/kbd_matrix.cpp"
  "${COMP_DIR}/lora_sx1262/src/lora_sx1262.cpp"
  "${COMP_DIR}/power_mgr/src/power_mgr.cpp"
)

target_include_directories(meshdeck_core PUBLIC
  "${COMP_DIR}/mesh_crypto/include"
  "${COMP_DIR}/mesh_protocol/include"
  "${COMP_DIR}/mesh_router/include"
  "${COMP_DIR}/epd_ui/include"
  "${COMP_DIR}/kbd_matrix/include"
  "${COMP_DIR}/lora_sx1262/include"
  "${COMP_DIR}/power_mgr/include"
)

target_compile_options(meshdeck_core PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(test_meshdeck test_meshdeck.cpp)
target_link_libraries(test_meshdeck PRIVATE meshdeck_core)
target_compile_options(test_meshdeck PRIVATE -Wall -Wextra -Wpedantic -Werror)

enable_testing()
add_test(NAME meshdeck_unit_and_sim COMMAND test_meshdeck)
