idf_component_register(
    SRCS
        "src/ap_trigger.c"
        "src/ap_remote_bitbang.c"
        "src/ap_cmsis_dap.c"
        "src/ap_uart_bridge.c"
        "src/ap_vref_monitor.c"
    INCLUDE_DIRS "include"
)
