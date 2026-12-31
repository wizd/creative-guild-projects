#include "ap_vref_monitor.h"
#include "ap_config.h"

uint16_t ap_vref_raw12_to_pin_mv(uint16_t raw12, uint16_t vref_fullscale_mv) {
    if (raw12 > 4095U) {
        raw12 = 4095U;
    }
    return (uint16_t)(((uint32_t)raw12 * (uint32_t)vref_fullscale_mv + 2047U) / 4095U);
}

ap_vref_status_t ap_vref_evaluate(uint16_t adc_pin_mv) {
    ap_vref_status_t st;
    st.raw_adc_mv = adc_pin_mv;
    /* 100k / 100k divider -> target VREF = 2 * V_adc */
    uint32_t scaled = (uint32_t)adc_pin_mv * 2U;
    st.target_vref_mv = (scaled > 65535U) ? 65535U : (uint16_t)scaled;

    if (st.target_vref_mv < AP_VREF_MIN_MV) {
        st.domain = AP_VREF_DOMAIN_UNDERVOLT;
        st.safe_for_oe = false;
    } else if (st.target_vref_mv > AP_VREF_MAX_MV) {
        st.domain = AP_VREF_DOMAIN_OVERVOLT;
        st.safe_for_oe = false;
    } else {
        st.safe_for_oe = true;
        if (st.target_vref_mv < 2150U) {
            st.domain = AP_VREF_DOMAIN_1V8;
        } else if (st.target_vref_mv < 2900U) {
            st.domain = AP_VREF_DOMAIN_2V5;
        } else if (st.target_vref_mv < 4100U) {
            st.domain = AP_VREF_DOMAIN_3V3;
        } else {
            st.domain = AP_VREF_DOMAIN_5V0;
        }
    }
    return st;
}

const char *ap_vref_domain_str(ap_vref_domain_t domain) {
    switch (domain) {
        case AP_VREF_DOMAIN_UNDERVOLT: return "UNDERVOLT";
        case AP_VREF_DOMAIN_1V8:       return "1.8V";
        case AP_VREF_DOMAIN_2V5:       return "2.5V";
        case AP_VREF_DOMAIN_3V3:       return "3.3V";
        case AP_VREF_DOMAIN_5V0:       return "5.0V";
        case AP_VREF_DOMAIN_OVERVOLT:  return "OVERVOLT";
        default:                       return "UNKNOWN";
    }
}
