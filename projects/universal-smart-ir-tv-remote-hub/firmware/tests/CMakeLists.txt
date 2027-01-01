cmake_minimum_required(VERSION 3.16)
project(ir_hub_host_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(ir_protocols STATIC
    ../components/ir_protocols/src/ir_protocols.cpp
)
target_include_directories(ir_protocols PUBLIC
    ../components/ir_protocols/include
)
target_compile_options(ir_protocols PRIVATE -Wall -Wextra -Werror)

add_library(ir_hub_core STATIC
    ../components/ir_hub_core/src/ir_hub_core.cpp
)
target_include_directories(ir_hub_core PUBLIC
    ../components/ir_hub_core/include
)
target_link_libraries(ir_hub_core PUBLIC ir_protocols)
target_compile_options(ir_hub_core PRIVATE -Wall -Wextra -Werror)

add_executable(test_ir_hub test_ir_hub.cpp)
target_link_libraries(test_ir_hub PRIVATE ir_hub_core ir_protocols)
target_compile_options(test_ir_hub PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_test(NAME ir_hub_protocol_and_core_tests COMMAND test_ir_hub)
