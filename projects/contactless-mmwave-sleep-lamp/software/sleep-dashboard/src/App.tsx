import { useEffect, useState } from "react";
import {
  detectDataSource,
  loadDashboardState,
  saveDeviceConfig,
  updateLampControl,
  type DataSourceMode
} from "./api";
import { BreathingHalo } from "./components/BreathingHalo";
import { NightActivityChart } from "./components/NightActivityChart";
import { SunriseAlarmPanel } from "./components/SunriseAlarmPanel";
import { WeeklyTrendChart } from "./components/WeeklyTrendChart";
import {
  DEFAULT_CONFIG,
  DEFAULT_STATUS,
  SIMULATED_HISTORY,
  SIMULATED_LAST_NIGHT
} from "./data/mockSleepData";
import type {
  DeviceConfig,
  DeviceStatus,
  HistoryNightItem,
  LampMode,
  Lang,
  LastNightPayload
} from "./types";
import { formatDurationMinutes, formatMinuteOfDay } from "./utils/circadian";

export function App() {
  const [lang, setLang] = useState<Lang>("zh");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [source, setSource] = useState<DataSourceMode>("offline");
  const [status, setStatus] = useState<DeviceStatus>(DEFAULT_STATUS);
  const [config, setConfig] = useState<DeviceConfig>(DEFAULT_CONFIG);
  const [lastNight, setLastNight] = useState<LastNightPayload>(SIMULATED_LAST_NIGHT);
  const [history, setHistory] = useState<HistoryNightItem[]>(SIMULATED_HISTORY);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    document.body.setAttribute(
      "data-palette",
      theme === "dark"
        ? "#c98500,#199e70,#d95926,#b8629c"
        : "#c47d00,#178a62,#cf5322,#a84e8c"
    );
  }, [theme]);

  useEffect(() => {
    let active = true;
    (async () => {
      const detected = await detectDataSource();
      if (!active) return;
      setSource(detected);
      const state = await loadDashboardState(detected);
      if (!active) return;
      setStatus(state.status);
      setConfig(state.config);
      setLastNight(state.lastNight);
      setHistory(state.history);
    })();
    return () => {
      active = false;
    };
  }, []);

  const handleToggleSource = async () => {
    const next: DataSourceMode = source === "live" ? "offline" : "live";
    try {
      const state = await loadDashboardState(next);
      setSource(next);
      setStatus(state.status);
      setConfig(state.config);
      setLastNight(state.lastNight);
      setHistory(state.history);
    } catch {
      setSource("offline");
    }
  };

  const handleModeChange = async (mode: LampMode, brightness?: number, cct?: number) => {
    const nextBrightness = brightness ?? status.brightness_pct;
    const nextCct = cct ?? status.cct_kelvin;
    const updated = await updateLampControl(
      source,
      { mode, brightness_pct: nextBrightness, cct_kelvin: nextCct },
      status
    );
    setStatus(updated);
  };

  const handleSaveConfig = async (nextConfig: DeviceConfig) => {
    const saved = await saveDeviceConfig(source, nextConfig);
    setConfig(saved);
    setStatus((prev) => ({ ...prev, radar_model: saved.radar_model }));
  };

  const s = lastNight.summary;
  const calmRatio = s.in_bed_minutes > 0 ? Math.round((s.calm_sleep_minutes / s.in_bed_minutes) * 100) : 0;

  return (
    <div className="app-shell">
      <header className="top-header">
        <div className="brand-group">
          <div className="brand-mark" aria-hidden="true" />
          <div>
            <h1 className="brand-title">
              SleepHalo · {lang === "zh" ? "毫米波无接触助眠台灯" : "Contactless mmWave Sleep Lamp"}
            </h1>
            <p className="brand-sub">
              {lang === "zh"
                ? "夜间低蓝光护眼本地看板 · Creative Guild #58 · MIT Open Source"
                : "Low-Blue Local Circadian Dashboard · Creative Guild #58 · MIT Open Source"}
            </p>
          </div>
        </div>

        <div className="header-controls">
          <span className="privacy-pill" data-testid="privacy-badge">
            <span className="privacy-dot" />
            {lang === "zh"
              ? `100% 本地边缘 · ${status.privacy.cloud_uploads} 云端上传 · 无摄像头`
              : `100% Local Edge · ${status.privacy.cloud_uploads} Cloud · No Camera`}
          </span>

          <button
            type="button"
            className="chip-btn"
            data-testid="source-toggle-btn"
            onClick={handleToggleSource}
          >
            {source === "live"
              ? lang === "zh"
                ? "本地接口在线"
                : "Local API Live"
              : lang === "zh"
                ? "离线模拟预览"
                : "Offline Preview"}
          </button>

          <button
            type="button"
            className="chip-btn"
            data-testid="theme-toggle-btn"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
          >
            {theme === "dark"
              ? lang === "zh"
                ? "晨光浅色"
                : "Sunrise Light"
              : lang === "zh"
                ? "夜间护眼"
                : "Night Low-Blue"}
          </button>

          <button
            type="button"
            className="chip-btn"
            data-testid="lang-toggle-btn"
            onClick={() => setLang((l) => (l === "zh" ? "en" : "zh"))}
          >
            {lang === "zh" ? "EN" : "中文"}
          </button>
        </div>
      </header>

      {/* Top 5 KPI stat tiles */}
      <section className="kpi-grid" aria-label={lang === "zh" ? "昨夜核心睡眠指标" : "Overnight Sleep KPIs"}>
        <div className="kpi-card">
          <div className="kpi-label">
            <span className="kpi-swatch" style={{ background: "var(--series-1)" }} />
            <span>{lang === "zh" ? "在床总时长" : "Time in Bed"}</span>
          </div>
          <div className="kpi-value" data-testid="kpi-inbed">
            {formatDurationMinutes(s.in_bed_minutes, lang)}
          </div>
          <div className="kpi-sub">
            {formatMinuteOfDay(s.bedtime_min)} → {formatMinuteOfDay(s.waketime_min)}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="kpi-swatch" style={{ background: "var(--series-2)" }} />
            <span>{lang === "zh" ? "安静睡眠占比" : "Calm Sleep"}</span>
          </div>
          <div className="kpi-value">{calmRatio}%</div>
          <div className="kpi-sub">
            {formatDurationMinutes(s.calm_sleep_minutes, lang)} ({lang === "zh" ? "深睡" : "Deep"}{" "}
            {formatDurationMinutes(s.deep_calm_minutes, lang)})
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="kpi-swatch" style={{ background: "var(--series-1)" }} />
            <span>{lang === "zh" ? "入睡潜伏期" : "Sleep Latency"}</span>
          </div>
          <div className="kpi-value">{s.sleep_latency_minutes} {lang === "zh" ? "分" : "min"}</div>
          <div className="kpi-sub">
            {lang === "zh" ? "入床至连续平稳安静" : "Bedtime to calm onset"}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="kpi-swatch" style={{ background: "var(--series-3)" }} />
            <span>{lang === "zh" ? "夜间翻身次数" : "Toss & Turns"}</span>
          </div>
          <div className="kpi-value">{s.toss_count}</div>
          <div className="kpi-sub">
            {lang === "zh" ? `均值微动指数 ${s.avg_activity.toFixed(1)}` : `Mean activity ${s.avg_activity.toFixed(1)}`}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-label">
            <span className="kpi-swatch" style={{ background: "var(--series-4)" }} />
            <span>{lang === "zh" ? "起夜护眼触发" : "Nightlight Exits"}</span>
          </div>
          <div className="kpi-value">{s.nightlight_triggers}</div>
          <div className="kpi-sub">
            {lang === "zh" ? "自动亮 1800K 极暗脚底光" : "Auto 1800K ultra-dim footlight"}
          </div>
        </div>
      </section>

      <main className="main-grid">
        <div className="col-stack">
          <NightActivityChart data={lastNight} lang={lang} />
          <WeeklyTrendChart history={history} lang={lang} />
        </div>
        <div className="col-stack">
          <BreathingHalo status={status} config={config} lang={lang} onModeChange={handleModeChange} />
          <SunriseAlarmPanel config={config} lang={lang} onSave={handleSaveConfig} />
        </div>
      </main>

      <footer className="footnote">
        {lang === "zh"
          ? "注：本设备为非医疗级睡眠习惯参考与昼夜节律照明开源样机，所有雷达数据仅在本地处理与存储，不向任何外部服务器发送数据。"
          : "Note: Non-medical open-source circadian lighting & sleep-habit prototype. All mmWave data stays 100% local."}
      </footer>
    </div>
  );
}
