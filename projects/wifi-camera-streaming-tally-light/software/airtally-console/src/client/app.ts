interface RgbColor {
  r: number;
  g: number;
  b: number;
  hex: string;
}

interface TallyDevice {
  id: string;
  name: string;
  ip: string;
  source: 'simulated' | 'lan';
  online: boolean;
  cameraSlot: number;
  scenePattern: string;
  frontBrightnessPct: number;
  rearRatioPct: number;
  batteryMv: number;
  batteryPct: number;
  charging: boolean;
  lowBattery: boolean;
  rssiDbm: number;
  firmwareVersion: string;
  state: 'IDLE' | 'MUTE_ALERT' | 'RECORDING' | 'PREVIEW' | 'PROGRAM';
  frontColor: RgbColor;
  rearColor: RgbColor;
  identifyingUntilMs: number;
}

interface ConsoleSnapshot {
  serverTimeMs: number;
  connection: {
    mode: 'simulator' | 'obs_v5' | 'vmix';
    host: string;
    port: number;
    hasPassword: boolean;
    connected: boolean;
    statusText: string;
  };
  studio: {
    programCamera: number;
    previewCamera: number;
    programScene: string;
    previewScene: string;
    studioMode: boolean;
    streaming: boolean;
    recording: boolean;
    micMuted: boolean;
  };
  devices: TallyDevice[];
  logs: Array<{ ts: string; direction: string; protocol: string; summary: string }>;
}

let latestSnap: ConsoleSnapshot | null = null;
const openEditors = new Set<string>();
let formHydrated = false;

async function postJson(url: string, body?: Record<string, unknown>): Promise<ConsoleSnapshot | null> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : '{}',
  });
  const data = (await res.json()) as { snapshot?: ConsoleSnapshot };
  if (data.snapshot) {
    render(data.snapshot);
    return data.snapshot;
  }
  return null;
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function stateLabel(st: TallyDevice['state']): string {
  switch (st) {
    case 'PROGRAM': return 'ON AIR · PGM';
    case 'PREVIEW': return 'PREVIEW · PVW';
    case 'RECORDING': return 'REC · BLUE';
    case 'MUTE_ALERT': return 'MUTE · AMBER';
    default: return 'STANDBY';
  }
}

function render(snap: ConsoleSnapshot): void {
  latestSnap = snap;

  // Header status pill & beacon
  const pill = document.getElementById('conn-status-pill');
  if (pill) pill.textContent = snap.connection.statusText;

  const beacon = document.getElementById('global-beacon');
  if (beacon) {
    const col = snap.studio.streaming ? '#ff2b2b' : snap.studio.recording ? '#2383ff' : '#12e060';
    beacon.style.background = col;
    beacon.style.boxShadow = `0 0 18px ${col}`;
  }

  // Flag buttons
  const btnLive = document.getElementById('btn-flag-live');
  const btnRec = document.getElementById('btn-flag-rec');
  const btnMute = document.getElementById('btn-flag-mute');
  if (btnLive) btnLive.className = `flag-btn ${snap.studio.streaming ? 'active-live' : ''}`;
  if (btnRec) btnRec.className = `flag-btn ${snap.studio.recording ? 'active-rec' : ''}`;
  if (btnMute) btnMute.className = `flag-btn ${snap.studio.micMuted ? 'active-mute' : ''}`;

  // Bus buttons (CAM1..CAM4 quick switcher)
  const pgmBus = document.getElementById('pgm-bus');
  const pvwBus = document.getElementById('pvw-bus');
  if (pgmBus && pvwBus) {
    const slots = [1, 2, 3, 4];
    pgmBus.innerHTML = slots
      .map(
        (s) =>
          `<button class="bus-key ${snap.studio.programCamera === s ? 'is-pgm' : ''}" data-bus="pgm" data-slot="${s}" data-testid="bus-pgm-${s}" type="button">CAM${s}</button>`
      )
      .join('');
    pvwBus.innerHTML = slots
      .map(
        (s) =>
          `<button class="bus-key ${snap.studio.previewCamera === s ? 'is-pvw' : ''}" data-bus="pvw" data-slot="${s}" data-testid="bus-pvw-${s}" type="button">CAM${s}</button>`
      )
      .join('');
  }

  // Lamp cards
  const countEl = document.getElementById('lamp-count');
  if (countEl) countEl.textContent = String(snap.devices.length);

  const grid = document.getElementById('lamps-grid');
  if (grid) {
    grid.innerHTML = snap.devices
      .map((d) => {
        const isIdent = d.identifyingUntilMs > snap.serverTimeMs;
        const frontGlow = d.state !== 'IDLE' ? `background: radial-gradient(circle, ${d.frontColor.hex}55 0%, #0e131d 85%);` : '';
        const pipStyle = d.state !== 'IDLE'
          ? `background:${d.frontColor.hex}; box-shadow: 0 0 10px ${d.frontColor.hex};`
          : 'background:#232d40;';
        const rearPipStyle = `background:${d.rearColor.hex}; box-shadow: 0 0 6px ${d.rearColor.hex};`;
        const rearPip2Style = d.lowBattery
          ? 'background:#ff9c1a; box-shadow: 0 0 8px #ff9c1a;'
          : rearPipStyle;
        const isOpen = openEditors.has(d.id);

        const slotOpts = [1, 2, 3, 4, 5, 6, 7, 8]
          .map((n) => `<option value="${n}" ${d.cameraSlot === n ? 'selected' : ''}>CAM${n}</option>`)
          .join('');
        const brightOpts = [25, 50, 75, 100]
          .map((b) => `<option value="${b}" ${d.frontBrightnessPct === b ? 'selected' : ''}>${b}%</option>`)
          .join('');

        return `
        <article class="lamp-card state-${d.state} ${isIdent ? 'identifying' : ''}" data-testid="lamp-card-${escapeHtml(d.id)}" data-state="${d.state}" data-slot="CAM${d.cameraSlot}">
          <div class="lamp-top">
            <div>
              <span class="lamp-slot">CAM${d.cameraSlot}</span>
              <div class="lamp-name">${escapeHtml(d.name)}</div>
              <div class="lamp-meta">${escapeHtml(d.ip)} · ${d.rssiDbm} dBm · fw ${escapeHtml(d.firmwareVersion)}</div>
            </div>
            <span class="state-badge badge-${d.state}" data-testid="lamp-state-${escapeHtml(d.id)}">${stateLabel(d.state)}</span>
          </div>

          <div class="optical-box">
            <div class="front-diffuser" style="${frontGlow}">
              <span class="face-tag">Front 6× Talent (${d.frontBrightnessPct}%)</span>
              <div class="front-dots">
                <span class="led-pip" style="${pipStyle}"></span>
                <span class="led-pip" style="${pipStyle}"></span>
                <span class="led-pip" style="${pipStyle}"></span>
                <span class="led-pip" style="${pipStyle}"></span>
                <span class="led-pip" style="${pipStyle}"></span>
                <span class="led-pip" style="${pipStyle}"></span>
              </div>
              <span class="face-tag">Scene: ${escapeHtml(d.scenePattern)}</span>
            </div>
            <div class="rear-diffuser">
              <span class="face-tag">Rear 2×</span>
              <div class="rear-dots">
                <span class="led-pip" style="${rearPipStyle}"></span>
                <span class="led-pip" style="${rearPip2Style}"></span>
              </div>
              <span class="face-tag">≤25%</span>
            </div>
          </div>

          <div class="telemetry-row">
            <span>LiPo ${(d.batteryMv / 1000).toFixed(2)}V (${d.batteryPct}%)${d.charging ? ' ⚡CHG' : ''}</span>
            ${d.lowBattery ? '<span class="low-bat-pill">LOW BATT</span>' : `<span>${d.source === 'lan' ? 'LAN UDP' : 'SIM'}</span>`}
          </div>

          <div class="lamp-actions">
            <button class="mini-btn" data-action="pgm" data-slot="${d.cameraSlot}" type="button">PGM</button>
            <button class="mini-btn" data-action="pvw" data-slot="${d.cameraSlot}" type="button">PVW</button>
            <button class="mini-btn" data-action="identify" data-id="${escapeHtml(d.id)}" type="button">Flash</button>
            <button class="mini-btn" data-action="toggle-edit" data-id="${escapeHtml(d.id)}" data-testid="btn-edit-${escapeHtml(d.id)}" type="button">⚙</button>
          </div>

          <div class="lamp-editor ${isOpen ? '' : 'hidden'}" data-editor-for="${escapeHtml(d.id)}">
            <label>
              <span>Camera Slot</span>
              <select data-cfg="slot" data-id="${escapeHtml(d.id)}" data-testid="select-slot-${escapeHtml(d.id)}">${slotOpts}</select>
            </label>
            <label>
              <span>OBS Scene Pattern</span>
              <input data-cfg="pattern" data-id="${escapeHtml(d.id)}" value="${escapeHtml(d.scenePattern)}" />
            </label>
            <label>
              <span>Front Brightness</span>
              <select data-cfg="brightness" data-id="${escapeHtml(d.id)}">${brightOpts}</select>
            </label>
            <button class="btn btn-primary" data-action="save-lamp" data-id="${escapeHtml(d.id)}" data-testid="btn-save-lamp-${escapeHtml(d.id)}" type="button">Apply Lamp Mapping</button>
          </div>
        </article>`;
      })
      .join('');
  }

  // Hydrate connection form once so typing is never clobbered by SSE updates
  if (!formHydrated) {
    const modeEl = document.getElementById('cfg-mode') as HTMLSelectElement | null;
    const hostEl = document.getElementById('cfg-host') as HTMLInputElement | null;
    const portEl = document.getElementById('cfg-port') as HTMLInputElement | null;
    if (modeEl) modeEl.value = snap.connection.mode;
    if (hostEl) hostEl.value = snap.connection.host;
    if (portEl) portEl.value = String(snap.connection.port);
    formHydrated = true;
  }

  // Protocol logs
  const logFeed = document.getElementById('log-feed');
  if (logFeed) {
    logFeed.innerHTML = snap.logs
      .map(
        (l) =>
          `<div class="log-row"><span class="log-ts">${escapeHtml(l.ts)}</span><span class="log-proto">[${escapeHtml(l.protocol)}]</span><span class="log-msg">${escapeHtml(l.summary)}</span></div>`
      )
      .join('');
  }
}

function wireEvents(): void {
  document.getElementById('btn-scan-lan')?.addEventListener('click', () => {
    void postJson('/api/discover');
  });

  document.getElementById('btn-cut')?.addEventListener('click', () => {
    void postJson('/api/director/cut');
  });

  document.getElementById('btn-flag-live')?.addEventListener('click', () => {
    if (!latestSnap) return;
    void postJson('/api/director/flags', { streaming: !latestSnap.studio.streaming });
  });

  document.getElementById('btn-flag-rec')?.addEventListener('click', () => {
    if (!latestSnap) return;
    void postJson('/api/director/flags', { recording: !latestSnap.studio.recording });
  });

  document.getElementById('btn-flag-mute')?.addEventListener('click', () => {
    if (!latestSnap) return;
    void postJson('/api/director/flags', { micMuted: !latestSnap.studio.micMuted });
  });

  document.addEventListener('click', (ev) => {
    const target = ev.target as HTMLElement | null;
    if (!target) return;

    const bus = target.getAttribute('data-bus');
    if (bus === 'pgm' || bus === 'pvw') {
      const slot = Number(target.getAttribute('data-slot'));
      void postJson(bus === 'pgm' ? '/api/director/program' : '/api/director/preview', { cameraSlot: slot });
      return;
    }

    const action = target.getAttribute('data-action');
    if (!action) return;
    const id = target.getAttribute('data-id') || '';

    if (action === 'pgm') {
      void postJson('/api/director/program', { cameraSlot: Number(target.getAttribute('data-slot')) });
    } else if (action === 'pvw') {
      void postJson('/api/director/preview', { cameraSlot: Number(target.getAttribute('data-slot')) });
    } else if (action === 'identify' && id) {
      void postJson(`/api/devices/${encodeURIComponent(id)}/identify`);
    } else if (action === 'toggle-edit' && id) {
      if (openEditors.has(id)) openEditors.delete(id);
      else openEditors.add(id);
      if (latestSnap) render(latestSnap);
    } else if (action === 'save-lamp' && id) {
      const editor = document.querySelector(`[data-editor-for="${CSS.escape(id)}"]`);
      if (!editor) return;
      const slotEl = editor.querySelector('[data-cfg="slot"]') as HTMLSelectElement | null;
      const patEl = editor.querySelector('[data-cfg="pattern"]') as HTMLInputElement | null;
      const brEl = editor.querySelector('[data-cfg="brightness"]') as HTMLSelectElement | null;
      openEditors.delete(id);
      void postJson(`/api/devices/${encodeURIComponent(id)}/config`, {
        cameraSlot: slotEl ? Number(slotEl.value) : undefined,
        scenePattern: patEl ? patEl.value : undefined,
        frontBrightnessPct: brEl ? Number(brEl.value) : undefined,
      });
    }
  });

  document.getElementById('conn-form')?.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const mode = (document.getElementById('cfg-mode') as HTMLSelectElement).value;
    const host = (document.getElementById('cfg-host') as HTMLInputElement).value;
    const port = Number((document.getElementById('cfg-port') as HTMLInputElement).value);
    const password = (document.getElementById('cfg-pass') as HTMLInputElement).value;
    const payload: Record<string, unknown> = { mode, host, port };
    if (password) payload.password = password;
    await postJson('/api/connection', payload);
    const msg = document.getElementById('conn-save-msg');
    if (msg) msg.textContent = `Saved (${mode} -> ${host}:${port})`;
  });
}

async function boot(): Promise<void> {
  wireEvents();
  const res = await fetch('/api/state');
  const snap = (await res.json()) as ConsoleSnapshot;
  render(snap);

  const es = new EventSource('/api/events');
  es.addEventListener('state', (ev) => {
    try {
      render(JSON.parse((ev as MessageEvent).data) as ConsoleSnapshot);
    } catch {
      /* ignore */
    }
  });
}

void boot();
