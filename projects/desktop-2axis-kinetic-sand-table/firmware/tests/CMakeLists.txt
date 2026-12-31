cmake_minimum_required(VERSION 3.16)
project(zensand_core_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../components/zensand_core zensand_core_build)

add_executable(zensand_unit_tests test_main.cpp)
target_link_libraries(zensand_unit_tests PRIVATE zensand_core)
target_compile_options(zensand_unit_tests PRIVATE -Wall -Wextra -Werror -Wpedantic)

add_executable(export_patterns export_patterns.cpp)
target_link_libraries(export_patterns PRIVATE zensand_core)
target_compile_options(export_patterns PRIVATE -Wall -Wextra -Werror -Wpedantic)

enable_testing()
add_test(NAME zensand_core_unit_tests COMMAND zensand_unit_tests)
