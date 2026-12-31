import React, { useMemo, useState } from 'react';
import type {
  Bean,
  FlavorScores,
  Recipe,
  SimulatorStatus,
  TelemetryFrame,
  TelemetryPoint,
} from '../../shared/types';
import { api } from '../api';
import { WeightFlowCharts } from './WeightFlowCharts';

interface LiveBrewDashboardProps {
  beans: Bean[];
  recipes: Recipe[];
  selectedRecipe: Recipe | null;
  onSelectRecipe: (recipe: Recipe) => void;
  telemetry: TelemetryFrame | null;
  curve: TelemetryPoint[];
  simStatus: SimulatorStatus | null;
  wsConnected: boolean;
  connectedDevices: string[];
  onSendScaleCommand: (action: 'tare' | 'timer_toggle' | 'timer_reset' | 'arm_auto') => void;
  onBrewSaved: () => Promise<void>;
  onResetLocalCurve: (pts?: TelemetryPoint[]) => void;
}

function fmtTimer(ms: number): string {
  const sec = Math.max(0, Math.floor(ms / 1000));
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

export const LiveBrewDashboard: React.FC<LiveBrewDashboardProps> = ({
  beans,
  recipes,
  selectedRecipe,
  onSelectRecipe,
  telemetry,
  curve,
  simStatus,
  wsConnected,
  connectedDevices,
  onSendScaleCommand,
  onBrewSaved,
  onResetLocalCurve,
}) => {
  const [selectedBeanId, setSelectedBeanId] = useState<number>(beans[0]?.id ?? 0);
  const [doseG, setDoseG] = useState<number>(selectedRecipe?.doseG ?? 20);
  const [speed, setSpeed] = useState<number>(6);
  const [saving, setSaving] = useState(false);
  const [saveBanner, setSaveBanner] = useState<string | null>(null);
  const [brewTitle, setBrewTitle] = useState('');
  const [tastingNotes, setTastingNotes] = useState('');
  const [scores, setScores] = useState<FlavorScores>({
    acidity: 8.5,
    sweetness: 8.8,
    body: 7.8,
    clarity: 8.9,
    aftertaste: 8.6,
    balance: 8.7,
  });

  // Keep dose synced when user switches recipes
  React.useEffect(() => {
    if (selectedRecipe) setDoseG(selectedRecipe.doseG);
  }, [selectedRecipe?.id]);

  React.useEffect(() => {
    if (selectedBeanId === 0 && beans.length > 0) setSelectedBeanId(beans[0].id);
  }, [beans, selectedBeanId]);

  const activeWeight = telemetry?.weightG ?? simStatus?.currentWeightG ?? 0;
  const activeFlow = telemetry?.flowRateGps ?? simStatus?.currentFlowGps ?? 0;
  const activeTimerMs = telemetry?.timerMs ?? simStatus?.elapsedMs ?? 0;
  const ratio = doseG > 0 && activeWeight > 0 ? activeWeight / doseG : 0;
  const activeSlug = selectedRecipe?.slug ?? 'kasuya-46';

  const currentStageIdx = useMemo(() => {
    if (!selectedRecipe) return 0;
    const sec = activeTimerMs / 1000;
    const idx = selectedRecipe.stages.findIndex((st) => sec >= st.startSec && sec <= st.endSec);
    return idx >= 0 ? idx : selectedRecipe.stages.length - 1;
  }, [selectedRecipe, activeTimerMs]);

  const handleStartSim = async () => {
    setSaveBanner(null);
    await api.simStart(activeSlug, speed);
  };

  const handleInstant46 = async () => {
    setSaveBanner(null);
    const res = await api.simComplete(activeSlug);
    onResetLocalCurve(res.curve);
  };

  const handleReset = async () => {
    setSaveBanner(null);
    await api.simReset(activeSlug);
    onResetLocalCurve([]);
  };

  const handleSpeedChange = async (nextSpeed: number) => {
    setSpeed(nextSpeed);
    await api.simSpeed(nextSpeed);
  };

  const handleSaveBrew = async (e: React.FormEvent) => {
    e.preventDefault();
    if (curve.length === 0 && activeWeight <= 0) return;
    setSaving(true);
    try {
      const bean = beans.find((b) => b.id === selectedBeanId) ?? null;
      const defaultTitle = `${bean ? bean.name : 'Pour-Over'} · ${selectedRecipe?.name ?? 'Custom'}`;
      await api.createBrew({
        title: brewTitle.trim() || defaultTitle,
        beanId: bean?.id ?? null,
        recipeId: selectedRecipe?.id ?? null,
        doseG,
        finalWeightG: activeWeight,
        durationMs: activeTimerMs,
        waterTempC: selectedRecipe?.waterTempC ?? 92,
        grindSetting: selectedRecipe?.grindSetting ?? 'Medium',
        scores,
        tastingNotes: tastingNotes.trim() || 'Recorded via BrewFlow live telemetry.',
        source: connectedDevices.length > 0 ? 'hardware' : 'simulator',
        curve,
      });
      setBrewTitle('');
      setTastingNotes('');
      setSaveBanner('Brew saved to Flavor Journal and bean stock updated.');
      await onBrewSaved();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Top Control Filter Bar (single row above charts per dataviz rules) */}
      <div className="card" style={{ padding: '14px 18px' }}>
        <div className="controls-row" style={{ justifyContent: 'space-between' }}>
          <div className="controls-row">
            <div className="field-group">
              <label className="field-label" htmlFor="live-recipe-select">Recipe Guide</label>
              <select
                id="live-recipe-select"
                className="select"
                value={selectedRecipe?.id ?? ''}
                onChange={(e) => {
                  const found = recipes.find((r) => r.id === Number(e.target.value));
                  if (found) onSelectRecipe(found);
                }}
              >
                {recipes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name} ({r.doseG}g → {r.targetWaterG}g)
                  </option>
                ))}
              </select>
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="live-bean-select">Coffee Bean</label>
              <select
                id="live-bean-select"
                className="select"
                value={selectedBeanId}
                onChange={(e) => setSelectedBeanId(Number(e.target.value))}
              >
                {beans.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} ({b.remainingWeightG.toFixed(0)}g left)
                  </option>
                ))}
              </select>
            </div>

            <div className="field-group" style={{ width: 92 }}>
              <label className="field-label" htmlFor="live-dose-input">Dose (g)</label>
              <input
                id="live-dose-input"
                type="number"
                className="input tabular"
                min={5}
                max={60}
                step={0.5}
                value={doseG}
                onChange={(e) => setDoseG(Math.max(1, Number(e.target.value) || 15))}
              />
            </div>
          </div>

          <div className="controls-row">
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleStartSim}
              data-testid="sim-start-btn"
            >
              {simStatus?.running && !simStatus.paused ? 'Streaming 4:6…' : 'Play 4:6 Simulator'}
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => api.simPause()}
              disabled={!simStatus?.running}
              data-testid="sim-pause-btn"
            >
              {simStatus?.paused ? 'Resume' : 'Pause'}
            </button>
            <button
              type="button"
              className="btn"
              onClick={handleInstant46}
              data-testid="sim-instant-btn"
            >
              Instant Full 4:6 Curve
            </button>
            <button type="button" className="btn" onClick={handleReset} data-testid="sim-reset-btn">
              Reset
            </button>
            <select
              aria-label="Simulator playback speed"
              className="select"
              value={speed}
              onChange={(e) => handleSpeedChange(Number(e.target.value))}
            >
              <option value={1}>1× Real-Time</option>
              <option value={4}>4× Speed</option>
              <option value={6}>6× Speed</option>
              <option value={12}>12× Fast</option>
            </select>
          </div>
        </div>
      </div>

      {/* Hero KPI Row (proportional figures, system sans) */}
      <div className="kpi-grid">
        <div className="kpi-tile">
          <div className="kpi-label">Total Weight</div>
          <div className="kpi-value" data-testid="kpi-weight">
            {activeWeight.toFixed(1)}
            <span className="kpi-unit">g</span>
          </div>
          <div className="kpi-meta">
            Target {selectedRecipe?.targetWaterG ?? 300}g · {telemetry?.state ?? (simStatus?.completed ? 'finished' : 'armed')}
          </div>
        </div>

        <div className="kpi-tile">
          <div className="kpi-label">Live Flow Rate</div>
          <div className="kpi-value" data-testid="kpi-flow">
            {activeFlow.toFixed(1)}
            <span className="kpi-unit">g/s</span>
          </div>
          <div className="kpi-meta">80 Hz HX711 OLS slope</div>
        </div>

        <div className="kpi-tile">
          <div className="kpi-label">Brew Timer</div>
          <div className="kpi-value" data-testid="kpi-timer">
            {fmtTimer(activeTimerMs)}
          </div>
          <div className="kpi-meta">
            {simStatus?.currentStageLabel || selectedRecipe?.stages[0]?.label || 'Ready for first drop'}
          </div>
        </div>

        <div className="kpi-tile">
          <div className="kpi-label">Live Brew Ratio</div>
          <div className="kpi-value" data-testid="kpi-ratio">
            1:{ratio > 0 ? ratio.toFixed(1) : '0.0'}
          </div>
          <div className="kpi-meta">
            Dose {doseG}g · Target 1:{selectedRecipe ? (selectedRecipe.targetWaterG / doseG).toFixed(1) : '15.0'}
          </div>
        </div>
      </div>

      {/* Stage Guide Strip */}
      {selectedRecipe && (
        <div className="card" style={{ padding: '14px 18px' }}>
          <div className="card-header" style={{ marginBottom: 10 }}>
            <div>
              <h2 className="card-title">{selectedRecipe.name} — Stage Guide</h2>
              <p className="card-subtitle">
                {selectedRecipe.method} · {selectedRecipe.waterTempC}°C · {selectedRecipe.grindSetting}
              </p>
            </div>
            <div className="controls-row">
              <span className="pill">
                <span
                  className="status-dot"
                  style={{ background: wsConnected ? 'var(--status-good)' : 'var(--status-warning)' }}
                />
                {wsConnected ? 'WS Live' : 'WS Reconnecting'}
              </span>
              <button type="button" className="btn btn-sm" onClick={() => onSendScaleCommand('tare')}>
                Scale Tare
              </button>
              <button type="button" className="btn btn-sm" onClick={() => onSendScaleCommand('timer_toggle')}>
                Timer Toggle
              </button>
            </div>
          </div>

          <div className="stage-strip">
            {selectedRecipe.stages.map((st, idx) => (
              <div key={idx} className={`stage-chip ${idx === currentStageIdx ? 'active' : ''}`}>
                <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
                  {idx + 1}. {st.label}
                </div>
                <div className="tabular" style={{ color: 'var(--text-secondary)', marginTop: 2 }}>
                  {fmtTimer(st.startSec * 1000)}–{fmtTimer(st.endSec * 1000)} · Target {st.targetWeightG}g
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Synchronized Single-Axis Weight & Flow Charts */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Live Pour-Over Telemetry Curves</h2>
            <p className="card-subtitle">
              Separate single-axis plots for total weight (g) and flow rate (g/s) with recipe bloom & stage targets.
            </p>
          </div>
        </div>
        <WeightFlowCharts
          series={[
            {
              id: 'live-brew',
              label: connectedDevices.length > 0 ? `Scale (${connectedDevices[0]})` : 'Live Pour Curve',
              colorVar: 'var(--series-1)',
              points: curve,
            },
          ]}
          guideStages={selectedRecipe?.stages ?? []}
          maxDurationSec={
            selectedRecipe && selectedRecipe.stages.length > 0
              ? selectedRecipe.stages[selectedRecipe.stages.length - 1].endSec
              : 215
          }
        />
      </div>

      {/* Save Recorded Brew Panel */}
      <form className="card" onSubmit={handleSaveBrew}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Log Current Brew & Rate Flavor</h2>
            <p className="card-subtitle">
              Persist this curve to SQLite, score 6 sensory axes, and auto-deduct {doseG}g from your selected bean stock.
            </p>
          </div>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={saving || (curve.length === 0 && activeWeight <= 0)}
            data-testid="save-brew-btn"
          >
            {saving ? 'Saving…' : 'Save Brew to Journal'}
          </button>
        </div>

        {saveBanner && (
          <div
            data-testid="save-brew-banner"
            style={{
              marginBottom: 12,
              padding: '8px 12px',
              borderRadius: 8,
              background: 'var(--surface-2)',
              border: '1px solid var(--status-good)',
              color: 'var(--delta-good-text)',
              fontWeight: 500,
            }}
          >
            {saveBanner}
          </div>
        )}

        <div className="grid-2" style={{ marginBottom: 12 }}>
          <div className="field-group">
            <label className="field-label" htmlFor="brew-title-input">Brew Title (optional)</label>
            <input
              id="brew-title-input"
              className="input"
              placeholder="e.g. Morning 4:6 Yirgacheffe Dial-In"
              value={brewTitle}
              onChange={(e) => setBrewTitle(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="brew-notes-input">Tasting Notes</label>
            <input
              id="brew-notes-input"
              className="input"
              placeholder="e.g. Juicy peach acidity, clean floral finish"
              value={tastingNotes}
              onChange={(e) => setTastingNotes(e.target.value)}
            />
          </div>
        </div>

        <div className="grid-3">
          {(['acidity', 'sweetness', 'body', 'clarity', 'aftertaste', 'balance'] as const).map((axis) => (
            <div key={axis} className="field-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                <span style={{ textTransform: 'capitalize', color: 'var(--text-secondary)' }}>{axis}</span>
                <span className="tabular" style={{ fontWeight: 600 }}>{scores[axis].toFixed(1)}</span>
              </div>
              <input
                type="range"
                min={1}
                max={10}
                step={0.5}
                value={scores[axis]}
                onChange={(e) => setScores((s) => ({ ...s, [axis]: Number(e.target.value) }))}
              />
            </div>
          ))}
        </div>
      </form>
    </div>
  );
};
