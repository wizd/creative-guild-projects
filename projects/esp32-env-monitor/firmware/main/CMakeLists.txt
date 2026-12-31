set(srcs "app_main.c" "settings.c" "state.c" "sensors.c" "mqtt.c" "http.c" "display.c")
if(CONFIG_ENVMON_SIM)
    list(APPEND srcs "net_sim.c" "sim.c")
else()
    list(APPEND srcs "net_wifi.c")
endif()

set(web "${CMAKE_CURRENT_LIST_DIR}/../../web")
set(assets index.html app.js style.css)
set(gz "")
foreach(a ${assets})
    list(APPEND gz "${CMAKE_CURRENT_BINARY_DIR}/${a}.gz")
endforeach()

idf_component_register(SRCS ${srcs}
                       INCLUDE_DIRS "."
                       EMBED_FILES ${gz}
                       REQUIRES envcore drivers nvs_flash esp_wifi esp_netif esp_event esp_eth esp_http_server
                                app_update mqtt json esp_timer bootloader_support mbedtls)

if(NOT CMAKE_BUILD_EARLY_EXPANSION)
    foreach(a ${assets})
        add_custom_command(OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/${a}.gz"
            COMMAND ${PYTHON} "${CMAKE_CURRENT_LIST_DIR}/../tools/gz.py" "${web}/${a}" "${CMAKE_CURRENT_BINARY_DIR}/${a}.gz"
            DEPENDS "${web}/${a}" VERBATIM)
    endforeach()
endif()
