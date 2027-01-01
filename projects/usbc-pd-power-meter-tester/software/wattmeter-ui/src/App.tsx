import React, { useEffect, useMemo, useRef, useState } from 'react';
import { DEMO_SCENARIOS } from './demo/profiles';
import {
  FLAG_EPR_ACTIVE,
  type TelemetrySample,
} from './protocol/binaryFrame';
import { buildTelemetryCsv, triggerCsvDownload } from './protocol/csvExport';
import { WebSerialClient } from './serial/webSerialClient';
import { CableAnalyzer } from './components/CableAnalyzer';
import { PdPacketLog } from './components/PdPacketLog';
import { PdoTable } from './components/PdoTable';
import { WaveformStack } from './components/WaveformStack';

const MAX_BUFFER_SAMPLES = 1500;

function seedScenarioBuffer(scenarioId: string): TelemetrySample[] {
  const sc = DEMO_SCENARIOS.find((s) => s.id === scenarioId) ?? DEMO_SCENARIOS[0];
  const samples: TelemetrySample[] = [];
  let eWh = 0;
  let cMah = 0;
  const dt = 0.05; // 20 Hz demo tick for crisp 12-second pre-seeded history
  for (let i = 0; i < 240; i++) {
    const s = sc.sampleAt(i * dt, i, eWh, cMah, dt);
    eWh = s.energyWh;
    cMah = s.chargeMah;
    samples.push(s);
  }
  return samples;
}

export const App: React.FC = () => {
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [mode, setMode] = useState<'demo' | 'serial'>('demo');
  const [scenarioId, setScenarioId] = useState<string>(DEMO_SCENARIOS[0].id);
  const [paused, setPaused] = useState<boolean>(false);
  const [windowSec, setWindowSec] = useState<number>(15);
  const [showRipple, setShowRipple] = useState<boolean>(false);
  const [viewMode, setViewMode] = useState<'chart' | 'table'>('chart');
  const [serialNotice, setSerialNotice] = useState<string>('');
  const [csvExportCount, setCsvExportCount] = useState<number>(0);

  const [samples, setSamples] = useState<TelemetrySample[]>(() =>
    seedScenarioBuffer(DEMO_SCENARIOS[0].id)
  );

  const serialRef = useRef<WebSerialClient>(new WebSerialClient());
  const simTimeRef = useRef<number>(12.0);
  const seqRef = useRef<number>(240);

  const scenario = useMemo(
    () => DEMO_SCENARIOS.find((s) => s.id === scenarioId) ?? DEMO_SCENARIOS[0],
    [scenarioId]
  );

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  // Reset buffer when switching offline demo scenario
  const handleScenarioChange = (nextId: string) => {
    setScenarioId(nextId);
    const seeded = seedScenarioBuffer(nextId);
    simTimeRef.current = 12.0;
    seqRef.current = seeded.length;
    setSamples(seeded);
    setSerialNotice('');
  };

  // Offline Fast-Charge Curve Demo Engine (20Hz smooth animation, 100Hz hardware parity)
  useEffect(() => {
    if (mode !== 'demo' || paused) return;
    const timer = window.setInterval(() => {
      const dt = 0.05;
      simTimeRef.current += dt;
      const nextSeq = seqRef.current++;
      setSamples((prev) => {
        const last = prev[prev.length - 1];
        const next = scenario.sampleAt(
          simTimeRef.current,
          nextSeq,
          last ? last.energyWh : 0,
          last ? last.chargeMah : 0,
          dt
        );
        const merged = prev.length >= MAX_BUFFER_SAMPLES ? prev.slice(prev.length - MAX_BUFFER_SAMPLES + 1) : prev;
        return [...merged, next];
      });
    }, 50);
    return () => window.clearInterval(timer);
  }, [mode, paused, scenario]);

  const handleConnectWebSerial = async () => {
    if (mode === 'serial') {
      await serialRef.current.disconnect();
      setMode('demo');
      setSerialNotice('Disconnected from USB-C serial device — returned to Offline Demo Mode.');
      return;
    }
    try {
      setSerialNotice('');
      await serialRef.current.connect(
        (incoming) => {
          setSamples((prev) => {
            const combined = [...prev, ...incoming];
            return combined.length > MAX_BUFFER_SAMPLES
              ? combined.slice(combined.length - MAX_BUFFER_SAMPLES)
              : combined;
          });
        },
        (reason) => {
          setMode('demo');
          setSerialNotice(`WebSerial closed (${reason}) — switched back to Offline Demo Mode.`);
        }
      );
      setSamples([]);
      setMode('serial');
      setSerialNotice('Connected to WattMeter PD @ 100Hz binary telemetry.');
    } catch (err) {
      setSerialNotice(
        err instanceof Error ? err.message : 'Unable to open WebSerial port — continuing in Offline Demo Mode.'
      );
    }
  };

  const handleExportCsv = () => {
    const csv = buildTelemetryCsv(samples, mode === 'serial' ? 'Live WebSerial' : scenario.name);
    const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
    triggerCsvDownload(csv, `wattmeter-pd-${scenario.id}-${stamp}.csv`);
    setCsvExportCount((c) => c + 1);
  };

  const latest = samples[samples.length - 1];
  const peakPowerW = useMemo(
    () => samples.reduce((mx, s) => Math.max(mx, s.powerW), 0),
    [samples]
  );

  const activePdoIdx = latest?.pdContractIdx || scenario.activePdoIndex;
  const isEprActive = latest ? (latest.flags & FLAG_EPR_ACTIVE) !== 0 : false;
  const tableRows = useMemo(() => samples.slice(-25).reverse(), [samples]);

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="brand-group">
          <div className="brand-mark" aria-hidden="true">
            W·PD
          </div>
          <div>
            <h1 className="brand-title">WattMeter PD — USB-C PD 3.1 140W Workbench</h1>
            <p className="brand-subtitle">
              INA228 20-bit Telemetry · FUSB302B PD/E-Marker Analyzer · 100 Hz WebSerial &amp; Offline Demo
            </p>
          </div>
        </div>

        <div className="top-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => void handleConnectWebSerial()}
            data-testid="webserial-btn"
          >
            {mode === 'serial' ? 'Disconnect USB-C' : 'Connect WebSerial'}
          </button>
          <button
            type="button"
            className="btn"
            onClick={handleExportCsv}
            data-testid="export-csv-btn"
          >
            Export CSV{csvExportCount > 0 ? ` (${csvExportCount})` : ''}
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            data-testid="theme-toggle-btn"
          >
            {theme === 'dark' ? 'Light Theme' : 'Dark Theme'}
          </button>
        </div>
      </header>

      <div className="status-banner" role="status">
        <div className="controls-row">
          <span className={`status-pill ${mode === 'serial' ? 'good' : 'neutral'}`}>
            {mode === 'serial' ? '● Live Hardware (100 Hz)' : '◆ Offline Demo Mode'}
          </span>
          {isEprActive && <span className="status-pill good">✓ PD 3.1 EPR 28V Active</span>}
          {latest?.direction === 'REV' && (
            <span className="status-pill warn">⇄ Reverse Flow (J2→J1)</span>
          )}
          <span style={{ color: 'var(--text-secondary)' }}>
            {serialNotice || `Profile: ${scenario.name}`}
          </span>
        </div>

        <div className="controls-row">
          <label htmlFor="scenario-select" style={{ fontSize: 12, color: 'var(--text-muted)' }}>
            Demo Curve:
          </label>
          <select
            id="scenario-select"
            className="select-input"
            value={scenarioId}
            onChange={(e) => handleScenarioChange(e.target.value)}
            disabled={mode === 'serial'}
            data-testid="scenario-select"
          >
            {DEMO_SCENARIOS.map((sc) => (
              <option key={sc.id} value={sc.id}>
                {sc.shortName}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Hero KPI Row */}
      <section className="kpi-grid" aria-label="Live Power Measurements">
        <div className="kpi-card">
          <div className="kpi-label">
            <span className="swatch" style={{ background: 'var(--series-voltage)' }} />
            VBUS Voltage
          </div>
          <div className="kpi-value" data-testid="kpi-voltage">
            {latest ? latest.vbusV.toFixed(3) : '0.000'}
            <span className="kpi-unit">V</span>
          </div>
          <div className="kpi-meta">
            CC1 {latest ? latest.cc1V.toFixed(2) : '0.00'}V · CC2 {latest ? latest.cc2V.toFixed(2) : '0.00'}V
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="swatch" style={{ background: 'var(--series-current)' }} />
            Current ({latest?.direction ?? 'IDLE'})
          </div>
          <div className="kpi-value" data-testid="kpi-current">
            {latest ? `${latest.currentA >= 0 ? '+' : ''}${latest.currentA.toFixed(3)}` : '0.000'}
            <span className="kpi-unit">A</span>
          </div>
          <div className="kpi-meta">10 mΩ Kelvin · 31.25 µA/LSB</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="swatch" style={{ background: 'var(--series-power)' }} />
            Power
          </div>
          <div className="kpi-value" data-testid="kpi-power">
            {latest ? latest.powerW.toFixed(2) : '0.00'}
            <span className="kpi-unit">W</span>
          </div>
          <div className="kpi-meta">Peak Hold: {peakPowerW.toFixed(2)} W</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="swatch" style={{ background: 'var(--series-ripple)' }} />
            VBUS Ripple
          </div>
          <div className="kpi-value">
            {latest ? latest.rippleMvpp.toFixed(1) : '0.0'}
            <span className="kpi-unit">mVpp</span>
          </div>
          <div className="kpi-meta">64-sample sliding window</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">Accumulated Energy</div>
          <div className="kpi-value">
            {latest ? (latest.energyWh * 1000).toFixed(1) : '0.0'}
            <span className="kpi-unit">mWh</span>
          </div>
          <div className="kpi-meta">{latest ? latest.chargeMah.toFixed(2) : '0.00'} mAh</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">INA228 Die Temp</div>
          <div className="kpi-value">
            {latest ? latest.dieTempC.toFixed(1) : '25.0'}
            <span className="kpi-unit">°C</span>
          </div>
          <div className="kpi-meta">Samples: {samples.length}</div>
        </div>
      </section>

      {/* Main Split: Synchronized Waveform Stack + PDO/Cable Side Column */}
      <div className="main-grid">
        <section className="panel" aria-label="Real-Time Synchronized Waveforms">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Synchronized V / I / W Oscilloscope</h2>
              <p className="panel-subtitle">
                Single-axis small multiples (shared timebase &amp; crosshair — zero dual-axis distortion)
              </p>
            </div>

            <div className="controls-row">
              <button
                type="button"
                className={`btn ${paused ? 'btn-active' : ''}`}
                onClick={() => setPaused((p) => !p)}
                data-testid="pause-btn"
              >
                {paused ? 'Resume' : 'Pause'}
              </button>
              {[10, 15, 30].map((sec) => (
                <button
                  key={sec}
                  type="button"
                  className={`btn ${windowSec === sec ? 'btn-active' : ''}`}
                  onClick={() => setWindowSec(sec)}
                >
                  {sec}s
                </button>
              ))}
              <button
                type="button"
                className={`btn ${showRipple ? 'btn-active' : ''}`}
                onClick={() => setShowRipple((r) => !r)}
                data-testid="ripple-toggle-btn"
              >
                Ripple Lane
              </button>
              <button
                type="button"
                className={`btn ${viewMode === 'table' ? 'btn-active' : ''}`}
                onClick={() => setViewMode((v) => (v === 'chart' ? 'table' : 'chart'))}
                data-testid="table-view-btn"
              >
                {viewMode === 'chart' ? 'Table View' : 'Chart View'}
              </button>
            </div>
          </div>

          {viewMode === 'chart' ? (
            <WaveformStack
              samples={samples}
              windowSec={windowSec}
              showRipple={showRipple}
              theme={theme}
            />
          ) : (
            <div className="table-scroll" data-testid="accessible-data-table">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Time (s)</th>
                    <th>VBUS (V)</th>
                    <th>Current (A)</th>
                    <th>Power (W)</th>
                    <th>Ripple (mVpp)</th>
                    <th>Dir</th>
                    <th>PDO</th>
                  </tr>
                </thead>
                <tbody>
                  {tableRows.map((row) => (
                    <tr key={`${row.timestampMs}-${row.seq}`}>
                      <td>{(row.timestampMs / 1000).toFixed(2)}</td>
                      <td>{row.vbusV.toFixed(3)}</td>
                      <td>{row.currentA.toFixed(3)}</td>
                      <td>{row.powerW.toFixed(2)}</td>
                      <td>{row.rippleMvpp.toFixed(1)}</td>
                      <td>{row.direction}</td>
                      <td>#{row.pdContractIdx}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <div className="side-stack">
          <CableAnalyzer
            cableLabel={scenario.cableLabel}
            emarker={scenario.emarker}
            resistanceMohm={latest?.cableMohm || scenario.cableMohm}
          />
          <PdoTable
            chargerLabel={scenario.chargerLabel}
            pdos={scenario.pdos}
            activePdoIndex={activePdoIdx}
          />
        </div>
      </div>

      <div className="bottom-grid">
        <PdPacketLog entries={scenario.packetLog} />
      </div>

      <footer className="footer-note">
        <span>WattMeter PD v1.0 · Creative Guild Open Hardware #66 (MIT License)</span>
        <span>58×28 mm 4-Layer 2oz PCB · INA228 + FUSB302B + ESP32-C3 · 100% Original Open Design</span>
      </footer>
    </div>
  );
};
