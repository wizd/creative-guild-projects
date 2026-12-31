#include "mailguard_sensor_fsm.h"

#include <string.h>

mg_sensor_config_t mg_sensor_default_config(void) {
    mg_sensor_config_t cfg;
    cfg.empty_distance_mm = 200u;
    cfg.delivery_delta_mm = 45u;
    cfg.hysteresis_mm = 15u;
    cfg.min_valid_mm = 20u;
    cfg.max_valid_mm = 1200u;
    cfg.low_battery_mv = 2400u;
    cfg.heartbeat_interval_s = 21600u; /* 6 hours */
    cfg.use_tof_verification = true;
    return cfg;
}

void mg_sensor_rtc_init(mg_sensor_rtc_state_t *rtc, uint16_t initial_baseline_mm) {
    if (!rtc) return;
    memset(rtc, 0, sizeof(*rtc));
    rtc->baseline_mm = initial_baseline_mm ? initial_baseline_mm : 200u;
    rtc->last_distance_mm = rtc->baseline_mm;
    rtc->calibrated = (initial_baseline_mm > 0u);
}

uint8_t mg_battery_mv_to_pct(uint16_t mv) {
    /* 2x AA alkaline series discharge lookup (3200mV fresh -> 2000mV cutoff) */
    if (mv >= 3150u) return 100u;
    if (mv <= 2000u) return 0u;
    if (mv >= 2800u) {
        return (uint8_t)(75u + ((uint32_t)(mv - 2800u) * 25u) / 350u);
    }
    if (mv >= 2500u) {
        return (uint8_t)(35u + ((uint32_t)(mv - 2500u) * 40u) / 300u);
    }
    if (mv >= 2300u) {
        return (uint8_t)(10u + ((uint32_t)(mv - 2300u) * 25u) / 200u);
    }
    return (uint8_t)(((uint32_t)(mv - 2000u) * 10u) / 300u);
}

bool mg_filter_tof_samples(
    const uint16_t *samples,
    size_t count,
    uint16_t min_valid_mm,
    uint16_t max_valid_mm,
    uint16_t *out_median_mm
) {
    if (!samples || count == 0 || !out_median_mm) return false;
    uint16_t valid[16];
    size_t n = 0;
    for (size_t i = 0; i < count && n < 16; ++i) {
        uint16_t v = samples[i];
        if (v >= min_valid_mm && v <= max_valid_mm) {
            valid[n++] = v;
        }
    }
    if (n == 0) return false;

    /* Insertion sort (tiny N <= 16) */
    for (size_t i = 1; i < n; ++i) {
        uint16_t key = valid[i];
        size_t j = i;
        while (j > 0 && valid[j - 1] > key) {
            valid[j] = valid[j - 1];
            --j;
        }
        valid[j] = key;
    }
    if ((n & 1u) == 1u) {
        *out_median_mm = valid[n / 2u];
    } else {
        *out_median_mm = (uint16_t)(((uint32_t)valid[n / 2u - 1u] + (uint32_t)valid[n / 2u]) / 2u);
    }
    return true;
}

mg_sensor_decision_t mg_sensor_evaluate(
    const mg_sensor_config_t *cfg,
    mg_sensor_rtc_state_t *rtc,
    mg_wake_reason_t wake_reason,
    bool reed_open,
    const uint16_t *tof_samples,
    size_t tof_count,
    uint16_t battery_mv,
    int8_t rssi_dbm,
    uint32_t device_hash
) {
    mg_sensor_decision_t dec;
    memset(&dec, 0, sizeof(dec));

    mg_sensor_config_t local_cfg = cfg ? *cfg : mg_sensor_default_config();
    dec.battery_pct = mg_battery_mv_to_pct(battery_mv);
    dec.low_battery = (battery_mv <= local_cfg.low_battery_mv);
    dec.next_sleep_s = local_cfg.heartbeat_interval_s;

    uint16_t dist_mm = rtc->baseline_mm;
    bool tof_ok = true;
    if (local_cfg.use_tof_verification) {
        tof_ok = mg_filter_tof_samples(
            tof_samples,
            tof_count,
            local_cfg.min_valid_mm,
            local_cfg.max_valid_mm,
            &dist_mm
        );
    }

    if (!tof_ok) {
        dec.sensor_fault = true;
        dec.event_type = MG_EVT_SENSOR_FAULT;
        dec.should_transmit = true;
        dec.parcel_present = rtc->parcel_present;
        dec.filtered_distance_mm = 0u;
    } else if (wake_reason == MG_WAKE_COLD_BOOT && !rtc->calibrated) {
        rtc->baseline_mm = dist_mm;
        rtc->last_distance_mm = dist_mm;
        rtc->calibrated = true;
        rtc->parcel_present = false;
        dec.event_type = dec.low_battery ? MG_EVT_LOW_BATTERY : MG_EVT_HEARTBEAT;
        dec.should_transmit = true;
        dec.parcel_present = false;
        dec.filtered_distance_mm = dist_mm;
        if (dec.low_battery) rtc->low_battery_reported = true;
    } else if (!local_cfg.use_tof_verification) {
        /* Reed-only fallback mode */
        if (wake_reason == MG_WAKE_REED_EXT) {
            rtc->parcel_present = true;
            dec.event_type = MG_EVT_DELIVERY;
            dec.should_transmit = true;
        } else if (dec.low_battery && !rtc->low_battery_reported) {
            rtc->low_battery_reported = true;
            dec.event_type = MG_EVT_LOW_BATTERY;
            dec.should_transmit = true;
        } else {
            dec.event_type = MG_EVT_HEARTBEAT;
            dec.should_transmit = (wake_reason == MG_WAKE_TIMER_HEARTBEAT);
        }
        dec.parcel_present = rtc->parcel_present;
        dec.filtered_distance_mm = rtc->baseline_mm;
    } else {
        /* VL53L0X laser distance verification + hysteresis */
        uint16_t occupied_thresh = (rtc->baseline_mm > local_cfg.delivery_delta_mm)
            ? (uint16_t)(rtc->baseline_mm - local_cfg.delivery_delta_mm)
            : local_cfg.min_valid_mm;
        uint16_t clear_thresh = (uint16_t)(occupied_thresh + local_cfg.hysteresis_mm);
        if (clear_thresh > rtc->baseline_mm) clear_thresh = rtc->baseline_mm;

        bool was_present = rtc->parcel_present;
        bool now_present = was_present ? (dist_mm < clear_thresh) : (dist_mm <= occupied_thresh);

        /* Detect second parcel stacked on top (significant further drop >= delivery_delta_mm) */
        bool stacked_parcel = was_present && now_present &&
                              (rtc->last_distance_mm > dist_mm) &&
                              ((rtc->last_distance_mm - dist_mm) >= local_cfg.delivery_delta_mm);

        rtc->parcel_present = now_present;
        rtc->last_distance_mm = dist_mm;
        dec.parcel_present = now_present;
        dec.filtered_distance_mm = dist_mm;

        if ((!was_present && now_present) || stacked_parcel) {
            dec.event_type = MG_EVT_DELIVERY;
            dec.should_transmit = true;
        } else if (was_present && !now_present) {
            dec.event_type = MG_EVT_PICKUP;
            dec.should_transmit = true;
        } else if (wake_reason == MG_WAKE_REED_EXT) {
            dec.event_type = MG_EVT_DOOR_OPEN;
            dec.should_transmit = true;
        } else if (dec.low_battery && !rtc->low_battery_reported) {
            rtc->low_battery_reported = true;
            dec.event_type = MG_EVT_LOW_BATTERY;
            dec.should_transmit = true;
        } else {
            dec.event_type = MG_EVT_HEARTBEAT;
            dec.should_transmit = (wake_reason == MG_WAKE_TIMER_HEARTBEAT);
        }
    }

    if (!dec.low_battery) {
        rtc->low_battery_reported = false;
    }

    rtc->seq += 1u;
    dec.telemetry.version = MG_PROTO_VERSION;
    dec.telemetry.event_type = dec.event_type;
    dec.telemetry.flags =
        (dec.parcel_present ? MG_FLAG_PARCEL_PRESENT : 0u) |
        (reed_open ? MG_FLAG_REED_OPEN : 0u) |
        (dec.low_battery ? MG_FLAG_LOW_BATTERY : 0u) |
        (dec.sensor_fault ? MG_FLAG_SENSOR_FAULT : 0u);
    dec.telemetry.seq = rtc->seq;
    dec.telemetry.device_hash = device_hash;
    dec.telemetry.battery_mv = battery_mv;
    dec.telemetry.battery_pct = dec.battery_pct;
    dec.telemetry.distance_mm = dec.filtered_distance_mm;
    dec.telemetry.baseline_mm = rtc->baseline_mm;
    dec.telemetry.rssi_dbm = rssi_dbm;
    dec.telemetry.temp_c = 22;

    return dec;
}

double mg_estimate_battery_life_days(
    double capacity_mah,
    double sleep_ua,
    double active_ma,
    double active_ms_per_event,
    double events_per_day
) {
    if (capacity_mah <= 0.0 || sleep_ua < 0.0) return 0.0;
    double active_hours_per_day = (active_ms_per_event * events_per_day) / 3600000.0;
    if (active_hours_per_day > 24.0) active_hours_per_day = 24.0;
    double sleep_hours_per_day = 24.0 - active_hours_per_day;
    double daily_mah = (sleep_ua / 1000.0) * sleep_hours_per_day + active_ma * active_hours_per_day;
    if (daily_mah <= 0.0) return 0.0;
    return capacity_mah / daily_mah;
}
