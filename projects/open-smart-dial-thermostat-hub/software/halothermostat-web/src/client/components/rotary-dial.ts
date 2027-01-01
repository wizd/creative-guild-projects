import type { ThermostatState } from '../../shared/types.js';

const MIN_TEMP = 10.0;
const MAX_TEMP = 32.0;
const ARC_START_DEG = 135; // bottom-left
const ARC_SWEEP_DEG = 270; // clockwise to bottom-right

function tempToAngleDeg(temp: number): number {
  const ratio = Math.max(0, Math.min(1, (temp - MIN_TEMP) / (MAX_TEMP - MIN_TEMP)));
  return ARC_START_DEG + ratio * ARC_SWEEP_DEG;
}

function polarToXY(cx: number, cy: number, r: number, deg: number): [number, number] {
  const rad = (deg * Math.PI) / 180;
  return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
}

export interface DialCallbacks {
  onChangeTarget: (newTempC: number) => void;
}

export function renderRotaryDial(
  mount: HTMLElement,
  state: ThermostatState,
  lang: 'zh' | 'en',
  cb: DialCallbacks,
): void {
  const cx = 144;
  const cy = 144;
  const target = state.target_temp_c;
  const targetDeg = tempToAngleDeg(target);
  const ambientDeg = tempToAngleDeg(state.fused_temp_c);

  // Action accent color matches Phase 1 obsidian dial aesthetics & validated palette
  let accent = '#8a95a3';
  let statusText = lang === 'zh' ? '待机 IDLE' : 'IDLE';
  let statusIcon = '○';
  if (state.preset === 'eco_away') {
    accent = 'var(--series-3)';
    statusText = lang === 'zh' ? '离家节能 ECO' : 'ECO AWAY';
    statusIcon = '🍃';
  } else if (state.action === 'heating') {
    accent = 'var(--series-2)';
    statusText = lang === 'zh' ? '制热中 HEATING' : 'HEATING';
    statusIcon = '♨';
  } else if (state.action === 'cooling') {
    accent = 'var(--series-1)';
    statusText = lang === 'zh' ? '制冷中 COOLING' : 'COOLING';
    statusIcon = '❄';
  } else if (state.action === 'locked_out') {
    accent = 'var(--status-warn)';
    const m = Math.floor(state.lockout_remaining_s / 60);
    const s = String(state.lockout_remaining_s % 60).padStart(2, '0');
    statusText = lang === 'zh' ? `防短循环保护 ${m}:${s}` : `COMP GUARD ${m}:${s}`;
    statusIcon = '⏱';
  } else if (state.action === 'fan') {
    accent = 'var(--series-3)';
    statusText = lang === 'zh' ? '送风中 FAN' : 'FAN';
    statusIcon = '✦';
  }

  // Generate 72 crisp fluted outer bezel grooves (representing the 144-flute Phase 1 bezel)
  let flutes = '';
  for (let i = 0; i < 72; i++) {
    const a = i * 5;
    const [x1, y1] = polarToXY(cx, cy, 134, a);
    const [x2, y2] = polarToXY(cx, cy, 142, a);
    flutes += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="rgba(45,35,22,0.34)" stroke-width="1.3" />`;
  }

  // Generate 54 radial scale ticks inside the circular 2.1" IPS face
  let scaleTicks = '';
  for (let i = 0; i <= 54; i++) {
    const deg = ARC_START_DEG + (i / 54) * ARC_SWEEP_DEG;
    const isMajor = i % 6 === 0;
    const rOut = 92;
    const rIn = isMajor ? 82 : 86;
    const [x1, y1] = polarToXY(cx, cy, rIn, deg);
    const [x2, y2] = polarToXY(cx, cy, rOut, deg);
    const active = deg <= targetDeg + 0.5;
    const stroke = active ? accent : 'rgba(205,216,228,0.28)';
    scaleTicks += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${stroke}" stroke-width="${isMajor ? 2 : 1.2}" stroke-linecap="round" />`;
  }

  const [dotX, dotY] = polarToXY(cx, cy, 94, targetDeg);
  const [ambX, ambY] = polarToXY(cx, cy, 77, ambientDeg);

  // Arc stroke from start to target
  const [asX, asY] = polarToXY(cx, cy, 94, ARC_START_DEG);
  const largeArc = targetDeg - ARC_START_DEG > 180 ? 1 : 0;
  const activeArcPath = `M ${asX.toFixed(1)} ${asY.toFixed(1)} A 94 94 0 ${largeArc} 1 ${dotX.toFixed(1)} ${dotY.toFixed(1)}`;

  const awakeOpacity = state.proximity_awake ? 1 : 0.48;

  mount.innerHTML = `
    <div class="dial-svg-wrap" id="dial-interactive" role="slider" tabindex="0"
         aria-label="Target Temperature" aria-valuemin="${MIN_TEMP}" aria-valuemax="${MAX_TEMP}" aria-valuenow="${target.toFixed(1)}">
      <svg viewBox="0 0 288 288" width="288" height="288">
        <defs>
          <linearGradient id="bezelGrad" x1="15%" y1="10%" x2="85%" y2="90%">
            <stop offset="0%" stop-color="#f0e3cc" />
            <stop offset="48%" stop-color="#c4ae8c" />
            <stop offset="100%" stop-color="#877355" />
          </linearGradient>
          <radialGradient id="obsidianFace" cx="42%" cy="32%" r="65%">
            <stop offset="0%" stop-color="#1d2c3a" />
            <stop offset="100%" stop-color="#0d1721" />
          </radialGradient>
        </defs>
        <!-- Outer fluted champagne bezel (Ø86mm) -->
        <circle cx="${cx}" cy="${cy}" r="142" fill="url(#bezelGrad)" />
        ${flutes}
        <!-- Inner chamfer & fixed obsidian fascia (Ø79.5mm) -->
        <circle cx="${cx}" cy="${cy}" r="131" fill="#121c26" stroke="#e5d7be" stroke-width="1.2" />
        <!-- Circular 2.1" 480x480 IPS display aperture (Ø54mm) -->
        <circle cx="${cx}" cy="${cy}" r="102" fill="url(#obsidianFace)" stroke="rgba(255,255,255,0.12)" stroke-width="1" />
        <g style="opacity:${awakeOpacity}; transition: opacity 260ms ease;">
          ${scaleTicks}
          <path d="${activeArcPath}" fill="none" stroke="${accent}" stroke-width="2.5" stroke-linecap="round" />
          <!-- Current ambient marker inside ring -->
          <circle cx="${ambX.toFixed(1)}" cy="${ambY.toFixed(1)}" r="3" fill="#c3c2b7" />
          <!-- Glowing setpoint knob dot -->
          <circle cx="${dotX.toFixed(1)}" cy="${dotY.toFixed(1)}" r="6" fill="#ffffff" stroke="${accent}" stroke-width="2.5" />
          <!-- Status & Action -->
          <text x="${cx}" y="90" text-anchor="middle" fill="${accent}" font-size="14">${statusIcon}</text>
          <text x="${cx}" y="106" text-anchor="middle" fill="#d7dce2" font-size="10.5" font-weight="650" letter-spacing="1.4">${statusText}</text>
          <!-- Hero Setpoint Readout -->
          <text x="${cx}" y="158" text-anchor="middle" fill="#f7f7f5" font-size="50" font-weight="450" id="dial-target-readout">${target.toFixed(1)}°</text>
          <text x="${cx}" y="177" text-anchor="middle" fill="#9fb0c1" font-size="10" letter-spacing="1.8">SET  /  °C</text>
          <!-- Ambient Fused Temp + Humidity -->
          <text x="${cx}" y="205" text-anchor="middle" fill="#e5e8ec" font-size="13.5" font-weight="500" id="dial-ambient-readout">⌂ ${state.fused_temp_c.toFixed(1)}°   |   💧 ${Math.round(state.fused_humidity_rh)}%</text>
        </g>
        <!-- Bottom 6 o'clock smoked 940nm VCNL4040 IR proximity window -->
        <rect x="${cx - 17}" y="255" width="34" height="10" rx="5" fill="#060a0e" stroke="rgba(229,215,190,0.32)" stroke-width="1" />
        <circle cx="${cx}" cy="260" r="2.2" fill="${state.proximity_awake ? '#3987e5' : '#2c3a47'}" />
      </svg>
    </div>
    <div class="dial-step-bar">
      <button type="button" class="step-btn" id="btn-temp-down" aria-label="Decrease setpoint 0.5°C">−</button>
      <span class="dial-meta-caption">${lang === 'zh' ? '步进 0.5°C · 本机补偿' : 'Step 0.5°C · SHT41 Comp'} ${state.local_comp_temp_c.toFixed(1)}°C</span>
      <button type="button" class="step-btn" id="btn-temp-up" aria-label="Increase setpoint 0.5°C">+</button>
    </div>
  `;

  const applyDelta = (delta: number): void => {
    const next = Math.round(Math.max(MIN_TEMP, Math.min(MAX_TEMP, target + delta)) * 2) / 2;
    if (next !== target) cb.onChangeTarget(next);
  };

  mount.querySelector('#btn-temp-down')?.addEventListener('click', () => applyDelta(-0.5));
  mount.querySelector('#btn-temp-up')?.addEventListener('click', () => applyDelta(+0.5));

  const dialEl = mount.querySelector('#dial-interactive') as HTMLElement | null;
  if (!dialEl) return;

  dialEl.addEventListener('wheel', (e) => {
    e.preventDefault();
    applyDelta(e.deltaY < 0 ? 0.5 : -0.5);
  });

  dialEl.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowUp' || e.key === 'ArrowRight') {
      e.preventDefault();
      applyDelta(0.5);
    } else if (e.key === 'ArrowDown' || e.key === 'ArrowLeft') {
      e.preventDefault();
      applyDelta(-0.5);
    }
  });

  let dragging = false;
  const pointerToTemp = (ev: PointerEvent): number => {
    const rect = dialEl.getBoundingClientRect();
    const dx = ev.clientX - (rect.left + rect.width / 2);
    const dy = ev.clientY - (rect.top + rect.height / 2);
    let deg = (Math.atan2(dy, dx) * 180) / Math.PI;
    if (deg < 0) deg += 360;
    // Map clockwise from ARC_START_DEG (135°) over 270° sweep
    let rel = deg - ARC_START_DEG;
    if (rel < 0) rel += 360;
    if (rel > 315) rel = 0;
    if (rel > ARC_SWEEP_DEG) rel = ARC_SWEEP_DEG;
    const raw = MIN_TEMP + (rel / ARC_SWEEP_DEG) * (MAX_TEMP - MIN_TEMP);
    return Math.round(raw * 2) / 2;
  };

  dialEl.addEventListener('pointerdown', (e) => {
    dragging = true;
    dialEl.setPointerCapture(e.pointerId);
    const val = pointerToTemp(e);
    if (val !== target) cb.onChangeTarget(val);
  });
  dialEl.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const val = pointerToTemp(e);
    if (val !== target) cb.onChangeTarget(val);
  });
  dialEl.addEventListener('pointerup', () => {
    dragging = false;
  });
}
