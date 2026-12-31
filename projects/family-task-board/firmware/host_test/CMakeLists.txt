cmake_minimum_required(VERSION 3.16)
project(family_board_host_test C)
set(FW ${CMAKE_CURRENT_LIST_DIR}/..)
set(CJSON_DIR $ENV{IDF_PATH}/components/json/cJSON CACHE PATH "cJSON 源码目录")
set(LVGL_DIR ${FW}/managed_components/lvgl__lvgl CACHE PATH "LVGL 源码目录（idf.py reconfigure 会下载）")

set(CMAKE_C_STANDARD 17)
add_compile_options(-g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all)
add_link_options(-fsanitize=address,undefined)

add_library(core STATIC ${FW}/components/board_core/board.c ${FW}/components/board_core/board_text.c
            ${FW}/components/board_core/touch_calib.c ${CJSON_DIR}/cJSON.c)
target_include_directories(core PUBLIC ${FW}/components/board_core/include ${CJSON_DIR})
target_link_libraries(core PUBLIC m)

file(GLOB_RECURSE LVGL_SRC ${LVGL_DIR}/src/*.c)
add_library(lvgl STATIC ${LVGL_SRC})
target_include_directories(lvgl PUBLIC ${LVGL_DIR} ${LVGL_DIR}/include ${CMAKE_CURRENT_LIST_DIR})
target_compile_definitions(lvgl PUBLIC LV_CONF_INCLUDE_SIMPLE)
target_compile_options(lvgl PRIVATE -w)

add_compile_options(-Wall -Wextra -Werror)
add_executable(test_core test_core.c)
target_link_libraries(test_core core)
add_executable(test_ui test_ui.c ${FW}/components/board_ui/board_ui.c ${FW}/components/board_ui/flash_font.c)
target_include_directories(test_ui PRIVATE ${FW}/components/board_ui/include)
target_link_libraries(test_ui core lvgl)
foreach(t test_core test_ui)
    target_compile_definitions(${t} PRIVATE FIXTURES="${CMAKE_CURRENT_LIST_DIR}/fixtures"
                               ASSETS="${FW}/components/board_ui/assets")
endforeach()

enable_testing()
add_test(NAME core COMMAND test_core)
add_test(NAME ui COMMAND test_ui ${CMAKE_CURRENT_BINARY_DIR})
