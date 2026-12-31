cmake_minimum_required(VERSION 3.16)
project(grow02_host_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
add_compile_options(-Wall -Wextra -Werror -O2)

set(FW_MAIN_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../main")

set(CORE_SRCS
    "${FW_MAIN_DIR}/config_store.c"
    "${FW_MAIN_DIR}/history_log.c"
    "${FW_MAIN_DIR}/valve_ctrl.c"
    "${FW_MAIN_DIR}/soil_sensor.c"
    "${FW_MAIN_DIR}/irrigation_engine.c"
    "${FW_MAIN_DIR}/power_mgr.c"
    "${FW_MAIN_DIR}/wifi_mgr.c"
    "${FW_MAIN_DIR}/ntp_sync.c"
    "${FW_MAIN_DIR}/api_router.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mocks/cJSON.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/mocks/esp_mocks.c"
)

add_executable(test_grow02
    "${CMAKE_CURRENT_SOURCE_DIR}/test_main.c"
    ${CORE_SRCS}
)
target_include_directories(test_grow02 PRIVATE
    "${FW_MAIN_DIR}"
    "${CMAKE_CURRENT_SOURCE_DIR}/mocks"
)
target_compile_definitions(test_grow02 PRIVATE GROW02_HOST_TEST=1)
target_link_libraries(test_grow02 PRIVATE m)

add_executable(grow02_sim
    "${CMAKE_CURRENT_SOURCE_DIR}/host_sim.c"
    ${CORE_SRCS}
)
target_include_directories(grow02_sim PRIVATE
    "${FW_MAIN_DIR}"
    "${CMAKE_CURRENT_SOURCE_DIR}/mocks"
)
target_compile_definitions(grow02_sim PRIVATE GROW02_HOST_TEST=1)
target_link_libraries(grow02_sim PRIVATE m)
