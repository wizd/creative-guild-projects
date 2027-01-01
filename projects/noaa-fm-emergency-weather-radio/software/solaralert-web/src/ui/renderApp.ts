import {
  NOAA_CHANNELS_KHZ,
  REGION_PROFILES,
  type RadioBand,
  type StationPreset,
} from '../data/regions';
import {
  formatFrequency,
  isValidFrequency,
  runGoertzel1050Hz,
  runSimulatedAutoScan,
  simulateSignalAt,
  synthesizeTestTone,
  TERRAIN_PROFILES,
  type GoertzelResult,
  type ScannedStation,
  type TerrainEnv,
} from '../core/radioModel';
import {
  estimatePowerBudget,
  OPERATING_MODES,
  type OperatingMode,
} from '../core/powerBudget';
import {
  exportFirmwareHeader,
  loadCustomPresets,
  saveCustomPresets,
} from '../core/presetStorage';
import { drawEnclosurePreview } from './enclosurePreview';

interface AppState {
  regionId: string;
  bandFilter: 'ALL' | RadioBand;
  searchQuery: string;
  customPresets: StationPreset[];
  tunedBand: RadioBand;
  tunedFreqKhz: number;
  terrain: TerrainEnv;
  antennaExtended: boolean;
  screenOffMode: boolean;
  scanResults: ScannedStation[];
  goertzelScenario: 'clean_1050' | 'noisy_1050' | 'false_950' | 'storm_noise';
  lastGoertzel: GoertzelResult | null;
  speakerWakeAlert: boolean;
  sosActive: boolean;
  spotlightMode: 'OFF' | 'LOW 25%' | 'HIGH 100%' | 'STROBE';
  batteryMah: number;
  solarWatt: number;
  sunHours: number;
  weatherFactor: number;
  powerMode: OperatingMode;
  exportMode: 'none' | 'c-header' | 'json';
  previewYaw: number;
  checklist: Record<string, boolean>;
  formError: string;
}

const CHECKLIST_ITEMS = [
  { id: 'bat', label: '18650 Cell Charged (≥80% / 4.0V)' },
  { id: 'noaa', label: 'Local NOAA WX1–WX7 Channel Verified' },
  { id: 'solar', label: '6V Solar Panel Clean & Unobstructed' },
  { id: 'usb', label: 'USB-C & Emergency Phone Cable Packed' },
  { id: 'hp', label: '3.5mm Wired Earphones (Backup FM Antenna)' },
  { id: 'sos', label: '1050Hz Alert Wake & SOS Strobe Tested' },
];

function esc(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function mountSolarAlertApp(root: HTMLElement): void {
  const initialCustom = loadCustomPresets();
  const state: AppState = {
    regionId: 'us-seattle',
    bandFilter: 'ALL',
    searchQuery: '',
    customPresets: initialCustom,
    tunedBand: 'NOAA_WB',
    tunedFreqKhz: 162550,
    terrain: 'open_ridge',
    antennaExtended: true,
    screenOffMode: false,
    scanResults: [],
    goertzelScenario: 'clean_1050',
    lastGoertzel: runGoertzel1050Hz(synthesizeTestTone('clean_1050')),
    speakerWakeAlert: false,
    sosActive: false,
    spotlightMode: 'OFF',
    batteryMah: 3200,
    solarWatt: 1.5,
    sunHours: 4.5,
    weatherFactor: 0.75,
    powerMode: 'noaa_watch_sleep',
    exportMode: 'none',
    previewYaw: -28,
    checklist: { bat: true, noaa: true, solar: true, usb: false, hp: false, sos: true },
    formError: '',
  };

  const getActiveRegion = () =>
    REGION_PROFILES.find((r) => r.id === state.regionId) ?? REGION_PROFILES[0];

  const getRegionPresets = () => {
    const region = getActiveRegion();
    return [
      ...region.presets,
      ...state.customPresets.filter((p) => p.regionId === region.id),
    ];
  };

  const render = () => {
    const region = getActiveRegion();
    const allRegionPresets = getRegionPresets();
    const filteredPresets = allRegionPresets.filter((p) => {
      if (state.bandFilter !== 'ALL' && p.band !== state.bandFilter) return false;
      if (state.searchQuery.trim()) {
        const q = state.searchQuery.trim().toLowerCase();
        return (
          p.label.toLowerCase().includes(q) ||
          p.callsign.toLowerCase().includes(q) ||
          String(p.freqKhz).includes(q)
        );
      }
      return true;
    });

    const sig = simulateSignalAt(
      state.tunedBand,
      state.tunedFreqKhz,
      allRegionPresets,
      state.terrain,
      state.antennaExtended,
    );
    const barCount = Math.min(5, Math.max(0, Math.round((sig.rssiDbuv - 10) / 10)));

    const budget = estimatePowerBudget({
      batteryMah: state.batteryMah,
      solarWatt: state.solarWatt,
      sunHoursPerDay: state.sunHours,
      weatherFactor: state.weatherFactor,
      mode: state.powerMode,
    });

    const checkedCount = CHECKLIST_ITEMS.filter((it) => state.checklist[it.id]).length;

    const exportText =
      state.exportMode === 'c-header'
        ? exportFirmwareHeader(region.name, allRegionPresets)
        : state.exportMode === 'json'
          ? JSON.stringify({ region: region.id, presets: allRegionPresets }, null, 2)
          : '';

    root.innerHTML = `
      <div class="shell">
        <header class="topbar">
          <div class="brand">
            <div class="brand-mark">SA</div>
            <div>
              <h1>SolarAlert Radio Configurator</h1>
              <p class="sub">FM / AM / NOAA Weather Band Emergency Radio &amp; SOS Beacon · 112×64mm Open-Source Hardware (MIT)</p>
            </div>
          </div>
          <div class="topbar-meta">
            <span class="pill orange">ESP32-C3 + Si4735/Si4707</span>
            <span class="pill cyan">CN3791 6V Solar MPPT</span>
            <span class="pill ${budget.selfSustaining ? 'green' : 'orange'}" data-testid="solar-status-pill">
              ${budget.selfSustaining ? 'SOLAR SELF-SUSTAINING' : `RUNTIME ${budget.runtimeHours}h`}
            </span>
          </div>
        </header>

        ${
          state.speakerWakeAlert
            ? `<div class="alert-banner" data-testid="alert-wake-banner">
                <div>
                  <strong>1050 Hz NOAA WEATHER ALERT DETECTED — PAM8403 3W SPEAKER AUTO-WOKEN</strong>
                  <div style="font-size:12px;color:#fecaca;">
                    Goertzel Purity: ${((state.lastGoertzel?.purity ?? 0) * 100).toFixed(1)}% ·
                    Sideband Ratio: ${(state.lastGoertzel?.sidebandRatio ?? 0).toFixed(1)}× ·
                    Channel: ${esc(formatFrequency(state.tunedBand, state.tunedFreqKhz))}
                  </div>
                </div>
                <button id="btn-ack-alert" class="danger">Acknowledge &amp; Mute</button>
              </div>`
            : ''
        }

        <main class="grid-main">
          <!-- LEFT COLUMN: Band Table + Tuner & Auto-Scan -->
          <div class="stack">
            <section class="card" aria-label="City and Region Band Table">
              <div class="card-head">
                <div>
                  <h2 class="card-title">1. City / Region Emergency Band Table</h2>
                  <p class="card-subtitle">${esc(region.nameZh)} · Hazard Focus: ${esc(region.hazardFocus)}</p>
                </div>
                <select id="select-region" aria-label="Select City or Region">
                  ${REGION_PROFILES.map(
                    (r) =>
                      `<option value="${r.id}" ${r.id === region.id ? 'selected' : ''}>${esc(r.name)} (${r.country})</option>`,
                  ).join('')}
                </select>
              </div>

              <div class="controls-row">
                ${(['ALL', 'NOAA_WB', 'FM', 'AM'] as const)
                  .map(
                    (b) =>
                      `<button data-band-filter="${b}" class="${state.bandFilter === b ? 'active' : ''}">${b === 'NOAA_WB' ? 'NOAA WB' : b}</button>`,
                  )
                  .join('')}
                <input id="input-search" type="text" placeholder="Search callsign / label..." value="${esc(state.searchQuery)}" style="flex:1;min-width:150px;" />
                <button id="btn-export-c" class="${state.exportMode === 'c-header' ? 'active' : ''}">Export .h</button>
                <button id="btn-export-json" class="${state.exportMode === 'json' ? 'active' : ''}">Export JSON</button>
              </div>

              <div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Band</th>
                      <th>Frequency</th>
                      <th>Station / Callsign</th>
                      <th>Base RSSI</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${
                      filteredPresets.length === 0
                        ? `<tr><td colspan="5" style="text-align:center;color:var(--muted);">No presets match current filter.</td></tr>`
                        : filteredPresets
                            .map((p) => {
                              const isSelected =
                                p.band === state.tunedBand && p.freqKhz === state.tunedFreqKhz;
                              const isCustom = p.id.startsWith('custom-');
                              return `<tr class="${isSelected ? 'selected-row' : ''}" data-preset-row="${p.id}">
                                <td><span class="pill ${p.band === 'NOAA_WB' ? 'orange' : p.band === 'FM' ? 'cyan' : ''}">${p.band === 'NOAA_WB' ? 'NOAA' : p.band}</span></td>
                                <td class="mono">${esc(formatFrequency(p.band, p.freqKhz))}</td>
                                <td><strong>${esc(p.callsign)}</strong> · ${esc(p.label)}</td>
                                <td class="mono">${p.baseRssiDbuv} dBµV</td>
                                <td style="white-space:nowrap;">
                                  <button data-tune-band="${p.band}" data-tune-freq="${p.freqKhz}">Tune</button>
                                  ${isCustom ? `<button data-del-preset="${p.id}" style="margin-left:4px;">Del</button>` : ''}
                                </td>
                              </tr>`;
                            })
                            .join('')
                    }
                  </tbody>
                </table>
              </div>

              <form id="form-add-preset" class="add-form">
                <select id="add-band" aria-label="New preset band">
                  <option value="FM">FM (MHz)</option>
                  <option value="AM">AM (kHz)</option>
                  <option value="NOAA_WB">NOAA WB</option>
                </select>
                <input id="add-freq" type="text" placeholder="e.g. 98.5 or 162.550" required />
                <input id="add-label" type="text" placeholder="Station name (e.g. Local EAS)" required />
                <input id="add-call" type="text" placeholder="Callsign" />
                <button type="submit" class="primary">+ Add</button>
              </form>
              ${state.formError ? `<div style="color:#fca5a5;font-size:12px;margin-top:6px;">${esc(state.formError)}</div>` : ''}
              ${exportText ? `<pre class="export-box" data-testid="export-preview">${esc(exportText)}</pre>` : ''}
            </section>

            <section class="card" aria-label="Multi-Band Tuner and Signal Auto-Scan Simulator">
              <div class="card-head">
                <div>
                  <h2 class="card-title">2. Multi-Band Signal Simulator &amp; 1050 Hz Alert DSP</h2>
                  <p class="card-subtitle">Simulates Si4735/Si4707 RSSI scan, Goertzel 1050 Hz wake &amp; Morse SOS beacon</p>
                </div>
                <div class="controls-row" style="margin-bottom:0;">
                  <button id="btn-screen-off" class="${state.screenOffMode ? 'active' : ''}">
                    ${state.screenOffMode ? 'OLED Sleeping' : 'Screen-Off Mode'}
                  </button>
                  <button id="btn-sos-toggle" class="danger ${state.sosActive ? 'lit' : ''}">
                    ${state.sosActive ? 'SOS ACTIVE (...---...)' : 'SOS Beacon'}
                  </button>
                  <button id="btn-spotlight">Light: ${state.spotlightMode}</button>
                </div>
              </div>

              <div class="oled-frame ${state.screenOffMode ? 'screen-off' : ''}" data-testid="oled-readout">
                <div class="oled-row">
                  <span style="color:var(--orange);font-size:12px;font-weight:700;">
                    ${state.tunedBand === 'NOAA_WB' ? 'NOAA WEATHER BAND' : state.tunedBand + ' BROADCAST'}
                    ${state.screenOffMode ? ' · [OLED SLEEP -42mA]' : ''}
                  </span>
                  <div class="rssi-bars" title="Signal Strength">
                    ${[1, 2, 3, 4, 5]
                      .map(
                        (lvl) =>
                          `<span class="rssi-bar ${lvl <= barCount ? (barCount >= 4 ? 'strong' : 'lit') : ''}" style="height:${lvl * 4}px;"></span>`,
                      )
                      .join('')}
                  </div>
                </div>
                <div class="oled-row" style="margin-top:4px;">
                  <div class="oled-freq" data-testid="oled-freq">${esc(formatFrequency(state.tunedBand, state.tunedFreqKhz))}</div>
                  <div style="text-align:right;font-size:12px;color:#93c5fd;">
                    RSSI <strong data-testid="oled-rssi">${sig.rssiDbuv} dBµV</strong><br />
                    SNR <strong>${sig.snrDb} dB</strong>
                  </div>
                </div>
                <div class="oled-station">
                  ${
                    sig.station
                      ? `${esc(sig.station.callsign)} — ${esc(sig.station.label)}`
                      : 'Open carrier / RF noise floor — run Auto-Scan or select preset'
                  }
                </div>
              </div>

              <div class="controls-row">
                <select id="select-terrain" aria-label="RF Terrain Environment">
                  ${(Object.keys(TERRAIN_PROFILES) as TerrainEnv[])
                    .map(
                      (k) =>
                        `<option value="${k}" ${state.terrain === k ? 'selected' : ''}>${esc(TERRAIN_PROFILES[k].label)}</option>`,
                    )
                    .join('')}
                </select>
                <button id="btn-antenna" class="${state.antennaExtended ? 'active' : ''}">
                  Whip Antenna: ${state.antennaExtended ? 'Extended (38cm)' : 'Retracted (-14dB)'}
                </button>
                <button id="btn-autoscan" class="primary">Auto-Scan &amp; RSSI Sort</button>
                ${
                  state.tunedBand === 'NOAA_WB'
                    ? `<button id="btn-next-wx">Next WX Ch</button>`
                    : ''
                }
              </div>

              ${
                state.scanResults.length > 0
                  ? `<div style="margin-bottom:14px;">
                      <div style="font-size:12px;color:var(--muted);margin-bottom:6px;">
                        Discovered ${state.scanResults.length} station(s) sorted by RSSI (${esc(TERRAIN_PROFILES[state.terrain].label)}):
                      </div>
                      <div class="controls-row" data-testid="scan-results">
                        ${state.scanResults
                          .map(
                            (st) =>
                              `<button data-tune-band="${st.band}" data-tune-freq="${st.freqKhz}">
                                ${esc(formatFrequency(st.band, st.freqKhz))} · ${st.rssiDbuv} dBµV (${esc(st.callsign)})
                              </button>`,
                          )
                          .join('')}
                      </div>
                    </div>`
                  : ''
              }

              <div style="border-top:1px solid var(--border);padding-top:12px;">
                <div class="controls-row" style="margin-bottom:8px;">
                  <strong style="font-size:13px;">1050 Hz Goertzel Alert Test:</strong>
                  <select id="select-goertzel" aria-label="1050Hz DSP Test Signal">
                    <option value="clean_1050" ${state.goertzelScenario === 'clean_1050' ? 'selected' : ''}>Clean 1050 Hz NOAA Alert Tone</option>
                    <option value="noisy_1050" ${state.goertzelScenario === 'noisy_1050' ? 'selected' : ''}>Noisy 1050 Hz (+8dB Storm Static)</option>
                    <option value="false_950" ${state.goertzelScenario === 'false_950' ? 'selected' : ''}>950 Hz Adjacent Tone (Must Reject)</option>
                    <option value="storm_noise" ${state.goertzelScenario === 'storm_noise' ? 'selected' : ''}>Broadband Storm Static (Must Reject)</option>
                  </select>
                  <button id="btn-run-goertzel" class="primary">Run DSP Frame</button>
                </div>
                ${
                  state.lastGoertzel
                    ? `<div class="goertzel-grid" data-testid="goertzel-metrics">
                        <div class="kpi">
                          <div class="kpi-label">1050 Hz Purity</div>
                          <div class="kpi-val">${(state.lastGoertzel.purity * 100).toFixed(1)}%</div>
                          <div class="meter"><div class="meter-fill" style="width:${Math.min(100, state.lastGoertzel.purity * 100)}%;"></div></div>
                        </div>
                        <div class="kpi">
                          <div class="kpi-label">Sideband Reject</div>
                          <div class="kpi-val">${state.lastGoertzel.sidebandRatio.toFixed(1)}×</div>
                          <div class="card-subtitle">Guard 950 / 1150 Hz</div>
                        </div>
                        <div class="kpi">
                          <div class="kpi-label">Wake Decision</div>
                          <div class="kpi-val" style="color:${state.lastGoertzel.detected ? 'var(--red)' : 'var(--green)'};">
                            ${state.lastGoertzel.detected ? 'WAKE!' : 'REJECT'}
                          </div>
                          <div class="card-subtitle">${state.lastGoertzel.detected ? 'Triggers PAM8403' : 'Speaker Stays Muted'}</div>
                        </div>
                      </div>`
                    : ''
                }
              </div>
            </section>
          </div>

          <!-- RIGHT COLUMN: Solar Power Estimator + 3D Enclosure Preview + Kit Checklist -->
          <div class="stack">
            <section class="card" aria-label="Solar Power and Runtime Estimator">
              <div class="card-head">
                <div>
                  <h2 class="card-title">3. Solar MPPT &amp; Battery Runtime Estimator</h2>
                  <p class="card-subtitle">18650 Cell + CN3791 6V MPPT + IP5306 5V Reverse Powerbank</p>
                </div>
              </div>

              <div class="kpi-grid">
                <div class="kpi">
                  <div class="kpi-label">Est. Runtime</div>
                  <div class="kpi-val" style="color:var(--cyan);" data-testid="kpi-runtime">${budget.runtimeHours} h</div>
                  <div class="card-subtitle">${budget.runtimeDays} days continuous</div>
                </div>
                <div class="kpi">
                  <div class="kpi-label">Daily Solar Yield</div>
                  <div class="kpi-val" style="color:var(--orange);" data-testid="kpi-solar">${budget.dailySolarHarvestMah} mAh</div>
                  <div class="card-subtitle">${budget.dailySolarHarvestWh} Wh/day (MPPT 84%)</div>
                </div>
                <div class="kpi">
                  <div class="kpi-label">Solar Recovery</div>
                  <div class="kpi-val" style="color:${budget.selfSustaining ? 'var(--green)' : 'var(--amber)'};" data-testid="kpi-recovery">
                    ${budget.solarRecoveryPct}%
                  </div>
                  <div class="card-subtitle">${budget.selfSustaining ? 'Indefinite Off-Grid' : 'Net Drain / Day'}</div>
                </div>
              </div>

              <div class="slider-group">
                <div class="slider-row">
                  <label><span>Operating Profile</span><strong class="mono">${OPERATING_MODES[state.powerMode].currentMa} mA</strong></label>
                  <select id="select-power-mode" aria-label="Operating Mode">
                    ${(Object.keys(OPERATING_MODES) as OperatingMode[])
                      .map(
                        (m) =>
                          `<option value="${m}" ${state.powerMode === m ? 'selected' : ''}>${esc(OPERATING_MODES[m].label)} (${OPERATING_MODES[m].currentMa} mA)</option>`,
                      )
                      .join('')}
                  </select>
                </div>
                <div class="slider-row">
                  <label><span>18650 Battery Capacity</span><strong class="mono">${state.batteryMah} mAh (${budget.usableWh} Wh usable)</strong></label>
                  <input id="range-battery" type="range" min="1800" max="6400" step="200" value="${state.batteryMah}" />
                </div>
                <div class="slider-row">
                  <label><span>6V Solar Panel Rating (CN3791 MPPT)</span><strong class="mono">${state.solarWatt.toFixed(1)} W</strong></label>
                  <input id="range-solar" type="range" min="0.5" max="5.0" step="0.5" value="${state.solarWatt}" />
                </div>
                <div class="slider-row">
                  <label><span>Daily Sunlight &amp; Sky Factor</span><strong class="mono">${state.sunHours.toFixed(1)} hrs × ${Math.round(state.weatherFactor * 100)}%</strong></label>
                  <input id="range-sun" type="range" min="0.5" max="8.0" step="0.5" value="${state.sunHours}" />
                </div>
              </div>

              <div class="pill ${state.powerMode === 'reverse_5v_phone' ? 'orange' : 'cyan'}" style="width:100%;justify-content:center;padding:8px 12px;">
                ${esc(OPERATING_MODES[state.powerMode].note)}
              </div>
            </section>

            <section class="card" aria-label="3D Rugged Enclosure Preview">
              <div class="card-head">
                <div>
                  <h2 class="card-title">4. Rugged Enclosure 3D CAD Preview</h2>
                  <p class="card-subtitle">PETG Shell + Safety-Orange TPU Bumper &amp; Carry Handle (STL / GLB)</p>
                </div>
                <div class="controls-row" style="margin-bottom:0;">
                  <button id="btn-rot-left">⟲</button>
                  <button id="btn-rot-right">⟳</button>
                </div>
              </div>
              <div class="canvas-box">
                <canvas id="enclosure-canvas" aria-label="3D preview of SolarAlert Radio enclosure"></canvas>
              </div>
            </section>

            <section class="card" aria-label="Emergency Kit Readiness Checklist">
              <div class="card-head">
                <div>
                  <h2 class="card-title">5. Go-Bag Preparedness Checklist</h2>
                  <p class="card-subtitle">${checkedCount} / ${CHECKLIST_ITEMS.length} checks verified before storm or backcountry trip</p>
                </div>
                <span class="pill ${checkedCount === CHECKLIST_ITEMS.length ? 'green' : 'orange'}">${Math.round((checkedCount / CHECKLIST_ITEMS.length) * 100)}% READY</span>
              </div>
              <div class="checklist">
                ${CHECKLIST_ITEMS.map(
                  (it) =>
                    `<label class="check-item">
                      <input type="checkbox" data-check-id="${it.id}" ${state.checklist[it.id] ? 'checked' : ''} />
                      <span>${esc(it.label)}</span>
                    </label>`,
                ).join('')}
              </div>
            </section>
          </div>
        </main>

        <footer class="footer-note">
          Creative Guild Batch 3 Project #77 · SolarAlert Radio (<code>noaa-fm-emergency-weather-radio</code>) · 100% Original MIT Open-Source Hardware &amp; Firmware
        </footer>
      </div>
    `;

    // Bind events
    root.querySelector<HTMLSelectElement>('#select-region')?.addEventListener('change', (e) => {
      state.regionId = (e.target as HTMLSelectElement).value;
      const presets = getRegionPresets();
      if (presets.length > 0) {
        state.tunedBand = presets[0].band;
        state.tunedFreqKhz = presets[0].freqKhz;
      }
      state.scanResults = [];
      render();
    });

    root.querySelectorAll<HTMLButtonElement>('[data-band-filter]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.bandFilter = btn.dataset.bandFilter as AppState['bandFilter'];
        render();
      });
    });

    root.querySelector<HTMLInputElement>('#input-search')?.addEventListener('input', (e) => {
      state.searchQuery = (e.target as HTMLInputElement).value;
      render();
    });

    root.querySelectorAll<HTMLButtonElement>('[data-tune-band]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.tunedBand = btn.dataset.tuneBand as RadioBand;
        state.tunedFreqKhz = Number(btn.dataset.tuneFreq);
        render();
      });
    });

    root.querySelectorAll<HTMLButtonElement>('[data-del-preset]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.delPreset!;
        state.customPresets = state.customPresets.filter((p) => p.id !== id);
        saveCustomPresets(state.customPresets);
        render();
      });
    });

    root.querySelector<HTMLFormElement>('#form-add-preset')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const band = (root.querySelector<HTMLSelectElement>('#add-band')?.value ?? 'FM') as RadioBand;
      const rawFreq = Number(root.querySelector<HTMLInputElement>('#add-freq')?.value ?? '');
      const label = (root.querySelector<HTMLInputElement>('#add-label')?.value ?? '').trim();
      const callsign = ((root.querySelector<HTMLInputElement>('#add-call')?.value ?? '').trim() || 'CUSTOM').toUpperCase();

      const freqKhz = band === 'AM' ? Math.round(rawFreq) : Math.round(rawFreq * 1000);
      if (!isValidFrequency(band, freqKhz)) {
        state.formError =
          band === 'FM'
            ? 'FM frequency must be 64.0 – 108.0 MHz'
            : band === 'AM'
              ? 'AM frequency must be 520 – 1710 kHz'
              : 'NOAA WB must be one of 162.400, 162.425, 162.450, 162.475, 162.500, 162.525, 162.550 MHz';
        render();
        return;
      }
      state.formError = '';
      state.customPresets.push({
        id: `custom-${Date.now()}`,
        regionId: state.regionId,
        band,
        freqKhz,
        label,
        callsign,
        role: 'COMMUNITY',
        baseRssiDbuv: 46,
        baseSnrDb: 18,
      });
      saveCustomPresets(state.customPresets);
      state.tunedBand = band;
      state.tunedFreqKhz = freqKhz;
      render();
    });

    root.querySelector('#btn-export-c')?.addEventListener('click', () => {
      state.exportMode = state.exportMode === 'c-header' ? 'none' : 'c-header';
      render();
    });
    root.querySelector('#btn-export-json')?.addEventListener('click', () => {
      state.exportMode = state.exportMode === 'json' ? 'none' : 'json';
      render();
    });

    root.querySelector<HTMLSelectElement>('#select-terrain')?.addEventListener('change', (e) => {
      state.terrain = (e.target as HTMLSelectElement).value as TerrainEnv;
      render();
    });

    root.querySelector('#btn-antenna')?.addEventListener('click', () => {
      state.antennaExtended = !state.antennaExtended;
      render();
    });

    root.querySelector('#btn-autoscan')?.addEventListener('click', () => {
      state.scanResults = runSimulatedAutoScan(
        state.tunedBand,
        getRegionPresets(),
        state.terrain,
        state.antennaExtended,
      );
      if (state.scanResults.length > 0) {
        state.tunedFreqKhz = state.scanResults[0].freqKhz;
      }
      render();
    });

    root.querySelector('#btn-next-wx')?.addEventListener('click', () => {
      const idx = (NOAA_CHANNELS_KHZ as readonly number[]).indexOf(state.tunedFreqKhz);
      const next = (idx + 1) % NOAA_CHANNELS_KHZ.length;
      state.tunedFreqKhz = NOAA_CHANNELS_KHZ[next];
      render();
    });

    root.querySelector('#btn-screen-off')?.addEventListener('click', () => {
      state.screenOffMode = !state.screenOffMode;
      render();
    });

    root.querySelector('#btn-sos-toggle')?.addEventListener('click', () => {
      state.sosActive = !state.sosActive;
      render();
    });

    root.querySelector('#btn-spotlight')?.addEventListener('click', () => {
      const modes: AppState['spotlightMode'][] = ['OFF', 'LOW 25%', 'HIGH 100%', 'STROBE'];
      state.spotlightMode = modes[(modes.indexOf(state.spotlightMode) + 1) % modes.length];
      render();
    });

    root.querySelector<HTMLSelectElement>('#select-goertzel')?.addEventListener('change', (e) => {
      state.goertzelScenario = (e.target as HTMLSelectElement).value as AppState['goertzelScenario'];
      render();
    });

    root.querySelector('#btn-run-goertzel')?.addEventListener('click', () => {
      const res = runGoertzel1050Hz(synthesizeTestTone(state.goertzelScenario));
      state.lastGoertzel = res;
      if (res.detected) {
        state.speakerWakeAlert = true;
        state.screenOffMode = false;
      }
      render();
    });

    root.querySelector('#btn-ack-alert')?.addEventListener('click', () => {
      state.speakerWakeAlert = false;
      render();
    });

    root.querySelector<HTMLSelectElement>('#select-power-mode')?.addEventListener('change', (e) => {
      state.powerMode = (e.target as HTMLSelectElement).value as OperatingMode;
      render();
    });

    root.querySelector<HTMLInputElement>('#range-battery')?.addEventListener('input', (e) => {
      state.batteryMah = Number((e.target as HTMLInputElement).value);
      render();
    });

    root.querySelector<HTMLInputElement>('#range-solar')?.addEventListener('input', (e) => {
      state.solarWatt = Number((e.target as HTMLInputElement).value);
      render();
    });

    root.querySelector<HTMLInputElement>('#range-sun')?.addEventListener('input', (e) => {
      state.sunHours = Number((e.target as HTMLInputElement).value);
      render();
    });

    root.querySelector('#btn-rot-left')?.addEventListener('click', () => {
      state.previewYaw -= 20;
      render();
    });

    root.querySelector('#btn-rot-right')?.addEventListener('click', () => {
      state.previewYaw += 20;
      render();
    });

    root.querySelectorAll<HTMLInputElement>('[data-check-id]').forEach((cb) => {
      cb.addEventListener('change', () => {
        state.checklist[cb.dataset.checkId!] = cb.checked;
        render();
      });
    });

    const canvas = root.querySelector<HTMLCanvasElement>('#enclosure-canvas');
    if (canvas) {
      drawEnclosurePreview(canvas, state.previewYaw, {
        sosActive: state.sosActive,
        alertActive: state.speakerWakeAlert,
        antennaExtended: state.antennaExtended,
        freqLabel: formatFrequency(state.tunedBand, state.tunedFreqKhz),
      });
    }
  };

  render();
}
