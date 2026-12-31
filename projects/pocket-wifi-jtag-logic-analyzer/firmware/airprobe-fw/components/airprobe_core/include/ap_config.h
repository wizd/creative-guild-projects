#ifndef AIRPROBE_CONFIG_H
#define AIRPROBE_CONFIG_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AP_FW_VERSION_MAJOR 2
#define AP_FW_VERSION_MINOR 0
#define AP_FW_VERSION_PATCH 0
#define AP_FW_VERSION_STR   "2.0.0"

/* GPIO assignments strictly aligned to hardware/kicad/airprobe.kicad_sch */
#define AP_GPIO_VREF_ADC    1   /* ADC1_CH0 via 100k/100k divider */
#define AP_GPIO_TXS_OE      2   /* TXS0108E Output Enable (active high) */
#define AP_GPIO_CH0         4   /* CH0 / SWDIO / TMS */
#define AP_GPIO_CH1         5   /* CH1 / SWCLK / TCK */
#define AP_GPIO_CH2         6   /* CH2 / UART0 TX (probe -> target) */
#define AP_GPIO_CH3         7   /* CH3 / UART0 RX (target -> probe) */
#define AP_GPIO_CH4         8   /* CH4 / TDI */
#define AP_GPIO_CH5         9   /* CH5 / TDO */
#define AP_GPIO_CH6         10  /* CH6 / nRST */
#define AP_GPIO_CH7         11  /* CH7 / AUX */
#define AP_GPIO_BTN_TRIG    14  /* SW1 Trigger / WiFi Pair (active low) */
#define AP_GPIO_BTN_BOOT    0   /* SW2 Internal DFU boot button */
#define AP_GPIO_USB_DM      19  /* Native USB-OTG D- */
#define AP_GPIO_USB_DP      20  /* Native USB-OTG D+ */
#define AP_GPIO_LED_PWR     38  /* D1 Green Power LED */
#define AP_GPIO_LED_WIFI    39  /* D2 Blue WiFi LED */
#define AP_GPIO_LED_TRIG    40  /* D3 Amber Trigger LED */

/* Network service TCP/HTTP ports */
#define AP_PORT_OPENOCD_BITBANG 3333
#define AP_PORT_CMSIS_DAP       3334
#define AP_PORT_UART0_BRIDGE    4001
#define AP_PORT_UART1_BRIDGE    4002
#define AP_PORT_HTTP_WS         80

/* Sampling limits */
#define AP_NUM_CHANNELS         8
#define AP_MAX_SAMPLE_RATE_HZ   20000000U
#define AP_MIN_SAMPLE_RATE_HZ   10000U

/* Target VREF safety bounds (mV) for TXS0108E (1.65V .. 5.50V) */
#define AP_VREF_MIN_MV          1650U
#define AP_VREF_MAX_MV          5500U

/**
 * Operational mode with strict hardware mutual-exclusion guard
 * (aligned to Phase 1 MECHANICAL_INTERFACE.json front.assignment_status).
 */
typedef enum {
    AP_MODE_IDLE = 0,
    AP_MODE_LOGIC_ANALYZER = 1,   /* All CH0..CH7 strictly high-Z inputs */
    AP_MODE_SWD_JTAG_DEBUG = 2,   /* Active drive on SWD/JTAG + optional UART0 */
    AP_MODE_UART_ONLY      = 3    /* Active drive only on CH2 TX, CH3 RX input */
} ap_op_mode_t;

static inline bool ap_mode_is_active_drive(ap_op_mode_t mode) {
    return mode == AP_MODE_SWD_JTAG_DEBUG || mode == AP_MODE_UART_ONLY;
}

static inline bool ap_mode_transition_allowed(ap_op_mode_t from, ap_op_mode_t to, bool vref_safe) {
    if (to == AP_MODE_IDLE) {
        return true;
    }
    if (!vref_safe) {
        return false; /* Block enabling level shifter when VREF out of [1.65V, 5.50V] */
    }
    /* Direct switch between LA and active debug requires passing through IDLE (OE low) */
    if ((from == AP_MODE_LOGIC_ANALYZER && ap_mode_is_active_drive(to)) ||
        (ap_mode_is_active_drive(from) && to == AP_MODE_LOGIC_ANALYZER)) {
        return false;
    }
    return true;
}

#ifdef __cplusplus
}
#endif

#endif /* AIRPROBE_CONFIG_H */
