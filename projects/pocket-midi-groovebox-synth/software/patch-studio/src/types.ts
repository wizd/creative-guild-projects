export type TrackId = 0 | 1 | 2 | 3;

export type WaveformId = 0 | 1 | 2 | 3; // 0=Saw, 1=Square, 2=Tri, 3=FM

export type ChordTypeId = 0 | 1 | 2 | 3 | 4 | 5; // Maj7, Min7, Dom7, Sus4, Min9, Power5

export interface TrackPatch {
  waveform: WaveformId;
  level: number;    // 0..127
  pan: number;      // 0..127 (64 = center)
  cutoff: number;   // 0..127
  reso: number;     // 0..127
  attack: number;   // 0..127
  decay: number;    // 0..127
  sustain: number;  // 0..127
  release: number;  // 0..127
  extra: number;    // 0..127 (FM index / detune / stereo spread)
  muted: boolean;
}

export interface StepData {
  active: boolean;
  accent: boolean;
  note: number;       // MIDI 0..127
  velocity: number;   // 1..127
  gate7: number;      // 1..127
  chordType: ChordTypeId;
}

export interface PocketSynthState {
  name: string;
  schemaVersion: 1;
  bpm: number;            // 60.0 .. 200.0
  swingPct: number;       // 0 .. 75
  masterCutoff: number;   // 0.0 .. 1.0
  masterReso: number;     // 0.0 .. 1.0
  masterVolume: number;   // 0.0 .. 1.0
  patches: [TrackPatch, TrackPatch, TrackPatch, TrackPatch];
  steps: [StepData[], StepData[], StepData[], StepData[]];
}

export const TRACK_META: ReadonlyArray<{
  id: TrackId;
  short: string;
  label: string;
  color: string;
  engine: string;
}> = [
  { id: 0, short: "DRM", label: "Drums", color: "#ff6b4a", engine: "6-Voice Analog Drum Synth" },
  { id: 1, short: "BAS", label: "FM Bass", color: "#ffad33", engine: "2-OP FM + Resonant SVF" },
  { id: 2, short: "LED", label: "Poly Lead", color: "#28e7c5", engine: "4-Voice PolyBLEP Saw/Sq" },
  { id: 3, short: "CHD", label: "4V Chords", color: "#8b80ff", engine: "4-Voice Stereo Chord Engine" },
];

export const DRUM_NAMES: Record<number, string> = {
  36: "KICK",
  38: "SNARE",
  42: "CHAT",
  46: "OHAT",
  39: "CLAP",
  37: "RIM",
};

export const CHORD_NAMES: readonly string[] = ["Maj7", "Min7", "Dom7", "Sus4", "Min9", "Pow5"];

export const NOTE_NAMES: readonly string[] = [
  "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
];

export function formatMidiNote(note: number, trackId: TrackId): string {
  if (trackId === 0) return DRUM_NAMES[note] ?? `D${note}`;
  const n = Math.max(0, Math.min(127, Math.round(note)));
  return `${NOTE_NAMES[n % 12]}${Math.floor(n / 12) - 1}`;
}
