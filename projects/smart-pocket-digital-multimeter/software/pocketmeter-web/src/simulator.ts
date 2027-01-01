import type { MeterMode, SimulatorPreset, TelemetryFrame } from './types';

export const SIMULATOR_PRESETS: SimulatorPreset[] = [
  {
    id: 'mcu-3v3-rail',
    label: 'MCU 3.3V Rail (Wi-Fi TX Droop)',
    mode: 'DCV',
    description: 'ESP32 / Raspberry Pi 3.3V rail showing periodic 140mV TX current droop',
    defaultLow: 3.10,
    defaultHigh: 3.45,
  },
  {
    id: 'buck-12v-autorange',
    label: 'Auto-Range 3.3V <-> 12V Step',
    mode: 'DCV',
    description: 'Demonstrates 0-3.3V / 0-36V hysteresis auto-range switching without chatter',
    defaultLow: null,
    defaultHigh: 15.0,
  },
  {
    id: 'ac-12v-ripple',
    label: 'Low-Voltage AC 12Vrms Sine',
    mode: 'ACV',
    description: 'Safe 12Vrms transformer secondary True-RMS measurement (SELV <= 25Vrms)',
    defaultLow: 10.5,
    defaultHigh: 14.0,
  },
  {
    id: 'pwm-1khz-motor',
    label: 'PWM 1.0kHz Fan/Servo Signal',
    mode: 'PWM',
    description: '1.00 kHz square wave sweeping 25%..65% duty cycle on protected freq port',
    defaultLow: 500,
    defaultHigh: 2500,
  },
  {
    id: 'continuity-tap',
    label: 'Continuity Buzzer (<50 Ω Tap)',
    mode: 'CONT',
    description: 'Intermittent probe contact (<5 Ω trace vs open circuit) triggering <20ms beep',
    defaultLow: null,
    defaultHigh: null,
  },
  {
    id: 'resistor-4k7',
    label: 'Precision 4.70 kΩ Pull-Up',
    mode: 'OHM',
    description: 'Ratiometric resistance measurement on 20k auto-range with thermal drift',
    defaultLow: 4500,
    defaultHigh: 4900,
  },
  {
    id: 'diode-si-vf',
    label: '1N4148 Silicon Diode (0.68V Vf)',
    mode: 'DIODE',
    description: '1 mA constant-current forward voltage drop test',
    defaultLow: 0.55,
    defaultHigh: 0.80,
  },
  {
    id: 'usb-load-2a',
    label: 'USB-C 0-2A Load Transient',
    mode: 'DCA',
    description: 'Shunt current stepping 0.14A -> 1.42A across 200mA / 2A auto-range',
    defaultLow: null,
    defaultHigh: 1.80,
  },
  {
    id: 'selv-ovp-drill',
    label: 'SELV >36V Over-Voltage Drill',
    mode: 'DCV',
    description: 'Simulates an unsafe 38.4V spike to test SELV safety alert & voice warning',
    defaultLow: null,
    defaultHigh: 36.0,
  },
];

export class SignalSimulator {
  private presetId = SIMULATOR_PRESETS[0].id;
  private mode: MeterMode = 'DCV';
  private autoRange = true;
  private manualRangeIdx = 0;
  private hold = false;
  private heldValue = 0;
  private rel = false;
  private relOffset = 0;
  private lastRaw = 0;
  private tick = 0;
  private minVal = Number.POSITIVE_INFINITY;
  private maxVal = Number.NEGATIVE_INFINITY;
  private currentVRange: '3.3V' | '36V' = '3.3V';

  getPresetId(): string {
    return this.presetId;
  }

  getMode(): MeterMode {
    return this.mode;
  }

  setPreset(presetId: string): SimulatorPreset {
    const found = SIMULATOR_PRESETS.find((p) => p.id === presetId) ?? SIMULATOR_PRESETS[0];
    this.presetId = found.id;
    this.mode = found.mode;
    this.hold = false;
    this.rel = false;
    this.relOffset = 0;
    this.resetStats();
    return found;
  }

  setMode(mode: MeterMode): void {
    this.mode = mode;
    this.hold = false;
    this.rel = false;
    this.relOffset = 0;
    this.resetStats();
  }

  setAutoRange(auto: boolean, manualIdx?: number): void {
    this.autoRange = auto;
    if (!auto && typeof manualIdx === 'number') {
      this.manualRangeIdx = manualIdx;
    }
  }

  toggleHold(): boolean {
    if (!this.hold) {
      this.heldValue = this.rel ? this.lastRaw - this.relOffset : this.lastRaw;
    }
    this.hold = !this.hold;
    return this.hold;
  }

  toggleRel(): boolean {
    if (!this.rel) {
      this.rel = true;
      this.relOffset = this.lastRaw;
    } else {
      this.rel = false;
      this.relOffset = 0;
    }
    return this.rel;
  }

  resetStats(): void {
    this.minVal = Number.POSITIVE_INFINITY;
    this.maxVal = Number.NEGATIVE_INFINITY;
  }

  nextFrame(nowMs: number = Date.now()): TelemetryFrame {
    const t = this.tick * 0.2; // 5 Hz simulation step (200 ms)
    const ts_ms = this.tick * 200;
    this.tick += 1;

    // Deterministic gentle pseudo-noise (reproducible across tests)
    const noise = Math.sin(t * 7.3) * 0.003 + Math.cos(t * 13.1) * 0.002;

    let raw = 0;
    let rms = 0;
    let unit = 'V';
    let range = '3.3V';
    let freq_hz = 0;
    let duty_pct = 0;
    let continuity = false;
    let overload = false;
    let selv_warn = false;

    if (this.presetId === 'mcu-3v3-rail' && this.mode === 'DCV') {
      const droop = this.tick % 16 >= 12 ? -0.145 : 0;
      raw = 3.296 + droop + noise;
      rms = Math.abs(raw);
      unit = 'V';
    } else if (this.presetId === 'buck-12v-autorange' && this.mode === 'DCV') {
      const phase = Math.floor(this.tick / 15) % 2;
      raw = (phase === 0 ? 2.65 : 12.08) + noise * 4;
      rms = Math.abs(raw);
      unit = 'V';
    } else if (this.presetId === 'selv-ovp-drill' && this.mode === 'DCV') {
      const spike = this.tick % 14 >= 6;
      raw = (spike ? 38.42 : 24.15) + noise * 5;
      rms = Math.abs(raw);
      unit = 'V';
    } else if (this.mode === 'DCV') {
      raw = 4.985 + Math.sin(t * 0.8) * 0.04 + noise;
      rms = Math.abs(raw);
      unit = 'V';
    } else if (this.mode === 'ACV') {
      raw = 12.05 + Math.sin(t * 1.4) * 0.35 + noise * 8;
      rms = raw;
      freq_hz = 50.0;
      unit = 'V';
    } else if (this.mode === 'PWM') {
      freq_hz = 1000.0 + Math.sin(t * 0.6) * 18.0;
      duty_pct = 45.0 + Math.sin(t * 0.45) * 20.0;
      raw = freq_hz;
      rms = duty_pct;
      unit = 'Hz';
      range = '100kHz';
    } else if (this.mode === 'CONT') {
      const shorted = this.tick % 12 >= 5 && this.tick % 12 <= 9;
      raw = shorted ? 3.8 + Math.abs(noise) * 100 : 2000;
      continuity = raw < 50;
      overload = !shorted;
      rms = raw;
      unit = 'Ohm';
      range = 'CONT';
    } else if (this.mode === 'OHM') {
      raw = 4702.0 + Math.sin(t * 0.5) * 14.0;
      rms = raw;
      unit = 'Ohm';
      range = '20k';
    } else if (this.mode === 'DIODE') {
      raw = 0.682 + Math.sin(t * 0.7) * 0.004;
      rms = raw;
      unit = 'V';
      range = 'DIODE';
    } else if (this.mode === 'DCA') {
      const burst = this.tick % 18 >= 9;
      raw = (burst ? 1.42 : 0.145) + noise * 3;
      rms = Math.abs(raw);
      unit = 'A';
      range = Math.abs(raw) > 0.195 ? '2A' : '200mA';
      if (Math.abs(raw) > 2.05) {
        overload = true;
        selv_warn = true;
      }
    }

    // Hysteresis voltage range logic matching firmware 1:1
    if (this.mode === 'DCV' || this.mode === 'ACV') {
      if (this.autoRange) {
        if (this.currentVRange === '3.3V' && Math.abs(raw) > 3.15) {
          this.currentVRange = '36V';
        } else if (this.currentVRange === '36V' && Math.abs(raw) < 2.85) {
          this.currentVRange = '3.3V';
        }
        range = this.currentVRange;
      } else {
        range = this.manualRangeIdx === 0 ? '3.3V' : '36V';
      }
      if (this.mode === 'DCV' && Math.abs(raw) > 36.0) {
        overload = true;
        selv_warn = true;
      }
      if (this.mode === 'ACV' && rms > 25.0) {
        overload = true;
        selv_warn = true;
      }
    }

    this.lastRaw = raw;
    const relVal = this.rel ? raw - this.relOffset : raw;
    if (!overload) {
      if (relVal < this.minVal) this.minVal = relVal;
      if (relVal > this.maxVal) this.maxVal = relVal;
    }

    const safeMin = Number.isFinite(this.minVal) ? this.minVal : relVal;
    const safeMax = Number.isFinite(this.maxVal) ? this.maxVal : relVal;

    return {
      ts_ms,
      received_at: nowMs,
      mode: this.mode,
      range,
      auto_range: this.autoRange,
      value: this.hold ? this.heldValue : relVal,
      raw,
      unit,
      rms,
      min: safeMin,
      max: safeMax,
      freq_hz,
      duty_pct,
      hold: this.hold,
      rel: this.rel,
      rel_offset: this.relOffset,
      continuity,
      overload,
      selv_warn,
      batt_pct: 91,
    };
  }
}
