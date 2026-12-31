#include "aquarium_ctrl.h"

#define FEEDER_DUMP_MOVE_MS    400ULL
#define FEEDER_DUMP_HOLD_MS    700ULL
#define FEEDER_RETURN_MOVE_MS  600ULL

void aqua_feeder_trigger(aqua_feeder_state_t *st, uint8_t portions,
                         uint64_t now_ms, uint64_t epoch_s)
{
    if (st == NULL) {
        return;
    }
    if (portions == 0U) {
        portions = 1U;
    }
    if (portions > 3U) {
        portions = 3U;
    }
    if (st->phase == AQUA_FEED_IDLE) {
        st->remaining_portions = portions;
        st->phase = AQUA_FEED_MOVING_DUMP;
        st->phase_started_ms = now_ms;
        st->feeds_today++;
        st->last_feed_epoch = epoch_s;
    }
}

void aqua_feeder_step(aqua_feeder_state_t *st, const aqua_config_t *cfg,
                      int32_t day_of_year, uint16_t minute_of_day,
                      bool time_valid, uint64_t now_ms, uint64_t epoch_s)
{
    if (st == NULL || cfg == NULL) {
        return;
    }

    /* Reset daily counter when date rolls over */
    if (time_valid && day_of_year != st->feeds_day_key) {
        st->feeds_day_key = day_of_year;
        st->feeds_today = 0U;
    }

    /* Check scheduled feed slots if idle and wall-clock time is valid */
    if (time_valid && st->phase == AQUA_FEED_IDLE) {
        int32_t minute_key = day_of_year * 1440 + (int32_t)(minute_of_day % 1440U);
        if (minute_key != st->last_triggered_minute_key) {
            uint8_t cur_h = (uint8_t)((minute_of_day / 60U) % 24U);
            uint8_t cur_m = (uint8_t)(minute_of_day % 60U);
            for (size_t i = 0; i < AQUA_FEED_SLOTS_MAX; ++i) {
                const aqua_feed_slot_t *slot = &cfg->feed_slots[i];
                if (slot->enabled && slot->hour == cur_h && slot->minute == cur_m) {
                    st->last_triggered_minute_key = minute_key;
                    aqua_feeder_trigger(st, slot->portions, now_ms, epoch_s);
                    break;
                }
            }
        }
    }

    /* Non-blocking servo sweep state machine (auto-detaches PWM at idle to prevent hum/heat) */
    uint64_t dt = (now_ms >= st->phase_started_ms) ? (now_ms - st->phase_started_ms) : 0ULL;
    switch (st->phase) {
        case AQUA_FEED_IDLE:
            aqua_hal_set_servo_pulse_us(0U);
            break;

        case AQUA_FEED_MOVING_DUMP:
            aqua_hal_set_servo_pulse_us(cfg->servo_dump_us);
            if (dt >= FEEDER_DUMP_MOVE_MS) {
                st->phase = AQUA_FEED_HOLDING_DUMP;
                st->phase_started_ms = now_ms;
            }
            break;

        case AQUA_FEED_HOLDING_DUMP:
            aqua_hal_set_servo_pulse_us(cfg->servo_dump_us);
            if (dt >= FEEDER_DUMP_HOLD_MS) {
                st->phase = AQUA_FEED_RETURNING;
                st->phase_started_ms = now_ms;
                aqua_hal_set_servo_pulse_us(cfg->servo_rest_us);
            }
            break;

        case AQUA_FEED_RETURNING:
            aqua_hal_set_servo_pulse_us(cfg->servo_rest_us);
            if (dt >= FEEDER_RETURN_MOVE_MS) {
                if (st->remaining_portions > 1U) {
                    st->remaining_portions--;
                    st->phase = AQUA_FEED_MOVING_DUMP;
                    st->phase_started_ms = now_ms;
                } else {
                    st->remaining_portions = 0U;
                    st->phase = AQUA_FEED_IDLE;
                    aqua_hal_set_servo_pulse_us(0U);
                }
            }
            break;
    }
}
