import type { ChordTypeId, PocketSynthState, StepData, TrackPatch, WaveformId } from "./types.js";

/**
 * Exact 1:1 TypeScript implementation of firmware/main/sysex_patch.c (310-byte 7-bit SysEx v1).
 */
export const SYSEX_DUMP_SIZE = 310;

function clamp7(v: number): number {
  return Math.max(0, Math.min(127, Math.round(v)));
}

export function encodeSysEx(state: PocketSynthState): Uint8Array {
  const out = new Uint8Array(SYSEX_DUMP_SIZE);
  let p = 0;

  out[p++] = 0xf0;
  out[p++] = 0x7d; // Non-commercial / Educational SysEx Manufacturer ID
  out[p++] = 0x50; // 'P'
  out[p++] = 0x53; // 'S'
  out[p++] = 0x01; // Version 1
  out[p++] = 0x01; // Full Pattern + Patch Dump

  const bpmX10 = Math.max(600, Math.min(2000, Math.round(state.bpm * 10)));
  out[p++] = (bpmX10 >> 7) & 0x7f;
  out[p++] = bpmX10 & 0x7f;
  out[p++] = clamp7(Math.min(75, state.swingPct));
  out[p++] = clamp7(state.masterCutoff * 127);
  out[p++] = clamp7(state.masterReso * 127);
  out[p++] = clamp7(state.masterVolume * 127);

  for (let t = 0; t < 4; t++) {
    const pt = state.patches[t];
    out[p++] = ((pt.waveform & 0x03) | (pt.muted ? 0x40 : 0x00)) & 0x7f;
    out[p++] = clamp7(pt.level);
    out[p++] = clamp7(pt.pan);
    out[p++] = clamp7(pt.cutoff);
    out[p++] = clamp7(pt.reso);
    out[p++] = clamp7(pt.attack);
    out[p++] = clamp7(pt.decay);
    out[p++] = clamp7(pt.sustain);
    out[p++] = clamp7(pt.release);
    out[p++] = clamp7(pt.extra);
  }

  for (let t = 0; t < 4; t++) {
    for (let s = 0; s < 16; s++) {
      const st = state.steps[t][s];
      const flags =
        (st.active ? 0x01 : 0x00) |
        (st.accent ? 0x02 : 0x00) |
        ((st.chordType & 0x07) << 2);
      out[p++] = flags & 0x7f;
      out[p++] = clamp7(st.note);
      out[p++] = clamp7(st.velocity);
      out[p++] = clamp7(st.gate7);
    }
  }

  let xsum = 0;
  for (let i = 6; i < 308; i++) {
    xsum ^= out[i];
  }
  out[p++] = xsum & 0x7f;
  out[p++] = 0xf7;
  return out;
}

export function decodeSysEx(buf: Uint8Array, name = "Imported SysEx"): PocketSynthState {
  if (buf.length !== SYSEX_DUMP_SIZE) {
    throw new Error(`Invalid SysEx length: expected ${SYSEX_DUMP_SIZE}, got ${buf.length}`);
  }
  if (
    buf[0] !== 0xf0 ||
    buf[1] !== 0x7d ||
    buf[2] !== 0x50 ||
    buf[3] !== 0x53 ||
    buf[4] !== 0x01 ||
    buf[5] !== 0x01 ||
    buf[SYSEX_DUMP_SIZE - 1] !== 0xf7
  ) {
    throw new Error("Invalid PocketSynth SysEx header/footer");
  }

  let xsum = 0;
  for (let i = 6; i < 308; i++) {
    if (buf[i] & 0x80) throw new Error(`Non-7-bit data byte at offset ${i}`);
    xsum ^= buf[i];
  }
  if ((xsum & 0x7f) !== buf[308]) {
    throw new Error(`SysEx checksum mismatch: expected ${xsum & 0x7f}, got ${buf[308]}`);
  }

  let p = 6;
  const bpmX10 = (buf[p] << 7) | buf[p + 1];
  p += 2;
  const bpm = Math.max(60, Math.min(200, bpmX10 / 10));
  const swingPct = Math.min(75, buf[p++]);
  const masterCutoff = buf[p++] / 127;
  const masterReso = buf[p++] / 127;
  const masterVolume = buf[p++] / 127;

  const patches: TrackPatch[] = [];
  for (let t = 0; t < 4; t++) {
    const wm = buf[p++];
    patches.push({
      waveform: (wm & 0x03) as WaveformId,
      muted: (wm & 0x40) !== 0,
      level: buf[p++],
      pan: buf[p++],
      cutoff: buf[p++],
      reso: buf[p++],
      attack: buf[p++],
      decay: buf[p++],
      sustain: buf[p++],
      release: buf[p++],
      extra: buf[p++],
    });
  }

  const steps: StepData[][] = [];
  for (let t = 0; t < 4; t++) {
    const row: StepData[] = [];
    for (let s = 0; s < 16; s++) {
      const flags = buf[p++];
      const ctRaw = (flags >> 2) & 0x07;
      row.push({
        active: (flags & 0x01) !== 0,
        accent: (flags & 0x02) !== 0,
        chordType: (ctRaw <= 5 ? ctRaw : 0) as ChordTypeId,
        note: buf[p++],
        velocity: buf[p++],
        gate7: buf[p++],
      });
    }
    steps.push(row);
  }

  return {
    name,
    schemaVersion: 1,
    bpm,
    swingPct,
    masterCutoff,
    masterReso,
    masterVolume,
    patches: patches as [TrackPatch, TrackPatch, TrackPatch, TrackPatch],
    steps: steps as [StepData[], StepData[], StepData[], StepData[]],
  };
}

export function exportPatchJson(state: PocketSynthState): string {
  return JSON.stringify(state, null, 2) + "\n";
}

export function parsePatchJson(raw: string): PocketSynthState {
  const obj = JSON.parse(raw) as Partial<PocketSynthState>;
  if (obj.schemaVersion !== 1 || !Array.isArray(obj.patches) || obj.patches.length !== 4 || !Array.isArray(obj.steps) || obj.steps.length !== 4) {
    throw new Error("Invalid PocketSynth JSON patch schema");
  }
  return obj as PocketSynthState;
}
