// Pomodoro state machine. Pure C: time is passed in, nothing here touches hardware.
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define POMO_MIN_MINUTES 1
#define POMO_MAX_MINUTES 99
#define POMO_MAX_ROUNDS 8

typedef enum { POMO_WORK, POMO_SHORT, POMO_LONG } pomo_phase_t;
typedef enum { POMO_READY, POMO_RUNNING, POMO_PAUSED } pomo_run_t;

typedef struct {
    uint8_t minutes[3]; // indexed by pomo_phase_t
    uint8_t rounds;     // work phases before a long break
    bool auto_start;    // start the next phase without waiting for a press
} pomo_plan_t;

typedef struct {
    pomo_plan_t plan;
    pomo_phase_t phase;
    pomo_run_t run;
    uint8_t round; // 1..plan.rounds
    uint32_t minute_ms;
    uint32_t total_ms;
    uint32_t remaining_ms; // exact only while not running, see pomo_remaining()
    int64_t deadline_ms;   // valid while running
} pomo_t;

void pomo_init(pomo_t *p, const pomo_plan_t *plan, uint32_t minute_ms);

// Apply a new plan. An untouched (READY) phase picks up its new length at once.
void pomo_set_plan(pomo_t *p, const pomo_plan_t *plan);

// Short press: start, pause or resume.
void pomo_press(pomo_t *p, int64_t now_ms);

// Long press: skip a running phase, otherwise cycle work -> short -> long.
void pomo_switch(pomo_t *p);

// Knob: one minute per step. Ignored while running. Returns true if the plan changed.
bool pomo_rotate(pomo_t *p, int steps);

// Returns true exactly once when the running phase ends; *finished tells which one.
bool pomo_tick(pomo_t *p, int64_t now_ms, pomo_phase_t *finished);

// Freeze a running timer, e.g. before the clock it relies on goes away.
void pomo_pause(pomo_t *p, int64_t now_ms);

uint32_t pomo_remaining(const pomo_t *p, int64_t now_ms);
uint16_t pomo_permille(const pomo_t *p, int64_t now_ms); // elapsed, 0..1000
