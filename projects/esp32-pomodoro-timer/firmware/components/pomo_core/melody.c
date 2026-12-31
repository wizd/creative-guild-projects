#include "pomo_melody.h"

// The MLT-8530 resonates at 2.7 kHz, so the tunes sit two octaves up where it is loudest.
enum { G6 = 1568, A6 = 1760, B6 = 1976, C7 = 2093, D7 = 2349, E7 = 2637, G7 = 3136, C8 = 4186 };

static const note_t work_done[] = {
    {G6, 120}, {0, 30}, {C7, 120}, {0, 30}, {E7, 120}, {0, 30}, {G7, 240}, {0, 60}, {E7, 120}, {0, 30}, {G7, 480},
    {0, 300},
    {G6, 120}, {0, 30}, {C7, 120}, {0, 30}, {E7, 120}, {0, 30}, {G7, 240}, {0, 60}, {E7, 120}, {0, 30}, {C8, 600},
};
static const note_t break_done[] = {
    {E7, 150}, {0, 50}, {D7, 150}, {0, 50}, {C7, 300}, {0, 200}, {A6, 150}, {0, 50}, {B6, 150}, {0, 50}, {C7, 400},
};
static const note_t click[] = {{E7, 12}};

#define TUNE(t) {t, sizeof(t) / sizeof(t[0])}
static const struct { const note_t *notes; size_t count; } tunes[MELODY_COUNT] = {
    [MELODY_WORK_DONE] = TUNE(work_done), [MELODY_BREAK_DONE] = TUNE(break_done), [MELODY_CLICK] = TUNE(click),
};

void melody_start(melody_t *m, melody_id_t id, int64_t now_ms)
{
    *m = (melody_t){.notes = tunes[id].notes, .count = tunes[id].count};
    m->hz = m->notes[0].hz;
    m->note_end_ms = now_ms + m->notes[0].ms;
}

void melody_stop(melody_t *m)
{
    *m = (melody_t){0};
}

bool melody_playing(const melody_t *m)
{
    return m->index < m->count;
}

bool melody_tick(melody_t *m, int64_t now_ms)
{
    uint16_t before = m->hz;
    while (melody_playing(m) && now_ms >= m->note_end_ms) {
        if (++m->index < m->count) {
            m->hz = m->notes[m->index].hz;
            m->note_end_ms += m->notes[m->index].ms;
        } else {
            m->hz = 0;
        }
    }
    return m->hz != before;
}
