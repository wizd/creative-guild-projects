import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  BUILTIN_RECIPES,
  CleaningRecipe,
  computeDegasDutyPct,
  exportFirmwareRecipePayload,
  MAX_SAFE_SETPOINT_C,
  validateRecipe,
} from './domain/recipes';
import {
  canResetFault,
  createInitialSnapshot,
  formatMmSs,
  SimulatorSnapshot,
  stepSimulator,
} from './domain/simulator';
import {
  CleaningLogEntry,
  loadCustomRecipes,
  loadLogs,
  saveCustomRecipes,
  saveLogs,
} from './domain/storage';
import { OledMirror } from './components/OledMirror';
import { DegasConfigurator } from './components/DegasConfigurator';
import { TelemetryChart } from './components/TelemetryChart';
import { SafetyPanel } from './components/SafetyPanel';
import { CleaningLogTable } from './components/CleaningLogTable';

function nowStamp(): string {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export const App: React.FC = () => {
  const [customRecipes, setCustomRecipes] = useState<CleaningRecipe[]>(() =>
    loadCustomRecipes<CleaningRecipe>(),
  );
  const allRecipes = useMemo(() => [...BUILTIN_RECIPES, ...customRecipes], [customRecipes]);

  const [selectedId, setSelectedId] = useState<string>(BUILTIN_RECIPES[1].id); // Default: PCB Flux Degas 3s/1s
  const baseSelected = useMemo(
    () => allRecipes.find((r) => r.id === selectedId) ?? BUILTIN_RECIPES[0],
    [allRecipes, selectedId],
  );

  const [draftRecipe, setDraftRecipe] = useState<CleaningRecipe>(baseSelected);
  const [snap, setSnap] = useState<SimulatorSnapshot>(() => createInitialSnapshot(baseSelected));
  const [simSpeed, setSimSpeed] = useState<1 | 10 | 30>(10);
  const [fluidNote, setFluidNote] = useState<string>(baseSelected.recommendedFluid);
  const [logs, setLogs] = useState<CleaningLogEntry[]>(() => loadLogs());
  const [newName, setNewName] = useState<string>('');
  const [formMsg, setFormMsg] = useState<string>('');
  const [exportPreview, setExportPreview] = useState<string>('');

  const loggedRunRef = useRef<boolean>(false);

  const handleSelectRecipe = (recipe: CleaningRecipe) => {
    if (snap.state === 'RUNNING') return;
    setSelectedId(recipe.id);
    setDraftRecipe({ ...recipe });
    setFluidNote(recipe.recommendedFluid);
    setSnap(createInitialSnapshot(recipe));
    setFormMsg('');
    loggedRunRef.current = false;
  };

  // Simulation loop (runs at 250ms visual cadence, advancing simSpeed seconds per second)
  useEffect(() => {
    if (snap.state !== 'RUNNING' && snap.state !== 'FAULT_LOCKOUT') return;
    const intervalMs = simSpeed === 1 ? 1000 : simSpeed === 10 ? 200 : 100;
    const stepSec = simSpeed === 1 ? 1 : simSpeed === 10 ? 2 : 3;

    const timer = window.setInterval(() => {
      setSnap((prev) => {
        const next = stepSimulator(prev, draftRecipe, stepSec);
        return next;
      });
    }, intervalMs);

    return () => window.clearInterval(timer);
  }, [snap.state, simSpeed, draftRecipe]);

  // Automatically record completed or faulted cycles into the tank cleaning logbook
  useEffect(() => {
    if ((snap.state === 'COMPLETE' || snap.state === 'FAULT_LOCKOUT') && !loggedRunRef.current) {
      loggedRunRef.current = true;
      const degasText =
        draftRecipe.degasMode === 'none'
          ? '连续 100%'
          : `脉冲 ${draftRecipe.degasOnSec}s/${draftRecipe.degasOffSec}s (${computeDegasDutyPct(draftRecipe)}%)`;
      const entry: CleaningLogEntry = {
        id: `run-${Date.now()}`,
        timestamp: nowStamp(),
        recipeName: draftRecipe.name,
        durationSec: Math.max(snap.elapsedSec, 1),
        degasSummary: degasText,
        peakTempC: snap.peakTempC,
        status: snap.state === 'COMPLETE' ? 'COMPLETED' : 'FAULT',
        faultCode: snap.fault,
        fluidNote: fluidNote || draftRecipe.recommendedFluid,
      };
      setLogs((prev) => {
        const updated = [entry, ...prev];
        saveLogs(updated);
        return updated;
      });
    }
  }, [snap.state, snap.elapsedSec, snap.peakTempC, snap.fault, draftRecipe, fluidNote]);

  const handleStartOrPause = () => {
    if (snap.state === 'FAULT_LOCKOUT') return;
    if (snap.state === 'RUNNING') {
      setSnap((prev) => ({
        ...prev,
        state: 'PAUSED',
        ssrUltrasonicOn: false,
        ssrHeaterOn: false,
      }));
      return;
    }
    if (snap.state === 'PAUSED') {
      setSnap((prev) => ({ ...prev, state: 'RUNNING' }));
      return;
    }
    // Start fresh run
    const errs = validateRecipe(draftRecipe);
    if (errs.length > 0) {
      setFormMsg(errs.join('；'));
      return;
    }
    setFormMsg('');
    loggedRunRef.current = false;
    setSnap((prev) => {
      if (!prev.liquidPresent) {
        return {
          ...prev,
          state: 'FAULT_LOCKOUT',
          fault: 'DRY_RUN_FLOAT',
          ssrUltrasonicOn: false,
          ssrHeaterOn: false,
        };
      }
      return {
        ...createInitialSnapshot(draftRecipe),
        liquidPresent: prev.liquidPresent,
        state: 'RUNNING',
      };
    });
  };

  const handleStop = () => {
    loggedRunRef.current = false;
    setSnap(createInitialSnapshot(draftRecipe));
  };

  const handleSaveCustom = () => {
    const label = newName.trim() || `${draftRecipe.name} (自定义)`;
    const custom: CleaningRecipe = {
      ...draftRecipe,
      id: `custom-${Date.now()}`,
      slug: `custom-${Date.now().toString(36)}`,
      name: label,
      nameEn: label,
      category: 'custom',
      builtIn: false,
      recommendedFluid: fluidNote || draftRecipe.recommendedFluid,
    };
    const errs = validateRecipe(custom);
    if (errs.length > 0) {
      setFormMsg(errs.join('；'));
      return;
    }
    const next = [...customRecipes, custom];
    setCustomRecipes(next);
    saveCustomRecipes(next);
    setSelectedId(custom.id);
    setDraftRecipe(custom);
    setNewName('');
    setFormMsg(`已保存自定义配方「${custom.name}」，可导出同步至 ESP32-C3 固件。`);
  };

  const handleDeleteCustom = (id: string) => {
    if (snap.state === 'RUNNING') return;
    const next = customRecipes.filter((c) => c.id !== id);
    setCustomRecipes(next);
    saveCustomRecipes(next);
    if (selectedId === id) {
      handleSelectRecipe(BUILTIN_RECIPES[0]);
    }
  };

  const handleExportFirmwareJson = () => {
    setExportPreview(exportFirmwareRecipePayload(allRecipes));
  };

  const handleToggleDryRun = () => {
    setSnap((prev) => {
      const nextLiquid = !prev.liquidPresent;
      if (!nextLiquid) {
        return {
          ...prev,
          liquidPresent: false,
          state: 'FAULT_LOCKOUT',
          fault: 'DRY_RUN_FLOAT',
          ssrUltrasonicOn: false,
          ssrHeaterOn: false,
          heaterDutyPct: 0,
        };
      }
      return { ...prev, liquidPresent: true };
    });
  };

  const handleInjectOverTemp = () => {
    setSnap((prev) => ({
      ...prev,
      tankTempC: 61.5,
      peakTempC: Math.max(prev.peakTempC, 61.5),
      state: 'FAULT_LOCKOUT',
      fault: 'OVER_TEMP_60C',
      ssrUltrasonicOn: false,
      ssrHeaterOn: false,
      heaterDutyPct: 0,
    }));
  };

  const handleCoolDownTank = () => {
    setSnap((prev) => ({ ...prev, tankTempC: 42.0 }));
  };

  const handleResetInterlock = () => {
    setSnap((prev) => {
      if (!canResetFault(prev)) return prev;
      loggedRunRef.current = false;
      return {
        ...createInitialSnapshot(draftRecipe),
        tankTempC: prev.tankTempC,
        liquidPresent: prev.liquidPresent,
      };
    });
  };

  const isRunning = snap.state === 'RUNNING';

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-block">
          <div className="brand-badge">MIT OPEN HARDWARE · #79</div>
          <div>
            <h1>CleanTimer Ultra</h1>
            <p>智能除气定时超声波清洗机控制面板 · 工艺配方管理台与实时仿真器</p>
          </div>
        </div>
        <div className="topbar-specs">
          <span>ESP32-C3 + 1.3&quot; OLED</span>
          <span>96×48mm SELV 5V</span>
          <span>3750Vrms 双光耦隔离</span>
          <span className="spec-accent">60°C / 干烧硬互锁</span>
        </div>
      </header>

      <main className="workspace-grid">
        {/* Left column: 5 Built-in & Custom Recipes */}
        <aside className="sidebar">
          <div className="card">
            <div className="card-header">
              <div>
                <h3>专业清洗工艺库 · Recipe Library</h3>
                <p className="card-sub">内置 5 套创客/工业工艺 + 自定义配方</p>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                data-testid="btn-export-json"
                onClick={handleExportFirmwareJson}
              >
                导出固件 JSON
              </button>
            </div>

            <div className="recipe-list" data-testid="recipe-list">
              {allRecipes.map((r) => {
                const active = r.id === selectedId;
                return (
                  <div
                    key={r.id}
                    role="button"
                    tabIndex={0}
                    data-testid={`recipe-card-${r.slug}`}
                    className={`recipe-item ${active ? 'recipe-active' : ''}`}
                    onClick={() => handleSelectRecipe(r)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') handleSelectRecipe(r);
                    }}
                  >
                    <div className="recipe-top">
                      <strong>{r.name}</strong>
                      <span className="mono">{Math.round(r.durationSec / 60)}m</span>
                    </div>
                    <div className="recipe-meta">
                      <span>
                        {r.degasMode === 'none'
                          ? '连续温和'
                          : `除气 ${r.degasOnSec}s/${r.degasOffSec}s (${computeDegasDutyPct(r)}%)`}
                      </span>
                      <span>{r.heaterEnabled ? `${r.targetTempC}°C 恒温` : '常温无加热'}</span>
                    </div>
                    {!r.builtIn && (
                      <button
                        type="button"
                        className="btn-del"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteCustom(r.id);
                        }}
                      >
                        删除
                      </button>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="custom-save-box">
              <h4>另存为自定义配方 · Save Custom Preset</h4>
              <input
                type="text"
                aria-label="自定义配方名称"
                data-testid="input-custom-name"
                placeholder="例如：3D 打印 SLA 水洗精洗 7min"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
              />
              <input
                type="text"
                aria-label="清洗液备注"
                placeholder="清洗液说明（记录至槽体台账）"
                value={fluidNote}
                onChange={(e) => setFluidNote(e.target.value)}
              />
              <button
                type="button"
                className="btn btn-primary"
                data-testid="btn-save-custom"
                disabled={isRunning}
                onClick={handleSaveCustom}
              >
                保存当前参数为新配方
              </button>
              {formMsg && <p className="form-msg" data-testid="form-msg">{formMsg}</p>}
            </div>
          </div>

          {exportPreview && (
            <div className="card" data-testid="json-export-box">
              <div className="card-header">
                <h3>ESP32-C3 USB-Serial 配方包</h3>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => setExportPreview('')}
                >
                  关闭
                </button>
              </div>
              <pre className="json-pre">{exportPreview}</pre>
            </div>
          )}
        </aside>

        {/* Right column: Live Console, OLED, Configurator, Telemetry, Interlock, Logbook */}
        <section className="main-col">
          {/* Live Control & OLED Banner */}
          <div className="card console-card">
            <div className="console-left">
              <div className="recipe-banner">
                <span className="pill-cat">{draftRecipe.builtIn ? 'BUILTIN' : 'CUSTOM'}</span>
                <h2>{draftRecipe.name}</h2>
                <p>{draftRecipe.notes}</p>
              </div>

              <div className="kpi-strip">
                <div className="kpi-tile">
                  <span>倒计时</span>
                  <strong className="mono">{formatMmSs(snap.remainingSec)}</strong>
                </div>
                <div className="kpi-tile">
                  <span>实时水温</span>
                  <strong className="mono">{snap.tankTempC.toFixed(1)}°C</strong>
                </div>
                <div className="kpi-tile">
                  <span>除气占空比</span>
                  <strong className="mono">{computeDegasDutyPct(draftRecipe, snap.elapsedSec)}%</strong>
                </div>
                <div className="kpi-tile">
                  <span>PID 加热输出</span>
                  <strong className="mono">{snap.heaterDutyPct.toFixed(0)}%</strong>
                </div>
              </div>

              <div className="transport-bar">
                <button
                  type="button"
                  className="btn btn-primary btn-lg"
                  data-testid="btn-start-pause"
                  disabled={snap.state === 'FAULT_LOCKOUT'}
                  onClick={handleStartOrPause}
                >
                  {snap.state === 'RUNNING'
                    ? '暂停清洗 (Pause)'
                    : snap.state === 'PAUSED'
                      ? '继续清洗 (Resume)'
                      : '启动模拟清洗 (Start)'}
                </button>

                <button
                  type="button"
                  className="btn btn-secondary btn-lg"
                  data-testid="btn-stop"
                  onClick={handleStop}
                >
                  重置 / 停止 (Stop)
                </button>

                <div className="speed-group">
                  <span>仿真倍速</span>
                  {([1, 10, 30] as const).map((sp) => (
                    <button
                      key={sp}
                      type="button"
                      className={`speed-btn ${simSpeed === sp ? 'speed-active' : ''}`}
                      onClick={() => setSimSpeed(sp)}
                    >
                      {sp}×
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="console-right">
              <OledMirror recipe={draftRecipe} snap={snap} />
            </div>
          </div>

          <DegasConfigurator
            recipe={draftRecipe}
            disabled={isRunning}
            onChange={(updated) => {
              const clamped = {
                ...updated,
                targetTempC: Math.min(updated.targetTempC, MAX_SAFE_SETPOINT_C),
              };
              setDraftRecipe(clamped);
              if (snap.state === 'IDLE' || snap.state === 'COMPLETE') {
                setSnap(createInitialSnapshot(clamped));
              }
            }}
          />

          <TelemetryChart
            history={snap.history}
            targetTempC={draftRecipe.targetTempC}
            heaterEnabled={draftRecipe.heaterEnabled}
          />

          <SafetyPanel
            snap={snap}
            onToggleDryRun={handleToggleDryRun}
            onInjectOverTemp={handleInjectOverTemp}
            onCoolDownTank={handleCoolDownTank}
            onResetInterlock={handleResetInterlock}
          />

          <CleaningLogTable logs={logs} />
        </section>
      </main>
    </div>
  );
};
