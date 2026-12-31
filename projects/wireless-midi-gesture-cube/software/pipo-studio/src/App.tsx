import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { CubeViewport3D } from './components/CubeViewport3D';
import { CurveEditor } from './components/CurveEditor';
import { MappingRack } from './components/MappingRack';
import { PacketMonitor } from './components/PacketMonitor';
import { SynthPanel } from './components/SynthPanel';
import { eulerDegToQuaternion, sampleGesturePreset } from './engine/ahrsSim';
import { mapToMidiCc } from './engine/curveMapper';
import {
  encodeBleMidiCc,
  encodeBleMidiNote,
  encodeOscFloatMessage,
  encodeUsbMidiCc,
  toHex,
} from './engine/protocolCodec';
import {
  DEFAULT_MAPPINGS,
  type AxisId,
  type AxisMappingConfig,
  type GestureDemoId,
  type MappedAxisRuntime,
  type PacketLogEntry,
  type SensorState,
  type SynthPatchId,
} from './engine/types';
import { PipoWebAudioSynth } from './engine/webAudioSynth';

const DRONE_CHORD = [48, 55, 60, 63, 67, 70]; // Cm9

export const App: React.FC = () => {
  const [lang, setLang] = useState<'zh' | 'en'>('zh');
  const [activeDemo, setActiveDemo] = useState<GestureDemoId>('manual');
  const [selectedAxis, setSelectedAxis] = useState<AxisId>('pitch');
  const [mappings, setMappings] = useState<AxisMappingConfig[]>(DEFAULT_MAPPINGS);
  const [sensor, setSensor] = useState<SensorState>(() => ({
    pitchDeg: 18,
    rollDeg: -22,
    yawDeg: 15,
    shake: 0.14,
    fsr: 0.32,
    quaternion: eulerDegToQuaternion(-22, 18, 15),
  }));

  const synthRef = useRef<PipoWebAudioSynth | null>(null);
  if (!synthRef.current) synthRef.current = new PipoWebAudioSynth();
  const synth = synthRef.current;

  const [audioEnabled, setAudioEnabled] = useState(false);
  const [patch, setPatch] = useState<SynthPatchId>('analog-pad');
  const [droneHold, setDroneHold] = useState(false);
  const [logs, setLogs] = useState<PacketLogEntry[]>([]);
  const [hwStatus, setHwStatus] = useState('Virtual Sandbox Mode (No Hardware Required)');

  const lastCcRef = useRef<Partial<Record<AxisId, number>>>({});
  const logIdRef = useRef(1);
  const midiOutputRef = useRef<MIDIOutput | null>(null);

  // Gesture preset animation loop (60fps)
  useEffect(() => {
    if (activeDemo === 'manual') return;
    let raf = 0;
    const start = performance.now();
    const step = (now: number) => {
      const t = (now - start) / 1000;
      setSensor(sampleGesturePreset(activeDemo, t));
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [activeDemo]);

  // Evaluate all 5 mapped axes deterministically
  const runtimes = useMemo<Record<AxisId, MappedAxisRuntime>>(() => {
    const rawMap: Record<AxisId, number> = {
      pitch: sensor.pitchDeg,
      roll: sensor.rollDeg,
      yaw: sensor.yawDeg,
      shake: sensor.shake,
      fsr: sensor.fsr,
    };
    const result = {} as Record<AxisId, MappedAxisRuntime>;
    for (const m of mappings) {
      const raw = rawMap[m.id];
      if (!m.enabled) {
        result[m.id] = { id: m.id, raw, normalized: 0, midiCcVal: 0, changed: false };
      } else {
        const { normalized, cc } = mapToMidiCc(raw, m);
        const prev = lastCcRef.current[m.id];
        const changed = prev === undefined || Math.abs(cc - prev) >= m.hysteresis;
        result[m.id] = { id: m.id, raw, normalized, midiCcVal: cc, changed };
      }
    }
    return result;
  }, [sensor, mappings]);

  // Emit protocol packets + modulate WebAudio synth whenever mapped CC changes
  useEffect(() => {
    const mod = {
      cutoffNorm: runtimes.pitch.normalized,
      vibratoNorm: runtimes.roll.normalized,
      panNorm: runtimes.yaw.normalized,
      resonanceNorm: runtimes.shake.normalized,
      expressionNorm: runtimes.fsr.normalized,
    };
    synth.applyModulation(mod);

    const nowMs = Date.now();
    const newEntries: PacketLogEntry[] = [];

    for (const m of mappings) {
      const rt = runtimes[m.id];
      if (!m.enabled || !rt.changed) continue;
      lastCcRef.current[m.id] = rt.midiCcVal;

      const ble = encodeBleMidiCc(m.midiChannel, m.midiCc, rt.midiCcVal, nowMs);
      const usb = encodeUsbMidiCc(m.midiChannel, m.midiCc, rt.midiCcVal, 0);
      const osc = encodeOscFloatMessage(m.oscAddress, rt.normalized);

      if (midiOutputRef.current) {
        midiOutputRef.current.send([0xb0 | ((m.midiChannel - 1) & 0x0f), m.midiCc & 0x7f, rt.midiCcVal & 0x7f]);
      }

      newEntries.push({
        id: logIdRef.current++,
        timestampMs: nowMs,
        protocol: 'BLE-MIDI',
        summary: `Ch${m.midiChannel} CC#${m.midiCc} = ${rt.midiCcVal} (${m.id})`,
        hex: toHex(ble),
      });
      newEntries.push({
        id: logIdRef.current++,
        timestampMs: nowMs,
        protocol: 'USB-MIDI',
        summary: `CIN 0x0B Ch${m.midiChannel} CC#${m.midiCc} = ${rt.midiCcVal}`,
        hex: toHex(usb),
      });
      newEntries.push({
        id: logIdRef.current++,
        timestampMs: nowMs,
        protocol: 'WiFi-OSC',
        summary: `${m.oscAddress} ${rt.normalized.toFixed(3)}`,
        hex: toHex(osc.slice(0, 16)) + (osc.length > 16 ? ' …' : ''),
      });
    }

    if (newEntries.length > 0) {
      setLogs((prev) => [...newEntries.reverse(), ...prev].slice(0, 48));
    }
  }, [runtimes, mappings, synth]);

  const handleUpdateManual = useCallback(
    (patchState: Partial<Pick<SensorState, 'pitchDeg' | 'rollDeg' | 'yawDeg' | 'shake' | 'fsr'>>) => {
      setSensor((prev) => {
        const next = { ...prev, ...patchState };
        next.quaternion = eulerDegToQuaternion(next.rollDeg, next.pitchDeg, next.yawDeg);
        return next;
      });
    },
    [],
  );

  const handleResetZero = useCallback(() => {
    setActiveDemo('manual');
    setSensor({
      pitchDeg: 0,
      rollDeg: 0,
      yawDeg: 0,
      shake: 0,
      fsr: 0,
      quaternion: eulerDegToQuaternion(0, 0, 0),
    });
  }, []);

  const handleToggleAudio = useCallback(async () => {
    if (audioEnabled) {
      synth.disable();
      setAudioEnabled(false);
      setDroneHold(false);
    } else {
      const ok = await synth.enable();
      setAudioEnabled(ok);
      if (ok && droneHold) {
        for (const n of DRONE_CHORD) synth.noteOn(n, 92);
      }
    }
  }, [audioEnabled, droneHold, synth]);

  const handleChangePatch = useCallback(
    (p: SynthPatchId) => {
      setPatch(p);
      synth.setPatch(p);
    },
    [synth],
  );

  const handleToggleDrone = useCallback(async () => {
    if (!droneHold) {
      if (!audioEnabled) {
        const ok = await synth.enable();
        setAudioEnabled(ok);
      }
      for (const n of DRONE_CHORD) synth.noteOn(n, 92);
      setDroneHold(true);
    } else {
      synth.allNotesOff();
      setDroneHold(false);
    }
  }, [audioEnabled, droneHold, synth]);

  const handleTriggerNote = useCallback(
    async (note: number, active: boolean) => {
      if (active && !audioEnabled) {
        const ok = await synth.enable();
        setAudioEnabled(ok);
      }
      if (active) {
        synth.noteOn(note, 108);
      } else if (!droneHold) {
        synth.noteOff(note);
      }
      const ble = encodeBleMidiNote(1, note, active ? 108 : 0, active, Date.now());
      setLogs((prev) =>
        [
          {
            id: logIdRef.current++,
            timestampMs: Date.now(),
            protocol: 'BLE-MIDI' as const,
            summary: `${active ? 'NoteOn' : 'NoteOff'} Ch1 #${note} vel ${active ? 108 : 0}`,
            hex: toHex(ble),
          },
          ...prev,
        ].slice(0, 48),
      );
    },
    [audioEnabled, droneHold, synth],
  );

  const handlePadPress = useCallback(
    (pressed: boolean) => {
      if (activeDemo !== 'manual') setActiveDemo('manual');
      handleUpdateManual({ fsr: pressed ? 0.92 : 0.0 });
      void handleTriggerNote(60, pressed);
    },
    [activeDemo, handleTriggerNote, handleUpdateManual],
  );

  const handleConnectWebMidi = useCallback(async () => {
    const nav = navigator as Navigator & { requestMIDIAccess?: () => Promise<MIDIAccess> };
    if (!nav.requestMIDIAccess) {
      setHwStatus('WebMIDI API unavailable in this browser — using virtual synth');
      return;
    }
    try {
      const access = await nav.requestMIDIAccess();
      const firstOut = Array.from(access.outputs.values())[0] ?? null;
      midiOutputRef.current = firstOut;
      setHwStatus(
        firstOut
          ? `WebMIDI Connected: ${firstOut.name ?? 'MIDI Output'}`
          : 'WebMIDI Ready (0 external MIDI ports detected)',
      );
    } catch {
      setHwStatus('WebMIDI permission denied — staying in virtual mode');
    }
  }, []);

  const handleConnectBle = useCallback(async () => {
    const nav = navigator as Navigator & {
      bluetooth?: { requestDevice: (opts: unknown) => Promise<{ name?: string }> };
    };
    if (!nav.bluetooth) {
      setHwStatus('WebBluetooth unavailable in this browser — virtual BLE-MIDI frames active');
      return;
    }
    try {
      const device = await nav.bluetooth.requestDevice({
        filters: [{ services: ['03b80e5a-ede8-4b33-a751-6ce34ec4c700'] }],
      });
      setHwStatus(`BLE-MIDI Linked: ${device.name ?? 'PipoCube-MIDI'}`);
    } catch {
      setHwStatus('BLE scan cancelled — virtual BLE-MIDI active');
    }
  }, []);

  const selectedMapping = mappings.find((m) => m.id === selectedAxis) ?? mappings[0];

  const handleUpdateMapping = useCallback((updated: AxisMappingConfig) => {
    setMappings((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
  }, []);

  const handleToggleAxis = useCallback((id: AxisId) => {
    setMappings((prev) => prev.map((m) => (m.id === id ? { ...m, enabled: !m.enabled } : m)));
  }, []);

  const modulation = {
    cutoffNorm: runtimes.pitch.normalized,
    vibratoNorm: runtimes.roll.normalized,
    panNorm: runtimes.yaw.normalized,
    resonanceNorm: runtimes.shake.normalized,
    expressionNorm: runtimes.fsr.normalized,
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true" />
          <div>
            <h1>PipoStudio · PipoCube</h1>
            <p>
              {lang === 'zh'
                ? '无线姿态感应音乐魔方控制器 · 3D 姿态映射工作室 & WebAudio 合成台 (MIT)'
                : 'Wireless IMU Gesture & Motion MIDI/OSC Controller Studio (MIT)'}
            </p>
          </div>
        </div>

        <div className="topbar-actions">
          <span className="status-chip">
            <span className="pulse-dot" />
            ESP32-S3 · ICM-42688-P · 200Hz
          </span>
          <button
            type="button"
            className="btn btn-ghost"
            data-testid="btn-lang-toggle"
            onClick={() => setLang((prev) => (prev === 'zh' ? 'en' : 'zh'))}
          >
            {lang === 'zh' ? 'EN' : '中文'}
          </button>
        </div>
      </header>

      <main className="studio-grid">
        <div className="col-left">
          <CubeViewport3D
            sensor={sensor}
            activeDemo={activeDemo}
            onSelectDemo={setActiveDemo}
            onUpdateManual={handleUpdateManual}
            onResetZero={handleResetZero}
            lang={lang}
          />
          <SynthPanel
            synth={synth}
            audioEnabled={audioEnabled}
            onToggleAudio={handleToggleAudio}
            patch={patch}
            onChangePatch={handleChangePatch}
            droneHold={droneHold}
            onToggleDrone={handleToggleDrone}
            modulation={modulation}
            onPadPress={handlePadPress}
            onTriggerNote={handleTriggerNote}
            lang={lang}
          />
        </div>

        <div className="col-right">
          <MappingRack
            mappings={mappings}
            runtimes={runtimes}
            selectedAxis={selectedAxis}
            onSelectAxis={setSelectedAxis}
            onToggleAxis={handleToggleAxis}
            lang={lang}
          />
          <CurveEditor
            mapping={selectedMapping}
            runtime={runtimes[selectedMapping.id]}
            onChange={handleUpdateMapping}
            lang={lang}
          />
          <PacketMonitor
            logs={logs}
            mappings={mappings}
            onImportMappings={setMappings}
            onClearLogs={() => setLogs([])}
            hwStatus={hwStatus}
            onConnectWebMidi={handleConnectWebMidi}
            onConnectBle={handleConnectBle}
            lang={lang}
          />
        </div>
      </main>
    </div>
  );
};
