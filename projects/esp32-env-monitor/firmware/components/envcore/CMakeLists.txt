# Hardware-independent logic. Also compiled natively by firmware/test_host.
idf_component_register(SRCS "aqi.c" "bme280_math.c" "pms_frame.c" "history.c" "payload.c" "knob.c" "pm_duty.c" "gfx.c" "fonts.c" "ui.c"
                       INCLUDE_DIRS "include")
