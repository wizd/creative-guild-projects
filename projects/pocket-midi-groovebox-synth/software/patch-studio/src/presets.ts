import type { ChordTypeId, PocketSynthState, StepData, TrackPatch } from "./types.js";

function emptySteps(defaultNote: number, chordType: ChordTypeId = 1): StepData[] {
  return Array.from({ length: 16 }, () => ({
    active: false,
    accent: false,
    note: defaultNote,
    velocity: 100,
    gate7: 80,
    chordType,
  }));
}

export function defaultPatches(): [TrackPatch, TrackPatch, TrackPatch, TrackPatch] {
  return [
    { waveform: 2, level: 112, pan: 64, cutoff: 115, reso: 18, attack: 0, decay: 48, sustain: 0, release: 32, extra: 48, muted: false },
    { waveform: 3, level: 96, pan: 64, cutoff: 72, reso: 36, attack: 2, decay: 52, sustain: 48, release: 28, extra: 68, muted: false },
    { waveform: 0, level: 78, pan: 74, cutoff: 88, reso: 44, attack: 4, decay: 46, sustain: 58, release: 36, extra: 32, muted: false },
    { waveform: 0, level: 70, pan: 54, cutoff: 68, reso: 28, attack: 16, decay: 64, sustain: 64, release: 58, extra: 48, muted: false },
  ];
}

/** Preset 0: Exact 1:1 mirror of firmware/main/sequencer.c `ps_seq_load_demo_pattern()` */
export function createFirmwareDemoPreset(): PocketSynthState {
  const drumNotes = [36, 42, 42, 42, 38, 42, 46, 42, 36, 42, 36, 42, 38, 42, 39, 46];
  const drumVels = [122, 72, 84, 65, 118, 70, 92, 68, 120, 74, 102, 66, 120, 72, 108, 95];
  const drumSteps: StepData[] = drumNotes.map((note, s) => ({
    active: true,
    accent: s % 4 === 0,
    note,
    velocity: drumVels[s],
    gate7: 64,
    chordType: 0,
  }));

  const bassNotes = [38, -1, 38, 41, -1, 38, 43, -1, 45, -1, 43, -1, 41, 43, 38, -1];
  const bassSteps = emptySteps(36, 1);
  bassNotes.forEach((n, s) => {
    if (n >= 0) {
      bassSteps[s] = { active: true, accent: s === 0 || s === 8, note: n, velocity: s % 4 === 0 ? 115 : 96, gate7: 78, chordType: 0 };
    }
  });

  const leadNotes = [-1, -1, 69, -1, 72, -1, 74, 72, -1, 69, -1, 65, 69, -1, 62, -1];
  const leadSteps = emptySteps(60, 1);
  leadNotes.forEach((n, s) => {
    if (n >= 0) {
      leadSteps[s] = { active: true, accent: s === 6, note: n, velocity: 94, gate7: 74, chordType: 0 };
    }
  });

  const chordSteps = emptySteps(60, 1);
  const chords: Array<[number, number, ChordTypeId]> = [
    [0, 50, 1],
    [4, 46, 0],
    [8, 55, 1],
    [12, 57, 2],
  ];
  chords.forEach(([s, root, ct], i) => {
    chordSteps[s] = { active: true, accent: i === 0, note: root, velocity: 86, gate7: 115, chordType: ct };
  });

  return {
    name: "Berlin Electro (Firmware Demo)",
    schemaVersion: 1,
    bpm: 124.0,
    swingPct: 28,
    masterCutoff: 0.72,
    masterReso: 0.25,
    masterVolume: 0.85,
    patches: defaultPatches(),
    steps: [drumSteps, bassSteps, leadSteps, chordSteps],
  };
}

export function createAcidPocketPreset(): PocketSynthState {
  const s = createFirmwareDemoPreset();
  s.name = "Acid Pocket 132";
  s.bpm = 132.0;
  s.swingPct = 12;
  s.masterCutoff = 0.62;
  s.masterReso = 0.68;
  s.patches[1].extra = 96;
  s.patches[1].reso = 84;
  s.patches[2].waveform = 1;
  const acidBass = [36, 36, 48, 36, 39, 36, 43, 46, 36, 36, 48, 43, 41, 39, 36, 43];
  s.steps[1] = acidBass.map((note, idx) => ({
    active: idx % 5 !== 4,
    accent: idx % 3 === 0,
    note,
    velocity: idx % 3 === 0 ? 124 : 90,
    gate7: idx % 2 === 0 ? 55 : 95,
    chordType: 0,
  }));
  return s;
}

export function createLofiChordsPreset(): PocketSynthState {
  const s = createFirmwareDemoPreset();
  s.name = "Lo-Fi Midnight Chords";
  s.bpm = 88.0;
  s.swingPct = 52;
  s.masterCutoff = 0.50;
  s.masterReso = 0.18;
  s.patches[3].attack = 28;
  s.patches[3].release = 82;
  s.patches[3].extra = 96;
  const lofiDrums = [36, -1, 42, -1, 38, -1, 42, 36, -1, 42, 36, -1, 38, -1, 46, 37];
  s.steps[0] = lofiDrums.map((n, idx) => ({
    active: n >= 0,
    accent: idx === 0 || idx === 4 || idx === 12,
    note: n >= 0 ? n : 42,
    velocity: n === 36 || n === 38 ? 112 : 76,
    gate7: 64,
    chordType: 0,
  }));
  s.steps[3] = emptySteps(60, 4);
  ([
    [0, 53, 0],
    [6, 50, 4],
    [10, 48, 1],
    [14, 55, 3],
  ] as Array<[number, number, ChordTypeId]>).forEach(([idx, root, ct]) => {
    s.steps[3][idx] = { active: true, accent: idx === 0, note: root, velocity: 88, gate7: 120, chordType: ct };
  });
  return s;
}

export function createChipFunkPreset(): PocketSynthState {
  const s = createFirmwareDemoPreset();
  s.name = "Pocket Chip Funk";
  s.bpm = 114.0;
  s.swingPct = 36;
  s.masterCutoff = 0.86;
  s.masterReso = 0.34;
  s.patches[2].waveform = 1;
  s.patches[2].decay = 28;
  const funkLead = [64, 67, -1, 69, 71, -1, 69, 67, 64, -1, 62, 64, -1, 67, 71, 76];
  s.steps[2] = funkLead.map((n, idx) => ({
    active: n >= 0,
    accent: idx % 4 === 0,
    note: n >= 0 ? n : 64,
    velocity: 104,
    gate7: 58,
    chordType: 0,
  }));
  return s;
}

export const FACTORY_PRESETS: ReadonlyArray<() => PocketSynthState> = [
  createFirmwareDemoPreset,
  createAcidPocketPreset,
  createLofiChordsPreset,
  createChipFunkPreset,
];

export function cloneState(st: PocketSynthState): PocketSynthState {
  return JSON.parse(JSON.stringify(st)) as PocketSynthState;
}
