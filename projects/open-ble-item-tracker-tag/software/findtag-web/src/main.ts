import './styles.css';
import { Enclosure3DViewer } from './components/enclosurePreview';
import { RadarRenderer, renderRssiSparkline, zoneColor } from './components/radarCanvas';
import { PiezoBuzzerAudio } from './core/buzzerAudio';
import { DualTagSimulator, TrackedTag } from './core/simulator';
import { connectRealFindTag, isWebBluetoothSupported } from './core/webbluetooth';
import { Locale, STRINGS } from './i18n';

const appEl = document.getElementById('app');
if (!appEl) throw new Error('#app mount missing');

const simulator = new DualTagSimulator();
const buzzerAudio = new PiezoBuzzerAudio();

let locale: Locale = 'zh';
let selectedTagId = simulator.tags[0].id;
let noticeText = '';
let glbStats = 'Loading GLB…';
let radarRenderer: RadarRenderer | null = null;
let glbViewer: Enclosure3DViewer | null = null;

function t() {
  return STRINGS[locale];
}

function zoneLabel(tag: TrackedTag): string {
  const s = t();
  switch (tag.zone) {
    case 'immediate': return s.zone_immediate;
    case 'near': return s.zone_near;
    case 'far': return s.zone_far;
    case 'weak': return s.zone_weak;
  }
}

function renderShell(): void {
  const s = t();
  appEl!.innerHTML = `
    <header class="topbar">
      <div class="brand">
        <div class="brand-icon" aria-hidden="true">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.1">
            <circle cx="12" cy="12" r="3"/>
            <circle cx="12" cy="12" r="7" stroke-opacity="0.7"/>
            <circle cx="12" cy="12" r="10.5" stroke-dasharray="3 3" stroke-opacity="0.45"/>
          </svg>
        </div>
        <div>
          <h1>FindTag BLE</h1>
          <p>${s.brandSub}</p>
        </div>
      </div>
      <div class="topbar-actions">
        <span class="pill pill-sim" data-testid="mode-pill">● ${s.modeSim}</span>
        <button id="btn-connect-ble" class="btn btn-primary" type="button">${s.modeLive}</button>
        <button id="btn-mute" class="btn" type="button">${buzzerAudio.muted ? s.audioUnmute : s.audioMute}</button>
        <button id="btn-locale" class="btn" type="button">${locale === 'zh' ? 'EN' : '中文'}</button>
      </div>
    </header>

    <div id="notice-banner" class="notice-banner ${noticeText ? '' : 'hidden'}" role="status">${noticeText}</div>

    <main class="main-grid">
      <section>
        <div class="card">
          <div class="card-header">
            <div>
              <h2>${s.radarTitle}</h2>
              <p class="card-sub">${s.radarSub}</p>
            </div>
            <span id="zone-pill" class="pill"></span>
          </div>
          <div class="radar-wrap">
            <canvas id="radar-canvas" aria-label="BLE RSSI Proximity Radar"></canvas>
            <div class="kpi-strip">
              <div class="kpi-box">
                <div class="kpi-label">RSSI (Kalman)</div>
                <div class="kpi-val" id="kpi-rssi" data-testid="kpi-rssi">-- dBm</div>
              </div>
              <div class="kpi-box">
                <div class="kpi-label">Distance</div>
                <div class="kpi-val" id="kpi-dist" data-testid="kpi-dist">-- m</div>
              </div>
              <div class="kpi-box">
                <div class="kpi-label">Adv Interval</div>
                <div class="kpi-val" id="kpi-adv" data-testid="kpi-adv">-- ms</div>
              </div>
            </div>
            <canvas id="sparkline-canvas" class="sparkline-canvas"></canvas>
            <div class="slider-row">
              <label for="dist-slider">
                <span>${s.sliderLabel}</span>
                <strong id="slider-val">1.4 m</strong>
              </label>
              <input id="dist-slider" type="range" min="0.3" max="13.5" step="0.1" value="1.4" />
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <h2>${s.hardwareTitle}</h2>
              <p class="card-sub" id="glb-meta">${glbStats}</p>
            </div>
            <span class="pill">Ø38.6×7.6mm</span>
          </div>
          <div class="hw-split">
            <canvas id="glb-canvas" aria-label="FindTag 3D Enclosure GLB Preview"></canvas>
            <img class="pcb-img" src="./assets/pcb-preview.svg" alt="FindTag BLE 34mm Circular PCB Top and Bottom Layout" />
          </div>
        </div>
      </section>

      <section>
        <div class="card">
          <div class="card-header">
            <h2>${s.tagsTitle}</h2>
            <span class="pill">BLE 5.3 · 0xFD7A</span>
          </div>
          <div id="tag-list" class="tag-list"></div>
        </div>

        <div class="card" id="detail-card">
          <div class="card-header">
            <div>
              <h2 id="selected-name">--</h2>
              <p class="card-sub" id="selected-status">--</p>
            </div>
            <span class="pill" id="selected-epoch">Epoch --</span>
          </div>

          <div class="action-grid">
            <button id="btn-ring" class="btn btn-ring" type="button" data-testid="btn-ring">${s.ringStart}</button>
            <button id="btn-led" class="btn" type="button" data-testid="btn-led">${s.blinkLed}</button>
            <button id="btn-lost" class="btn btn-danger-outline" type="button" data-testid="btn-lost">${s.lostMode}</button>
          </div>

          <div id="lost-panel" class="lost-panel hidden" data-testid="lost-panel">
            <strong>⚠ ${s.lostOn}</strong>
            <div style="font-size:0.78rem;color:#fecaca;margin-top:4px">${s.lostPromptLabel}</div>
            <input id="lost-msg-input" type="text" />
          </div>

          <div style="margin-top:14px">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:0.84rem">
              <strong>${s.batteryTitle}</strong>
              <span id="batt-summary" data-testid="batt-summary">--</span>
            </div>
            <div class="battery-bar-bg">
              <div id="batt-bar" class="battery-bar-fill"></div>
            </div>
            <div id="low-batt-warn" class="hidden" style="color:#fcd34d;font-size:0.8rem;font-weight:600">
              ⚡ ${s.lowBattAlert}
            </div>
          </div>

          <div style="margin-top:16px">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px">
              <strong style="font-size:0.85rem">${s.privacyTitle}</strong>
              <button id="btn-rotate-mac" class="btn" type="button" data-testid="btn-rotate-mac">${s.rotateBtn}</button>
            </div>
            <div class="mono-box" id="privacy-box" data-testid="privacy-box"></div>
            <div style="font-size:0.74rem;color:#94a3b8;margin:8px 0 4px">${s.pduLabel}</div>
            <div class="mono-box" id="pdu-box" data-testid="pdu-box"></div>
          </div>
        </div>
      </section>
    </main>

    <footer class="footer">${s.footerNote}</footer>
  `;

  radarRenderer = new RadarRenderer(document.getElementById('radar-canvas') as HTMLCanvasElement);
  glbViewer = new Enclosure3DViewer(document.getElementById('glb-canvas') as HTMLCanvasElement);
  void glbViewer
    .loadFromUrl('./models/findtag-enclosure.glb')
    .then((summary) => {
      glbStats = `glTF 2.0 PBR GLB · ${summary.parts} parts · ${summary.triangles.toLocaleString()} tris (drag to orbit)`;
      const el = document.getElementById('glb-meta');
      if (el) el.textContent = glbStats;
    })
    .catch(() => {
      glbStats = '3D GLB preview ready on HTTP server';
    });

  bindEvents();
  syncUI();
}

function bindEvents(): void {
  document.getElementById('btn-locale')?.addEventListener('click', () => {
    locale = locale === 'zh' ? 'en' : 'zh';
    renderShell();
  });

  document.getElementById('btn-mute')?.addEventListener('click', () => {
    buzzerAudio.muted = !buzzerAudio.muted;
    if (buzzerAudio.muted) buzzerAudio.stop();
    const btn = document.getElementById('btn-mute');
    if (btn) btn.textContent = buzzerAudio.muted ? t().audioUnmute : t().audioMute;
  });

  document.getElementById('btn-connect-ble')?.addEventListener('click', async () => {
    if (!isWebBluetoothSupported()) {
      noticeText = t().btUnsupported;
      syncNotice();
      return;
    }
    try {
      const conn = await connectRealFindTag();
      noticeText = `Connected WebBluetooth device: ${conn.deviceName} (${conn.deviceId})`;
      syncNotice();
    } catch {
      noticeText = t().btUnsupported;
      syncNotice();
    }
  });

  document.getElementById('dist-slider')?.addEventListener('input', (e) => {
    const val = Number((e.target as HTMLInputElement).value);
    simulator.setTargetDistance(selectedTagId, val);
    syncUI();
  });

  document.getElementById('btn-ring')?.addEventListener('click', () => {
    const ringing = simulator.toggleRing(selectedTagId, 12);
    if (ringing) buzzerAudio.start();
    else buzzerAudio.stop();
    syncUI();
  });

  document.getElementById('btn-led')?.addEventListener('click', () => {
    simulator.triggerLedBlink(selectedTagId, 8);
    syncUI();
  });

  document.getElementById('btn-lost')?.addEventListener('click', () => {
    const tag = simulator.getTag(selectedTagId);
    simulator.setLostMode(selectedTagId, !tag.lostMode);
    syncUI();
  });

  document.getElementById('lost-msg-input')?.addEventListener('input', (e) => {
    const msg = (e.target as HTMLInputElement).value;
    simulator.setLostMode(selectedTagId, true, msg);
  });

  document.getElementById('btn-rotate-mac')?.addEventListener('click', () => {
    simulator.rotateEpoch(selectedTagId);
    syncUI();
  });
}

function syncNotice(): void {
  const el = document.getElementById('notice-banner');
  if (!el) return;
  el.textContent = noticeText;
  el.classList.toggle('hidden', !noticeText);
}

function syncUI(): void {
  const s = t();
  const tag = simulator.getTag(selectedTagId);
  const tagListEl = document.getElementById('tag-list');
  if (tagListEl) {
    tagListEl.innerHTML = simulator.tags
      .map((item) => {
        const displayName = locale === 'zh' ? item.nameZh : item.nameEn;
        const badges = [
          item.ringing ? `<span class="badge badge-ring">🔊 ${s.ringingBadge}</span>` : '',
          item.ledBlinking ? `<span class="badge badge-led">✦ ${s.ledBadge}</span>` : '',
          item.lostMode ? `<span class="badge badge-lost">⚠ ${s.lostBadge}</span>` : '',
          item.lowBattery ? `<span class="badge badge-low">⚡ ${s.lowBattBadge}</span>` : '',
        ].join('');
        return `
          <button type="button" class="tag-card ${item.id === selectedTagId ? 'selected' : ''}" data-tag-id="${item.id}" data-testid="tag-card-${item.id}">
            <div class="tag-card-top">
              <span class="tag-name">${displayName}</span>
              <span style="font-weight:700;color:${zoneColor(item)}">${item.estimatedDistanceM.toFixed(1)}m</span>
            </div>
            <div class="tag-meta">
              <span>${item.filteredRssi.toFixed(0)} dBm</span>
              <span>🔋 ${item.batteryPct}% (${item.vbatMv}mV)</span>
            </div>
            <div class="badge-row">${badges}</div>
          </button>
        `;
      })
      .join('');

    tagListEl.querySelectorAll<HTMLButtonElement>('[data-tag-id]').forEach((btn) => {
      btn.addEventListener('click', () => {
        selectedTagId = btn.dataset.tagId ?? simulator.tags[0].id;
        syncUI();
      });
    });
  }

  const col = zoneColor(tag);
  const zp = document.getElementById('zone-pill');
  if (zp) {
    zp.textContent = zoneLabel(tag);
    zp.style.color = col;
    zp.style.borderColor = col;
  }

  const kpiRssi = document.getElementById('kpi-rssi');
  const kpiDist = document.getElementById('kpi-dist');
  const kpiAdv = document.getElementById('kpi-adv');
  if (kpiRssi) kpiRssi.textContent = `${tag.filteredRssi.toFixed(1)} dBm`;
  if (kpiDist) kpiDist.textContent = `${tag.estimatedDistanceM.toFixed(2)} m`;
  if (kpiAdv) kpiAdv.textContent = `${tag.advIntervalMs} ms`;

  const slider = document.getElementById('dist-slider') as HTMLInputElement | null;
  const sliderVal = document.getElementById('slider-val');
  if (slider) slider.value = tag.targetDistanceM.toFixed(1);
  if (sliderVal) sliderVal.textContent = `${tag.targetDistanceM.toFixed(1)} m`;

  const selName = document.getElementById('selected-name');
  const selStatus = document.getElementById('selected-status');
  const selEpoch = document.getElementById('selected-epoch');
  if (selName) selName.textContent = locale === 'zh' ? tag.nameZh : tag.nameEn;
  if (selStatus) selStatus.textContent = tag.lostMode ? s.lostOn : s.lostOff;
  if (selEpoch) selEpoch.textContent = `Epoch #${tag.epoch}`;

  const btnRing = document.getElementById('btn-ring');
  if (btnRing) {
    btnRing.textContent = tag.ringing ? `${s.ringStop} (${Math.ceil(tag.ringRemainingSec)}s)` : s.ringStart;
    btnRing.classList.toggle('active', tag.ringing);
  }
  const btnLost = document.getElementById('btn-lost');
  if (btnLost) btnLost.classList.toggle('active', tag.lostMode);

  const lostPanel = document.getElementById('lost-panel');
  const lostInput = document.getElementById('lost-msg-input') as HTMLInputElement | null;
  if (lostPanel) lostPanel.classList.toggle('hidden', !tag.lostMode);
  if (lostInput && document.activeElement !== lostInput) lostInput.value = tag.lostMessage;

  const battSum = document.getElementById('batt-summary');
  const battBar = document.getElementById('batt-bar');
  const lowWarn = document.getElementById('low-batt-warn');
  if (battSum) {
    battSum.textContent = `${tag.batteryPct}% · ${tag.vbatMv} mV · ${s.estDays} ${tag.estBatteryDays} ${s.daysUnit}`;
  }
  if (battBar) {
    battBar.style.width = `${tag.batteryPct}%`;
    battBar.style.background = tag.lowBattery ? '#f59e0b' : '#10b981';
  }
  if (lowWarn) lowWarn.classList.toggle('hidden', !tag.lowBattery);

  const privBox = document.getElementById('privacy-box');
  if (privBox) {
    privBox.textContent = `RPA MAC: ${tag.identity.macString}  |  Token: 0x${tag.identity.tagTokenHex}`;
  }
  const pduBox = document.getElementById('pdu-box');
  if (pduBox) {
    pduBox.textContent = tag.lastAdvPduHex.match(/.{1,2}/g)?.join(' ') ?? tag.lastAdvPduHex;
  }

  const spark = document.getElementById('sparkline-canvas') as HTMLCanvasElement | null;
  if (spark) renderRssiSparkline(spark, tag);
}

renderShell();

// Simulation tick (500ms) + smooth 30-60fps radar & 3D canvas animation
window.setInterval(() => {
  simulator.step(0.5);
  if (!simulator.tags.some((t) => t.ringing)) buzzerAudio.stop();
  syncUI();
}, 500);

function animLoop(now: number): void {
  radarRenderer?.render(simulator.tags, selectedTagId, locale, now);
  glbViewer?.render(true);
  window.requestAnimationFrame(animLoop);
}
window.requestAnimationFrame(animLoop);
