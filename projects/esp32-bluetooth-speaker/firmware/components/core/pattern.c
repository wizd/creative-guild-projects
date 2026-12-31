// SPDX-License-Identifier: MIT
#include "pattern.h"

#define STEPS(...) (const uint16_t[]){__VA_ARGS__}, sizeof((const uint16_t[]){__VA_ARGS__}) / sizeof(uint16_t)

const pattern_t PATTERN_OFF = {0};
const pattern_t PATTERN_ON = {STEPS(1000), true};
const pattern_t PATTERN_PAIRING = {STEPS(150, 150), true};
const pattern_t PATTERN_SEARCHING = {STEPS(100, 1900), true};
const pattern_t PATTERN_LOW_BATTERY = {STEPS(500, 500), true};
const pattern_t BEEP_LOW_BATTERY = {STEPS(80, 120, 80, 1), false};
const pattern_t BEEP_SHUTDOWN = {STEPS(300, 200, 300, 200, 300, 1), false};
const pattern_t BEEP_ACK = {STEPS(30, 1), false};

uint32_t pattern_length(const pattern_t *pattern)
{
    uint32_t total = 0;
    for (int i = 0; i < pattern->count; i++) {
        total += pattern->steps[i];
    }
    return total;
}

void pattern_play(pattern_player_t *p, const pattern_t *pattern, uint32_t now_ms)
{
    p->pattern = pattern;
    p->started = now_ms;
}

void pattern_set(pattern_player_t *p, const pattern_t *pattern, uint32_t now_ms)
{
    if (p->pattern != pattern) {
        pattern_play(p, pattern, now_ms);
    }
}

bool pattern_level(const pattern_player_t *p, uint32_t now_ms)
{
    const pattern_t *pat = p->pattern;
    if (!pat || pat->count == 0) {
        return false;
    }
    if (pat->count == 1) {
        return true;
    }
    uint32_t t = now_ms - p->started;
    uint32_t len = pattern_length(pat);
    if (t >= len) {
        if (!pat->loop) {
            return false;
        }
        t %= len;
    }
    for (int i = 0; i < pat->count; i++) {
        if (t < pat->steps[i]) {
            return (i & 1) == 0;
        }
        t -= pat->steps[i];
    }
    return false;
}
