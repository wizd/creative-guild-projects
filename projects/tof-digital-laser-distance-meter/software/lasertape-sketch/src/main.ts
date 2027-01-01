import { LaserTapeBridge, type ConnectionTransport } from './device.js';
import {
  appendWallSegment,
  buildClosingSegment,
  calcQuickGeometry,
  computeFloorPlanMetrics,
  exportFloorPlanSvg,
  exportMeasurementsCsv,
  formatDistance,
} from './geometry.js';
import { renderInteractiveFloorPlanSvg } from './renderer.js';
import { DEMO_PRESETS, OfflineLaserSimulator } from './simulator.js';
import type { DatumMode, DisplayUnit, MeasurementFrame, MeasureMode, WallSegment } from './types.js';

interface AppState {
  roomName: string;
  unit: DisplayUnit;
  datum: DatumMode;
  mode: MeasureMode;
  headingDeg: number;
  simRawDistanceMm: number;
  simPitchDeg: number;
  simRollDeg: number;
  continuousTimer: number | null;
  latestFrame: MeasurementFrame;
  segments: WallSegment[];
  transport: ConnectionTransport;
  statusMessage: string;
}

const simulator = new OfflineLaserSimulator();

const state: AppState = {
  roomName: 'L-Shaped Living Room',
  unit: 'mm',
  datum: 'rear',
  mode: 'single',
  headingDeg: 0,
  simRawDistanceMm: 3112,
  simPitchDeg: 0.1,
  simRollDeg: -0.2,
  continuousTimer: null,
  latestFrame: simulator.sampleFrame({
    rawDistanceMm: 3112,
    datum: 'rear',
    mode: 'single',
    pitchDeg: 0.1,
    rollDeg: -0.2,
  }),
  segments: [],
  transport: 'offline-sim',
  statusMessage: 'Offline Simulator Ready (WebBLE / WebSerial Standby)',
};

function byId<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing DOM element #${id}`);
  return el as T;
}

function triggerDownload(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function updateLiveScreen(frame: MeasurementFrame): void {
  state.latestFrame = frame;
  byId('screen-dist').textContent = formatDistance(frame.distanceMm, state.unit);
  byId('screen-dist-sub').textContent =
    state.unit === 'mm' ? `${(frame.distanceMm / 1000).toFixed(3)} m` : `${Math.round(frame.distanceMm)} mm`;
  byId('screen-mode').textContent = frame.mode.toUpperCase();
  byId('screen-datum').textContent =
    frame.datum === 'rear' ? 'REAR +88mm' : frame.datum === 'tripod' ? 'TRIPOD +44mm' : 'FRONT 0mm';
  byId('screen-batt').textContent = `${frame.batteryPct}%`;

  const pitchText = `${frame.pitchDeg >= 0 ? '+' : ''}${frame.pitchDeg.toFixed(1)}°`;
  const rollText = `${frame.rollDeg >= 0 ? '+' : ''}${frame.rollDeg.toFixed(1)}°`;
  byId('bubble-pitch').textContent = pitchText;
  byId('bubble-roll').textContent = rollText;

  const lockBadge = byId('bubble-lock');
  lockBadge.textContent = frame.levelLocked ? 'LEVEL LOCKED (±0.5°)' : 'TILTED';
  lockBadge.className = frame.levelLocked ? 'badge badge-ok' : 'badge badge-warn';

  // Position bubble dot inside 110x110 dial (max +/-40 px for +/-15 deg)
  const dot = byId('bubble-dot');
  const clampedX = Math.max(-38, Math.min(38, (frame.rollDeg / 15) * 38));
  const clampedY = Math.max(-38, Math.min(38, (-frame.pitchDeg / 15) * 38));
  dot.style.transform = `translate(${clampedX.toFixed(1)}px, ${clampedY.toFixed(1)}px)`;
  dot.className = frame.levelLocked ? 'bubble-dot locked' : 'bubble-dot';
}

function renderAll(): void {
  updateLiveScreen(state.latestFrame);

  // Status pill
  const statusEl = byId('conn-status');
  statusEl.textContent = state.statusMessage;
  statusEl.dataset.transport = state.transport;

  // Floor plan SVG
  const canvasHost = byId('canvas-host');
  canvasHost.innerHTML = renderInteractiveFloorPlanSvg(
    state.segments,
    state.unit,
    state.headingDeg,
    state.latestFrame.distanceMm,
  );

  // Metrics KPIs
  const metrics = computeFloorPlanMetrics(state.segments);
  const quick = calcQuickGeometry(state.segments);
  byId('kpi-walls').textContent = String(metrics.segmentCount);
  byId('kpi-area').textContent = `${metrics.areaM2.toFixed(2)} m²`;
  byId('kpi-perimeter').textContent = `${(metrics.perimeterMm / 1000).toFixed(2)} m`;
  byId('kpi-gap').textContent = metrics.isClosed
    ? 'CLOSED (0 mm)'
    : `${metrics.closureGapMm.toFixed(0)} mm`;

  byId('quick-area').textContent = quick.areaM2 !== null ? `${quick.areaM2.toFixed(2)} m²` : '—';
  byId('quick-vol').textContent = quick.volumeM3 !== null ? `${quick.volumeM3.toFixed(2)} m³` : '—';
  byId('quick-pyth').textContent =
    quick.pythagorasHeightMm !== null ? `${Math.round(quick.pythagorasHeightMm)} mm` : '—';

  // Notes table
  const tbody = byId('notes-tbody');
  if (state.segments.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty-row">No walls captured yet. Click "Run Demo Room" or "Capture Wall".</td></tr>`;
  } else {
    tbody.innerHTML = state.segments
      .map(
        (s) => `
      <tr>
        <td class="mono">#${s.id}</td>
        <td><input class="note-input" data-edit-id="${s.id}" value="${s.label.replace(/"/g, '&quot;')}" aria-label="Wall ${s.id} label" /></td>
        <td class="mono strong">${Math.round(s.lengthMm)} mm <span class="muted">(${(s.lengthMm / 1000).toFixed(2)}m)</span></td>
        <td class="mono">${s.angleDeg.toFixed(0)}°</td>
        <td class="mono">${s.datum.toUpperCase()}</td>
        <td class="mono">${s.pitchDeg.toFixed(1)}° / ${s.rollDeg.toFixed(1)}° ${s.levelLocked ? '✓' : '!'}</td>
      </tr>`,
      )
      .join('');
    tbody.querySelectorAll<HTMLInputElement>('input[data-edit-id]').forEach((inp) => {
      inp.addEventListener('change', () => {
        const id = Number(inp.dataset.editId);
        const seg = state.segments.find((item) => item.id === id);
        if (seg) {
          seg.label = inp.value.trim() || `Wall W${id}`;
          renderAll();
        }
      });
    });
  }

  // Sync heading active buttons
  document.querySelectorAll<HTMLButtonElement>('button[data-heading]').forEach((btn) => {
    btn.classList.toggle('active', Number(btn.dataset.heading) === state.headingDeg);
  });
}

function captureCurrentWall(customLabel?: string, customAngle?: number): void {
  const angle = customAngle ?? state.headingDeg;
  const seg = appendWallSegment(state.segments, state.latestFrame.distanceMm, angle, {
    label: customLabel,
    datum: state.latestFrame.datum,
    pitchDeg: state.latestFrame.pitchDeg,
    rollDeg: state.latestFrame.rollDeg,
    levelLocked: state.latestFrame.levelLocked,
  });
  state.segments.push(seg);
  // Auto-advance clockwise 90 degrees for fast room perimeter surveying
  state.headingDeg = (angle + 90) % 360;
  renderAll();
}

function loadPresetDemo(presetId: string): void {
  const preset = DEMO_PRESETS.find((p) => p.id === presetId) ?? DEMO_PRESETS[0];
  state.roomName = preset.name;
  (byId<HTMLInputElement>('room-name-input')).value = preset.name;
  state.segments = [];
  for (const step of preset.steps) {
    const frame = simulator.sampleFrame({
      rawDistanceMm: step.lengthMm - (state.datum === 'rear' ? 88 : state.datum === 'tripod' ? 44 : 0),
      datum: state.datum,
      mode: 'single',
      pitchDeg: step.pitchDeg,
      rollDeg: step.rollDeg,
      jitter: false,
    });
    state.latestFrame = frame;
    const seg = appendWallSegment(state.segments, frame.distanceMm, step.angleDeg, {
      label: step.label,
      datum: frame.datum,
      pitchDeg: frame.pitchDeg,
      rollDeg: frame.rollDeg,
      levelLocked: frame.levelLocked,
    });
    state.segments.push(seg);
  }
  state.headingDeg = 270;
  renderAll();
}

function init(): void {
  const bridge = new LaserTapeBridge({
    onFrame: (frame) => {
      state.latestFrame = frame;
      if (frame.mode === 'single') {
        captureCurrentWall();
      } else {
        renderAll();
      }
    },
    onStatus: (transport, msg) => {
      state.transport = transport;
      state.statusMessage = msg;
      renderAll();
    },
  });

  // Populate demo preset dropdown
  const presetSel = byId<HTMLSelectElement>('preset-select');
  presetSel.innerHTML = DEMO_PRESETS.map(
    (p) => `<option value="${p.id}">${p.name}</option>`,
  ).join('');

  byId('btn-webble').addEventListener('click', () => void bridge.connectWebBle());
  byId('btn-webserial').addEventListener('click', () => void bridge.connectWebSerial());
  byId('btn-run-demo').addEventListener('click', () => loadPresetDemo(presetSel.value));

  byId<HTMLInputElement>('room-name-input').addEventListener('input', (e) => {
    state.roomName = (e.target as HTMLInputElement).value.trim() || 'Untitled Room';
  });

  byId<HTMLSelectElement>('unit-select').addEventListener('change', (e) => {
    state.unit = (e.target as HTMLSelectElement).value as DisplayUnit;
    renderAll();
  });

  byId<HTMLSelectElement>('datum-select').addEventListener('change', (e) => {
    state.datum = (e.target as HTMLSelectElement).value as DatumMode;
    state.latestFrame = simulator.sampleFrame({
      rawDistanceMm: state.simRawDistanceMm,
      datum: state.datum,
      mode: state.mode,
      pitchDeg: state.simPitchDeg,
      rollDeg: state.simRollDeg,
    });
    renderAll();
  });

  byId<HTMLSelectElement>('mode-select').addEventListener('change', (e) => {
    state.mode = (e.target as HTMLSelectElement).value as MeasureMode;
    state.latestFrame = simulator.sampleFrame({
      rawDistanceMm: state.simRawDistanceMm,
      datum: state.datum,
      mode: state.mode,
      pitchDeg: state.simPitchDeg,
      rollDeg: state.simRollDeg,
    });
    renderAll();
  });

  const simDistInput = byId<HTMLInputElement>('sim-distance');
  const simPitchInput = byId<HTMLInputElement>('sim-pitch');
  const simRollInput = byId<HTMLInputElement>('sim-roll');

  const syncSim = (): void => {
    state.simRawDistanceMm = Number(simDistInput.value) || 1000;
    state.simPitchDeg = Number(simPitchInput.value) || 0;
    state.simRollDeg = Number(simRollInput.value) || 0;
    byId('sim-dist-label').textContent = `${state.simRawDistanceMm} mm`;
    byId('sim-pitch-label').textContent = `${state.simPitchDeg.toFixed(1)}°`;
    byId('sim-roll-label').textContent = `${state.simRollDeg.toFixed(1)}°`;
    state.latestFrame = simulator.sampleFrame({
      rawDistanceMm: state.simRawDistanceMm,
      datum: state.datum,
      mode: state.mode,
      pitchDeg: state.simPitchDeg,
      rollDeg: state.simRollDeg,
    });
    renderAll();
  };
  simDistInput.addEventListener('input', syncSim);
  simPitchInput.addEventListener('input', syncSim);
  simRollInput.addEventListener('input', syncSim);

  byId('btn-capture').addEventListener('click', () => {
    state.latestFrame = simulator.sampleFrame({
      rawDistanceMm: state.simRawDistanceMm,
      datum: state.datum,
      mode: state.mode,
      pitchDeg: state.simPitchDeg,
      rollDeg: state.simRollDeg,
      jitter: false,
    });
    captureCurrentWall();
  });

  byId('btn-continuous').addEventListener('click', (e) => {
    const btn = e.currentTarget as HTMLButtonElement;
    if (state.continuousTimer !== null) {
      window.clearInterval(state.continuousTimer);
      state.continuousTimer = null;
      btn.textContent = 'Start Live Stream';
      btn.classList.remove('active');
      return;
    }
    btn.textContent = 'Stop Live Stream';
    btn.classList.add('active');
    state.continuousTimer = window.setInterval(() => {
      state.latestFrame = simulator.sampleFrame({
        rawDistanceMm: state.simRawDistanceMm,
        datum: state.datum,
        mode: 'continuous',
        pitchDeg: state.simPitchDeg + (Math.random() - 0.5) * 0.2,
        rollDeg: state.simRollDeg + (Math.random() - 0.5) * 0.2,
        jitter: true,
      });
      renderAll();
    }, 350);
  });

  document.querySelectorAll<HTMLButtonElement>('button[data-heading]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.headingDeg = Number(btn.dataset.heading);
      renderAll();
    });
  });

  byId('btn-autoclose').addEventListener('click', () => {
    const closing = buildClosingSegment(state.segments);
    if (closing) {
      state.segments.push(closing);
      renderAll();
    }
  });

  byId('btn-undo').addEventListener('click', () => {
    state.segments.pop();
    renderAll();
  });

  byId('btn-clear').addEventListener('click', () => {
    state.segments = [];
    state.headingDeg = 0;
    renderAll();
  });

  byId('btn-export-svg').addEventListener('click', () => {
    const svg = exportFloorPlanSvg(state.segments, state.roomName, state.unit);
    byId<HTMLTextAreaElement>('export-preview').value = svg;
    triggerDownload('lasertape-floorplan.svg', svg, 'image/svg+xml;charset=utf-8');
  });

  byId('btn-export-csv').addEventListener('click', () => {
    const csv = exportMeasurementsCsv(state.segments, state.roomName);
    byId<HTMLTextAreaElement>('export-preview').value = csv;
    triggerDownload('lasertape-measurements.csv', csv, 'text/csv;charset=utf-8');
  });

  // Load default L-Shaped Living Room demo on startup so first-time users see a live annotated 2D sketch immediately
  loadPresetDemo('l-living-room');
}

document.addEventListener('DOMContentLoaded', init);
