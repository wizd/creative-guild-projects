import React, { useMemo, useState } from 'react';
import {
  defaultCarrierHz,
  encodeProtocolPulses,
  evaluateClimateLinkage,
  formatIrHex,
  moveButtonToCell,
  type ClimateRule,
  type IrCommandSpec,
  type IrProtocol,
  type RemoteButton,
  type RemotePanel,
  type SceneMacro,
  type TelemetryEvent,
} from './core/irEngine';
import { INITIAL_MACROS, INITIAL_PANELS, PALETTE_ITEMS, type PaletteItem } from './core/templates';
import { generateHomeAssistantYaml } from './core/haExport';
import { DomeVisualizer } from './components/DomeVisualizer';
import { WaveformView } from './components/WaveformView';
import { LearnModal } from './components/LearnModal';
import { ThumbnailCard } from './components/ThumbnailCard';

const GRID_COLS = 4;
const GRID_ROWS = 5;

function nowTimeStr(): string {
  return new Date().toTimeString().slice(0, 8);
}

export const App: React.FC = () => {
  const isThumbnailMode =
    typeof window !== 'undefined' &&
    new URLSearchParams(window.location.search).get('view') === 'thumbnail';

  if (isThumbnailMode) {
    return <ThumbnailCard />;
  }

  return <StudioWorkspace />;
};

const StudioWorkspace: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'builder' | 'automation' | 'export'>('builder');
  const [hubMode, setHubMode] = useState<'simulator' | 'live'>('simulator');
  const [hubUrl, setHubUrl] = useState('http://ir-blaster-hub.local');

  const [panels, setPanels] = useState<RemotePanel[]>(INITIAL_PANELS);
  const [activePanelId, setActivePanelId] = useState<string>(INITIAL_PANELS[0].id);
  const [selectedBtnId, setSelectedBtnId] = useState<string>(INITIAL_PANELS[0].buttons[0].id);

  const [macros] = useState<SceneMacro[]>(INITIAL_MACROS);
  const [runningMacroId, setRunningMacroId] = useState<string | null>(null);
  const [activeMacroStepIdx, setActiveMacroStepIdx] = useState<number>(-1);

  const [tempC, setTempC] = useState<number>(25.4);
  const [humidityRh, setHumidityRh] = useState<number>(52);
  const [climateRule, setClimateRule] = useState<ClimateRule>({
    enabled: true,
    coolOnTempC: 27.5,
    coolOffTempC: 24.0,
    targetTempC: 25,
    acCooling: false,
  });

  const [pulseSeq, setPulseSeq] = useState<number>(0);
  const [learningOpen, setLearningOpen] = useState<boolean>(false);
  const [dragHoverCell, setDragHoverCell] = useState<string | null>(null);
  const [dragPayload, setDragPayload] = useState<
    { kind: 'button'; id: string } | { kind: 'palette'; item: PaletteItem } | null
  >(null);

  const initialBtn = INITIAL_PANELS[0].buttons[0];
  const [events, setEvents] = useState<TelemetryEvent[]>([
    {
      id: 'init-1',
      timestamp: '12:00:00',
      direction: 'TX',
      label: `${INITIAL_PANELS[0].name} · ${initialBtn.label}`,
      protocol: initialBtn.ir.protocol,
      carrierHz: initialBtn.ir.carrierHz,
      hexSummary: formatIrHex(initialBtn.ir),
      pulses: encodeProtocolPulses(initialBtn.ir),
    },
  ]);

  const activePanel = useMemo(
    () => panels.find((p) => p.id === activePanelId) ?? panels[0],
    [panels, activePanelId]
  );

  const selectedButton = useMemo(
    () => activePanel.buttons.find((b) => b.id === selectedBtnId) ?? activePanel.buttons[0] ?? null,
    [activePanel, selectedBtnId]
  );

  const latestEvent = events[0];

  const pushTelemetry = (
    direction: TelemetryEvent['direction'],
    label: string,
    ir: IrCommandSpec
  ) => {
    const pulses = encodeProtocolPulses(ir);
    const ev: TelemetryEvent = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      timestamp: nowTimeStr(),
      direction,
      label,
      protocol: ir.protocol,
      carrierHz: ir.carrierHz,
      hexSummary: formatIrHex(ir),
      pulses,
    };
    setEvents((prev) => [ev, ...prev].slice(0, 14));
    if (direction !== 'RX') {
      setPulseSeq((n) => n + 1);
    }
  };

  const transmitIr = async (
    label: string,
    ir: IrCommandSpec,
    direction: TelemetryEvent['direction'] = 'TX'
  ) => {
    pushTelemetry(direction, label, ir);
    if (hubMode === 'live') {
      try {
        await fetch(`${hubUrl.replace(/\/$/, '')}/api/v1/ir/send`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            protocol: ir.protocol,
            address: ir.address,
            command: ir.command,
            bits: ir.bits ?? 32,
            raw_compact: ir.rawCompact ?? '',
          }),
        });
      } catch {
        // Offline / unreachable live device gracefully logged without crashing studio UI
      }
    }
  };

  const updateSelectedButton = (updater: (btn: RemoteButton) => RemoteButton) => {
    if (!selectedButton) return;
    setPanels((prev) =>
      prev.map((panel) =>
        panel.id !== activePanel.id
          ? panel
          : {
              ...panel,
              buttons: panel.buttons.map((b) => (b.id === selectedButton.id ? updater(b) : b)),
            }
      )
    );
  };

  const deleteSelectedButton = () => {
    if (!selectedButton) return;
    setPanels((prev) =>
      prev.map((panel) =>
        panel.id !== activePanel.id
          ? panel
          : { ...panel, buttons: panel.buttons.filter((b) => b.id !== selectedButton.id) }
      )
    );
  };

  const handleDropOnCell = (col: number, row: number) => {
    setDragHoverCell(null);
    if (!dragPayload) return;

    if (dragPayload.kind === 'button') {
      setPanels((prev) =>
        prev.map((panel) =>
          panel.id !== activePanel.id
            ? panel
            : { ...panel, buttons: moveButtonToCell(panel.buttons, dragPayload.id, col, row) }
        )
      );
      setSelectedBtnId(dragPayload.id);
    } else {
      const newId = `btn-${Date.now().toString(36)}`;
      const item = dragPayload.item;
      const newBtn: RemoteButton = {
        id: newId,
        label: item.label,
        icon: item.icon,
        col,
        row,
        accent: item.accent,
        ir: { ...item.defaultIr },
      };
      setPanels((prev) =>
        prev.map((panel) => {
          if (panel.id !== activePanel.id) return panel;
          const filtered = panel.buttons.filter((b) => !(b.col === col && b.row === row));
          return { ...panel, buttons: [...filtered, newBtn] };
        })
      );
      setSelectedBtnId(newId);
    }
    setDragPayload(null);
  };

  const quickAddPaletteItem = (item: PaletteItem) => {
    const occupied = new Set(activePanel.buttons.map((b) => `${b.col},${b.row}`));
    for (let r = 0; r < GRID_ROWS; r++) {
      for (let c = 0; c < GRID_COLS; c++) {
        if (!occupied.has(`${c},${r}`)) {
          const newId = `btn-${Date.now().toString(36)}`;
          const newBtn: RemoteButton = {
            id: newId,
            label: item.label,
            icon: item.icon,
            col: c,
            row: r,
            accent: item.accent,
            ir: { ...item.defaultIr },
          };
          setPanels((prev) =>
            prev.map((panel) =>
              panel.id !== activePanel.id
                ? panel
                : { ...panel, buttons: [...panel.buttons, newBtn] }
            )
          );
          setSelectedBtnId(newId);
          return;
        }
      }
    }
  };

  const handleTempChange = (nextTemp: number) => {
    setTempC(nextTemp);
    const res = evaluateClimateLinkage(climateRule, nextTemp);
    if (res.action !== 'NONE') {
      setClimateRule((prev) => ({ ...prev, acCooling: res.nextCooling }));
      const ir: IrCommandSpec =
        res.action === 'COOL_ON'
          ? {
              protocol: 'AC_RAW',
              address: 0x20,
              command: 0x25,
              carrierHz: 38000,
              rawCompact: 'RAW:38000:340,170;45,130*5;45,45*6;45,130*4;45,2000',
            }
          : {
              protocol: 'AC_RAW',
              address: 0x20,
              command: 0x00,
              carrierHz: 38000,
              rawCompact: 'RAW:38000:340,170;45,45*8;45,130*4;45,45*4;45,2000',
            };
      transmitIr(
        res.action === 'COOL_ON'
          ? `SHT40 温控自动联动：${nextTemp.toFixed(1)}°C ≥ ${climateRule.coolOnTempC}°C → 开启空调制冷 ${climateRule.targetTempC}°C`
          : `SHT40 温控自动联动：${nextTemp.toFixed(1)}°C ≤ ${climateRule.coolOffTempC}°C → 自动关闭空调`,
        ir,
        'AUTO'
      );
    }
  };

  const runSceneMacro = async (macro: SceneMacro) => {
    if (runningMacroId) return;
    setRunningMacroId(macro.id);
    for (let i = 0; i < macro.steps.length; i++) {
      const step = macro.steps[i];
      setActiveMacroStepIdx(i);
      await transmitIr(`[宏 ${macro.name}] ${step.label}`, step.ir, 'MACRO');
      if (step.delayAfterMs > 0) {
        await new Promise((r) => setTimeout(r, step.delayAfterMs));
      }
    }
    setActiveMacroStepIdx(-1);
    setRunningMacroId(null);
  };

  const haYaml = useMemo(
    () => generateHomeAssistantYaml('livingroom01', panels, macros),
    [panels, macros]
  );

  return (
    <div className="studio-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">360°</div>
          <div>
            <h1>IR-Blaster Hub 360 Studio</h1>
            <p>开源本地化全向智能红外遥控面板生成器 · ESP32-C3 + RMT + SHT40</p>
          </div>
        </div>

        <nav className="tabs" aria-label="Workspace Tabs">
          <button
            type="button"
            className={`tab-btn ${activeTab === 'builder' ? 'active' : ''}`}
            onClick={() => setActiveTab('builder')}
            data-testid="tab-builder"
          >
            遥控面板设计器
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === 'automation' ? 'active' : ''}`}
            onClick={() => setActiveTab('automation')}
            data-testid="tab-automation"
          >
            场景宏 &amp; SHT40 温控
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === 'export' ? 'active' : ''}`}
            onClick={() => setActiveTab('export')}
            data-testid="tab-export"
          >
            Home Assistant 导出
          </button>
        </nav>

        <div className="mode-switch">
          <button
            type="button"
            className={`mode-pill ${hubMode === 'simulator' ? 'active' : ''}`}
            onClick={() => setHubMode('simulator')}
            data-testid="mode-simulator"
          >
            ● 离线模拟中枢
          </button>
          <button
            type="button"
            className={`mode-pill ${hubMode === 'live' ? 'active' : ''}`}
            onClick={() => setHubMode('live')}
          >
            LAN 实机 REST
          </button>
        </div>
      </header>

      <main className="workspace-grid">
        {/* Left Column: Hardware Twin & Live Telemetry */}
        <section className="left-col">
          <DomeVisualizer
            pulseSeq={pulseSeq}
            learning={learningOpen}
            temperatureC={tempC}
            humidityRh={humidityRh}
            acCooling={climateRule.acCooling}
            lastProtocol={latestEvent ? latestEvent.protocol : 'NEC'}
          />

          <div className="card climate-quick-card">
            <div className="card-head">
              <span className="eyebrow">SHT40 THERMAL SIMULATOR</span>
              <span className="chip chip-cyan">I2C 0x44</span>
            </div>
            <label className="slider-row">
              <span>模拟室内温度：{tempC.toFixed(1)}°C</span>
              <input
                type="range"
                min={18}
                max={33}
                step={0.5}
                value={tempC}
                data-testid="temp-slider"
                onChange={(e) => handleTempChange(Number(e.target.value))}
              />
            </label>
            <label className="slider-row">
              <span>模拟室内湿度：{humidityRh}% RH</span>
              <input
                type="range"
                min={25}
                max={85}
                step={1}
                value={humidityRh}
                onChange={(e) => setHumidityRh(Number(e.target.value))}
              />
            </label>
            <p className="small-note">
              高于 {climateRule.coolOnTempC}°C 自动发射制冷 {climateRule.targetTempC}°C 红外码；低于 {climateRule.coolOffTempC}°C 自动关机。
            </p>
          </div>
        </section>

        {/* Center + Right Area */}
        <section className="main-col">
          {activeTab === 'builder' && (
            <div className="builder-layout">
              {/* Remote selector + palette */}
              <div className="card palette-card">
                <div className="card-head">
                  <span className="eyebrow">DEVICE PANELS</span>
                  <h3>选择遥控设备</h3>
                </div>
                <div className="panel-switcher">
                  {panels.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className={`panel-item ${p.id === activePanel.id ? 'active' : ''}`}
                      data-testid={`panel-tab-${p.id}`}
                      onClick={() => {
                        setActivePanelId(p.id);
                        if (p.buttons[0]) setSelectedBtnId(p.buttons[0].id);
                      }}
                    >
                      <strong>{p.name}</strong>
                      <span>{p.buttons.length} 个按键</span>
                    </button>
                  ))}
                </div>

                <div className="divider" />
                <div className="card-head">
                  <span className="eyebrow">DRAG &amp; DROP WIDGETS</span>
                  <h3>拖拽组件到画布</h3>
                </div>
                <div className="palette-grid">
                  {PALETTE_ITEMS.map((item) => (
                    <div
                      key={item.key}
                      draggable
                      className={`palette-tile accent-${item.accent}`}
                      data-testid={`palette-${item.key}`}
                      onDragStart={() => setDragPayload({ kind: 'palette', item })}
                      onClick={() => quickAddPaletteItem(item)}
                      title="拖拽到网格或点击快速添加"
                    >
                      <span className="tile-icon">{item.icon}</span>
                      <span>{item.label}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Virtual Remote Canvas */}
              <div className="card canvas-card">
                <div className="canvas-header">
                  <div>
                    <span className="eyebrow">{activePanel.room}</span>
                    <h2>{activePanel.name}</h2>
                  </div>
                  <button
                    type="button"
                    className="btn-accent"
                    data-testid="open-learn-modal-btn"
                    disabled={!selectedButton}
                    onClick={() => setLearningOpen(true)}
                  >
                    📡 一键录码学习
                  </button>
                </div>

                <div className="remote-bezel" data-testid="remote-canvas">
                  <div className="remote-emitter-dot" />
                  <div className="remote-grid">
                    {Array.from({ length: GRID_ROWS }).map((_, r) =>
                      Array.from({ length: GRID_COLS }).map((__, c) => {
                        const cellKey = `${c}-${r}`;
                        const btn = activePanel.buttons.find((b) => b.col === c && b.row === r);
                        return (
                          <div
                            key={cellKey}
                            className={`grid-cell ${dragHoverCell === cellKey ? 'drag-over' : ''}`}
                            data-testid={`cell-${c}-${r}`}
                            onDragOver={(e) => {
                              e.preventDefault();
                              setDragHoverCell(cellKey);
                            }}
                            onDragLeave={() => setDragHoverCell(null)}
                            onDrop={(e) => {
                              e.preventDefault();
                              handleDropOnCell(c, r);
                            }}
                          >
                            {btn ? (
                              <button
                                type="button"
                                draggable
                                data-testid={`remote-btn-${btn.id}`}
                                className={`remote-key accent-${btn.accent} ${
                                  selectedButton?.id === btn.id ? 'selected' : ''
                                }`}
                                onDragStart={() => setDragPayload({ kind: 'button', id: btn.id })}
                                onClick={() => {
                                  setSelectedBtnId(btn.id);
                                  transmitIr(`${activePanel.name} · ${btn.label}`, btn.ir, 'TX');
                                }}
                              >
                                <span className="key-icon">{btn.icon}</span>
                                <span className="key-label">{btn.label}</span>
                                <span className="key-proto">{btn.ir.protocol}</span>
                              </button>
                            ) : (
                              <span className="cell-hint">+</span>
                            )}
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              </div>

              {/* Inspector */}
              <div className="card inspector-card">
                <div className="card-head">
                  <span className="eyebrow">KEY INSPECTOR</span>
                  <h3>按键协议与测试发射</h3>
                </div>
                {selectedButton ? (
                  <div className="inspector-form">
                    <label>
                      按键名称
                      <input
                        type="text"
                        value={selectedButton.label}
                        data-testid="inspector-label-input"
                        onChange={(e) =>
                          updateSelectedButton((b) => ({ ...b, label: e.target.value }))
                        }
                      />
                    </label>
                    <label>
                      红外协议
                      <select
                        value={selectedButton.ir.protocol}
                        data-testid="inspector-protocol-select"
                        onChange={(e) => {
                          const proto = e.target.value as IrProtocol;
                          updateSelectedButton((b) => ({
                            ...b,
                            ir: { ...b.ir, protocol: proto, carrierHz: defaultCarrierHz(proto) },
                          }));
                        }}
                      >
                        <option value="NEC">NEC (38kHz)</option>
                        <option value="SAMSUNG32">SAMSUNG32 (38kHz)</option>
                        <option value="SONY_SIRC">SONY SIRC (40kHz)</option>
                        <option value="RC5">Philips RC5 (36kHz)</option>
                        <option value="RC6">Philips RC6 (36kHz)</option>
                        <option value="AC_RAW">AC RAW 长码 (38kHz)</option>
                      </select>
                    </label>
                    <div className="two-col">
                      <label>
                        Address (Hex)
                        <input
                          type="text"
                          value={`0x${selectedButton.ir.address.toString(16).toUpperCase().padStart(2, '0')}`}
                          onChange={(e) => {
                            const val = parseInt(e.target.value.replace(/^0x/i, ''), 16);
                            if (!Number.isNaN(val)) {
                              updateSelectedButton((b) => ({
                                ...b,
                                ir: { ...b.ir, address: val & 0xffff },
                              }));
                            }
                          }}
                        />
                      </label>
                      <label>
                        Command (Hex)
                        <input
                          type="text"
                          value={`0x${selectedButton.ir.command.toString(16).toUpperCase().padStart(2, '0')}`}
                          onChange={(e) => {
                            const val = parseInt(e.target.value.replace(/^0x/i, ''), 16);
                            if (!Number.isNaN(val)) {
                              updateSelectedButton((b) => ({
                                ...b,
                                ir: { ...b.ir, command: val & 0xff },
                              }));
                            }
                          }}
                        />
                      </label>
                    </div>
                    <div className="inspector-actions">
                      <button
                        type="button"
                        className="btn-primary"
                        data-testid="test-transmit-btn"
                        onClick={() =>
                          transmitIr(
                            `测试发射 · ${selectedButton.label}`,
                            selectedButton.ir,
                            'TX'
                          )
                        }
                      >
                        ⚡ 测试发射 360° IR
                      </button>
                      <button
                        type="button"
                        className="btn-secondary"
                        onClick={() => setLearningOpen(true)}
                      >
                        📡 录码覆盖
                      </button>
                      <button type="button" className="btn-danger" onClick={deleteSelectedButton}>
                        删除按键
                      </button>
                    </div>
                  </div>
                ) : (
                  <p className="small-note">点击画布中的任意按键进行编辑。</p>
                )}
              </div>
            </div>
          )}

          {activeTab === 'automation' && (
            <div className="automation-layout">
              <div className="card">
                <div className="card-head">
                  <span className="eyebrow">TIMED SCENE MACROS</span>
                  <h2>定时场景宏编排</h2>
                </div>
                <div className="macro-list">
                  {macros.map((m) => (
                    <div key={m.id} className="macro-card" data-testid={`macro-card-${m.id}`}>
                      <div className="macro-head">
                        <div>
                          <h3>{m.name}</h3>
                          <span className="small-note">
                            {m.scheduleEnabled ? `每日定时 ${m.scheduleTime} 自动执行` : '手动 / Home Assistant 触发'}
                          </span>
                        </div>
                        <button
                          type="button"
                          className="btn-primary"
                          data-testid={`run-macro-${m.id}`}
                          disabled={runningMacroId !== null}
                          onClick={() => runSceneMacro(m)}
                        >
                          {runningMacroId === m.id ? '执行中...' : '▶ 立即执行宏'}
                        </button>
                      </div>
                      <ol className="macro-steps">
                        {m.steps.map((s, idx) => (
                          <li
                            key={s.id}
                            className={
                              runningMacroId === m.id && activeMacroStepIdx === idx ? 'step-active' : ''
                            }
                          >
                            <strong>{s.label}</strong>
                            <span>
                              {formatIrHex(s.ir)} · 延时 {s.delayAfterMs}ms
                            </span>
                          </li>
                        ))}
                      </ol>
                    </div>
                  ))}
                </div>
              </div>

              <div className="card">
                <div className="card-head">
                  <span className="eyebrow">SHT40 HYSTERESIS ENGINE</span>
                  <h2>空调温度自动联动规则</h2>
                </div>
                <div className="inspector-form">
                  <label className="check-row">
                    <input
                      type="checkbox"
                      checked={climateRule.enabled}
                      onChange={(e) =>
                        setClimateRule((prev) => ({ ...prev, enabled: e.target.checked }))
                      }
                    />
                    启用 SHT40 温度滞回自动控制（防压缩机频繁启停）
                  </label>
                  <div className="two-col">
                    <label>
                      开启制冷阈值 (°C)
                      <input
                        type="number"
                        step={0.5}
                        value={climateRule.coolOnTempC}
                        onChange={(e) =>
                          setClimateRule((prev) => ({
                            ...prev,
                            coolOnTempC: Number(e.target.value),
                          }))
                        }
                      />
                    </label>
                    <label>
                      自动停机阈值 (°C)
                      <input
                        type="number"
                        step={0.5}
                        value={climateRule.coolOffTempC}
                        onChange={(e) =>
                          setClimateRule((prev) => ({
                            ...prev,
                            coolOffTempC: Number(e.target.value),
                          }))
                        }
                      />
                    </label>
                  </div>
                  <p className="small-note">
                    提示：拖动左侧「模拟室内温度」滑块至 ≥{climateRule.coolOnTempC}°C 或 ≤{climateRule.coolOffTempC}°C，实时观察自动红外发射与波形捕获。
                  </p>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'export' && (
            <div className="card export-card">
              <div className="card-head">
                <span className="eyebrow">LOCAL-FIRST INTEGRATION</span>
                <h2>Home Assistant MQTT 自动发现 &amp; LAN 接口</h2>
              </div>
              <label className="hub-url-row">
                实机 ESP32-C3 局域网地址
                <input
                  type="text"
                  value={hubUrl}
                  onChange={(e) => setHubUrl(e.target.value)}
                />
              </label>
              <pre className="code-block" data-testid="ha-yaml-output">
                {haYaml}
              </pre>
            </div>
          )}

          {/* Bottom Oscillogram + Live Telemetry Log */}
          <div className="telemetry-strip">
            {latestEvent && (
              <WaveformView
                pulses={latestEvent.pulses}
                carrierHz={latestEvent.carrierHz}
                label={latestEvent.label}
                hexSummary={latestEvent.hexSummary}
              />
            )}

            <div className="card log-card">
              <div className="card-head">
                <span className="eyebrow">LIVE IR BUS LOG</span>
                <span className="chip">{events.length} 条记录</span>
              </div>
              <ul className="log-list" data-testid="telemetry-log">
                {events.slice(0, 5).map((ev) => (
                  <li key={ev.id}>
                    <span className={`dir-badge dir-${ev.direction.toLowerCase()}`}>
                      {ev.direction}
                    </span>
                    <span className="log-label">{ev.label}</span>
                    <code>{ev.hexSummary}</code>
                    <time>{ev.timestamp}</time>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      </main>

      {learningOpen && selectedButton && (
        <LearnModal
          targetLabel={selectedButton.label}
          onClose={() => setLearningOpen(false)}
          onApply={(ir, capturedName) => {
            updateSelectedButton((b) => ({ ...b, ir }));
            pushTelemetry('RX', `录码绑定「${selectedButton.label}」← ${capturedName}`, ir);
            setLearningOpen(false);
          }}
        />
      )}
    </div>
  );
};
