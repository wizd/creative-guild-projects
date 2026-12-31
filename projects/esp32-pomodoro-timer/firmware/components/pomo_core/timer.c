#include "pomo_timer.h"

static uint8_t clamp_minutes(int m)
{
    return m < POMO_MIN_MINUTES ? POMO_MIN_MINUTES : m > POMO_MAX_MINUTES ? POMO_MAX_MINUTES : m;
}

static void enter(pomo_t *p, pomo_phase_t phase)
{
    p->phase = phase;
    p->run = POMO_READY;
    p->total_ms = p->remaining_ms = p->plan.minutes[phase] * p->minute_ms;
}

// The phase that follows the current one, updating the round counter.
static void advance(pomo_t *p)
{
    if (p->phase == POMO_WORK) {
        enter(p, p->round >= p->plan.rounds ? POMO_LONG : POMO_SHORT);
        return;
    }
    p->round = p->phase == POMO_LONG || p->round >= p->plan.rounds ? 1 : p->round + 1;
    enter(p, POMO_WORK);
}

void pomo_init(pomo_t *p, const pomo_plan_t *plan, uint32_t minute_ms)
{
    *p = (pomo_t){.plan = *plan, .round = 1, .minute_ms = minute_ms};
    enter(p, POMO_WORK);
}

void pomo_set_plan(pomo_t *p, const pomo_plan_t *plan)
{
    p->plan = *plan;
    if (p->round > plan->rounds)
        p->round = plan->rounds;
    if (p->run == POMO_READY)
        enter(p, p->phase);
}

void pomo_pause(pomo_t *p, int64_t now_ms)
{
    if (p->run == POMO_RUNNING) {
        p->remaining_ms = pomo_remaining(p, now_ms);
        p->run = POMO_PAUSED;
    }
}

void pomo_press(pomo_t *p, int64_t now_ms)
{
    if (p->run == POMO_RUNNING) {
        pomo_pause(p, now_ms);
    } else {
        p->deadline_ms = now_ms + p->remaining_ms;
        p->run = POMO_RUNNING;
    }
}

void pomo_switch(pomo_t *p)
{
    if (p->run == POMO_RUNNING)
        advance(p);
    else
        enter(p, (p->phase + 1) % 3);
}

bool pomo_rotate(pomo_t *p, int steps)
{
    if (p->run == POMO_RUNNING || steps == 0)
        return false;
    if (p->run == POMO_READY) {
        uint8_t minutes = clamp_minutes(p->plan.minutes[p->phase] + steps);
        bool changed = minutes != p->plan.minutes[p->phase];
        p->plan.minutes[p->phase] = minutes;
        enter(p, p->phase);
        return changed;
    }
    // Paused: add or remove time from this phase only, the elapsed part stays elapsed.
    int64_t elapsed = (int64_t)p->total_ms - p->remaining_ms;
    int64_t left = (int64_t)p->remaining_ms + (int64_t)steps * p->minute_ms;
    int64_t max = (int64_t)POMO_MAX_MINUTES * p->minute_ms;
    p->remaining_ms = left < p->minute_ms ? p->minute_ms : left > max ? max : left;
    p->total_ms = elapsed + p->remaining_ms;
    return false;
}

bool pomo_tick(pomo_t *p, int64_t now_ms, pomo_phase_t *finished)
{
    if (p->run != POMO_RUNNING || now_ms < p->deadline_ms)
        return false;
    *finished = p->phase;
    advance(p);
    if (p->plan.auto_start)
        pomo_press(p, now_ms);
    return true;
}

uint32_t pomo_remaining(const pomo_t *p, int64_t now_ms)
{
    if (p->run != POMO_RUNNING)
        return p->remaining_ms;
    return now_ms >= p->deadline_ms ? 0 : (uint32_t)(p->deadline_ms - now_ms);
}

uint16_t pomo_permille(const pomo_t *p, int64_t now_ms)
{
    return p->total_ms ? (uint64_t)(p->total_ms - pomo_remaining(p, now_ms)) * 1000 / p->total_ms : 0;
}
