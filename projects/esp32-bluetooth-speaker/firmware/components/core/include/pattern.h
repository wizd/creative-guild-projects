// SPDX-License-Identifier: MIT
// On/off patterns for LEDs and the buzzer. No hardware access.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    const uint16_t *steps; // durations in ms, alternating on, off, on, ...
    uint8_t count;         // 0: constant off, 1: constant on
    bool loop;
} pattern_t;

typedef struct {
    const pattern_t *pattern;
    uint32_t started;
} pattern_player_t;

extern const pattern_t PATTERN_OFF;
extern const pattern_t PATTERN_ON;
extern const pattern_t PATTERN_PAIRING;     // fast blink
extern const pattern_t PATTERN_SEARCHING;   // short flash every 2 s
extern const pattern_t PATTERN_LOW_BATTERY; // 1 Hz blink
extern const pattern_t BEEP_LOW_BATTERY;    // two short beeps
extern const pattern_t BEEP_SHUTDOWN;       // three long beeps
extern const pattern_t BEEP_ACK;            // one click

void pattern_play(pattern_player_t *p, const pattern_t *pattern, uint32_t now_ms); // restart
void pattern_set(pattern_player_t *p, const pattern_t *pattern, uint32_t now_ms);  // keep phase if unchanged
bool pattern_level(const pattern_player_t *p, uint32_t now_ms);
uint32_t pattern_length(const pattern_t *pattern);
