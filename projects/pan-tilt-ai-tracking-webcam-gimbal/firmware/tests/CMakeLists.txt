cmake_minimum_required(VERSION 3.16)
project(trackcam_core_tests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(trackcam_core STATIC
    ../components/trackcam_core/src/pid_controller.cpp
    ../components/trackcam_core/src/s_curve_planner.cpp
    ../components/trackcam_core/src/gimbal_controller.cpp
    ../components/trackcam_core/src/protocol.cpp
)
target_include_directories(trackcam_core PUBLIC
    ../components/trackcam_core/include
    ../main
)
target_compile_options(trackcam_core PRIVATE -Wall -Wextra -Werror -O2)

add_executable(test_trackcam_core test_trackcam_core.cpp)
target_link_libraries(test_trackcam_core PRIVATE trackcam_core)
target_compile_options(test_trackcam_core PRIVATE -Wall -Wextra -Werror -O2)

enable_testing()
add_test(NAME trackcam_core_suite COMMAND test_trackcam_core)
