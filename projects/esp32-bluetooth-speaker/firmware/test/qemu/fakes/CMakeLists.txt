idf_component_register(SRCS "fakes.c" REQUIRES core esp_adc esp_driver_i2s WHOLE_ARCHIVE)
target_include_directories(${COMPONENT_LIB} PRIVATE ../../../main)
foreach(fn bt_audio_init bt_audio_set_visibility bt_audio_connect bt_audio_disconnect bt_audio_send_key
        bt_audio_report_volume adc_oneshot_get_calibrated_result i2s_channel_write)
    target_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=${fn}")
endforeach()
