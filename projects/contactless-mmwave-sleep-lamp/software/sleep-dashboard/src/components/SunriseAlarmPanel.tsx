import { useEffect, useState } from "react";
import type { DeviceConfig, Lang } from "../types";

interface SunriseAlarmPanelProps {
  config: DeviceConfig;
  lang: Lang;
  onSave: (next: DeviceConfig) => Promise<void>;
}

export function SunriseAlarmPanel({ config, lang, onSave }: SunriseAlarmPanelProps) {
  const [draft, setDraft] = useState<DeviceConfig>(config);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState<string>("");

  useEffect(() => {
    setDraft(config);
  }, [config]);

  const applyBreathPreset = (i: number, h: number, e: number) => {
    setDraft((prev) => ({
      ...prev,
      breathing: { ...prev.breathing, inhale_sec: i, hold_sec: h, exhale_sec: e }
    }));
  };

  const handleSubmit = async (ev: React.FormEvent) => {
    ev.preventDefault();
    setSaving(true);
    setSavedNotice("");
    try {
      await onSave(draft);
      setSavedNotice(
        lang === "zh"
          ? "已写入本地配置（日出闹钟、呼吸节奏与起夜灵敏度已生效）"
          : "Saved locally (sunrise alarm, breathing cadence & nightlight updated)"
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="panel" aria-label={lang === "zh" ? "日出闹钟与助眠策略配置" : "Sunrise Alarm & Sleep Automation"}>
      <div className="panel-head">
        <div>
          <h2 className="panel-title">
            {lang === "zh" ? "日出闹钟与呼吸助眠配置" : "Sunrise Alarm & Breathing Cadence"}
          </h2>
          <p className="panel-subtitle">
            {lang === "zh"
              ? "全部规则保存在本机 ESP32 NVS 闪存，断网同样准时触发"
              : "Stored in local ESP32 NVS flash — works 100% offline"}
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        {/* Sunrise Alarm Section */}
        <div className="form-section">
          <div className="form-section-title">
            <span>{lang === "zh" ? "清晨渐变日出闹钟" : "Gradual Sunrise Alarm"}</span>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.78rem", fontWeight: 500 }}>
              <input
                type="checkbox"
                checked={draft.sunrise.enabled}
                onChange={(e) =>
                  setDraft((p) => ({ ...p, sunrise: { ...p.sunrise, enabled: e.target.checked } }))
                }
              />
              {lang === "zh" ? "启用" : "Enabled"}
            </label>
          </div>

          <div className="form-row-grid">
            <label className="field">
              <span>{lang === "zh" ? "目标唤醒时间" : "Wake Time"}</span>
              <input
                type="time"
                data-testid="sunrise-time-input"
                value={draft.sunrise.wake_time}
                onChange={(e) =>
                  setDraft((p) => ({ ...p, sunrise: { ...p.sunrise, wake_time: e.target.value } }))
                }
              />
            </label>
            <label className="field">
              <span>{lang === "zh" ? "渐变时长 (分钟)" : "Ramp Duration (min)"}</span>
              <input
                type="number"
                data-testid="sunrise-ramp-input"
                min={15}
                max={45}
                step={5}
                value={draft.sunrise.ramp_minutes}
                onChange={(e) =>
                  setDraft((p) => ({
                    ...p,
                    sunrise: { ...p.sunrise, ramp_minutes: Number(e.target.value) }
                  }))
                }
              />
            </label>
          </div>

          <div className="sunrise-bar" aria-hidden="true" />
          <div className="sunrise-labels">
            <span>T−{draft.sunrise.ramp_minutes}m · 1800K</span>
            <span>2700K</span>
            <span>{draft.sunrise.wake_time} · 4000K ({draft.sunrise.peak_brightness}%)</span>
          </div>
        </div>

        {/* Breathing Cadence Section */}
        <div className="form-section">
          <div className="form-section-title">
            <span>{lang === "zh" ? "睡前呼吸灯引导节奏" : "Sleep Breathing Cadence"}</span>
          </div>
          <div className="preset-row">
            <button type="button" className="chip-btn" onClick={() => applyBreathPreset(4, 7, 8)}>
              4-7-8 {lang === "zh" ? "经典" : "Classic"}
            </button>
            <button type="button" className="chip-btn" data-testid="preset-446" onClick={() => applyBreathPreset(4, 4, 6)}>
              4-4-6 {lang === "zh" ? "舒缓" : "Gentle"}
            </button>
            <button type="button" className="chip-btn" onClick={() => applyBreathPreset(5, 0, 5)}>
              5-5 {lang === "zh" ? "均衡" : "Coherent"}
            </button>
          </div>
          <div className="form-row-3">
            <label className="field">
              <span>{lang === "zh" ? "吸气(秒)" : "Inhale(s)"}</span>
              <input
                type="number"
                data-testid="breath-inhale-input"
                min={2}
                max={10}
                value={draft.breathing.inhale_sec}
                onChange={(e) =>
                  setDraft((p) => ({
                    ...p,
                    breathing: { ...p.breathing, inhale_sec: Number(e.target.value) }
                  }))
                }
              />
            </label>
            <label className="field">
              <span>{lang === "zh" ? "屏息(秒)" : "Hold(s)"}</span>
              <input
                type="number"
                data-testid="breath-hold-input"
                min={0}
                max={12}
                value={draft.breathing.hold_sec}
                onChange={(e) =>
                  setDraft((p) => ({
                    ...p,
                    breathing: { ...p.breathing, hold_sec: Number(e.target.value) }
                  }))
                }
              />
            </label>
            <label className="field">
              <span>{lang === "zh" ? "呼气(秒)" : "Exhale(s)"}</span>
              <input
                type="number"
                data-testid="breath-exhale-input"
                min={2}
                max={12}
                value={draft.breathing.exhale_sec}
                onChange={(e) =>
                  setDraft((p) => ({
                    ...p,
                    breathing: { ...p.breathing, exhale_sec: Number(e.target.value) }
                  }))
                }
              />
            </label>
          </div>
        </div>

        {/* Nocturnal Footlight Section */}
        <div className="form-section">
          <div className="form-section-title">
            <span>{lang === "zh" ? "起夜离床极暗脚底暖光" : "Nocturnal Bed-Exit Footlight"}</span>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.78rem", fontWeight: 500 }}>
              <input
                type="checkbox"
                checked={draft.nightlight.enabled}
                onChange={(e) =>
                  setDraft((p) => ({ ...p, nightlight: { ...p.nightlight, enabled: e.target.checked } }))
                }
              />
              {lang === "zh" ? "自动触发" : "Auto"}
            </label>
          </div>
          <div className="form-row-grid">
            <label className="field">
              <span>{lang === "zh" ? "离床确认防抖 (秒)" : "Exit Confirm (s)"}</span>
              <input
                type="number"
                min={4}
                max={25}
                value={draft.nightlight.confirm_sec}
                onChange={(e) =>
                  setDraft((p) => ({
                    ...p,
                    nightlight: { ...p.nightlight, confirm_sec: Number(e.target.value) }
                  }))
                }
              />
            </label>
            <label className="field">
              <span>{lang === "zh" ? "极暗琥珀亮度 (%)" : "Amber Level (%)"}</span>
              <input
                type="number"
                min={1}
                max={8}
                step={0.5}
                value={draft.nightlight.brightness_pct}
                onChange={(e) =>
                  setDraft((p) => ({
                    ...p,
                    nightlight: { ...p.nightlight, brightness_pct: Number(e.target.value) }
                  }))
                }
              />
            </label>
          </div>
        </div>

        <button type="submit" className="primary-btn" data-testid="save-config-btn" disabled={saving}>
          {saving
            ? lang === "zh"
              ? "正在写入本地配置..."
              : "Saving..."
            : lang === "zh"
              ? "保存本地配置"
              : "Save Local Settings"}
        </button>

        {savedNotice && (
          <div className="save-banner" data-testid="save-notice" role="status">
            {savedNotice}
          </div>
        )}
      </form>
    </section>
  );
}
