#ifndef QUOTECLOCK_RTC_DS3231_H
#define QUOTECLOCK_RTC_DS3231_H

#include <stdint.h>

typedef struct {
    uint16_t year;
    uint8_t month;
    uint8_t day;
    uint8_t hour;
    uint8_t minute;
    uint8_t second;
} qc_datetime_t;

int qc_rtc_init(void);
int qc_rtc_get_time(qc_datetime_t *dt);
int qc_rtc_set_time(const qc_datetime_t *dt);
int qc_rtc_arm_next_minute_alarm(void);
int qc_rtc_clear_alarm_flags(void);

#endif
