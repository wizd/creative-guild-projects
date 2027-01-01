add_executable(test_wattmeter_core test_wattmeter_core.cpp)
target_link_libraries(test_wattmeter_core PRIVATE wattmeter_core)
target_compile_options(test_wattmeter_core PRIVATE -Wall -Wextra -Wpedantic -Werror)
add_test(NAME test_wattmeter_core COMMAND test_wattmeter_core)
