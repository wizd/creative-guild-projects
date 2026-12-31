// Tunes as data plus a tiny sequencer; the driver only has to play one frequency at a time.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct { uint16_t hz, ms; } note_t; // hz 0 = rest

typedef enum { MELODY_WORK_DONE, MELODY_BREAK_DONE, MELODY_CLICK, MELODY_COUNT } melody_id_t;

typedef struct {
    const note_t *notes;
    size_t count, index;
    int64_t note_end_ms;
    uint16_t hz; // what the buzzer should play now
} melody_t;

void melody_start(melody_t *m, melody_id_t id, int64_t now_ms);
void melody_stop(melody_t *m);
bool melody_playing(const melody_t *m);

// Call often; returns true when m->hz changed.
bool melody_tick(melody_t *m, int64_t now_ms);
