import { useEffect, useState } from "react";
import { evaluateBreathingPhase } from "../utils/circadian";
import type { DeviceConfig, DeviceStatus, LampMode, Lang } from "../types";

interface BreathingHaloProps {
  status: DeviceStatus;
  config: DeviceConfig;
  lang: Lang;
  onModeChange: (mode: LampMode, brightness?: number, cct?: number) => void;
}

export function BreathingHalo({ status, config, lang, onModeChange }: BreathingHaloProps) {
  const [elapsedSec, setElapsedSec] = useState(0);

  useEffect(() => {
    if (status.mode !== "breathing_478") {
      setElapsedSec(0);
      return;
    }
    const start = Date.now();
    const id = window.setInterval(() => {
      setElapsedSec((Date.now() - start) / 1000);
    }, 100);
    return () => window.clearInterval(id);
  }, [status.mode, config.breathing.inhale_sec, config.breathing.hold_sec, config.breathing.exhale_sec]);

  const breath = evaluateBreathingPhase(
    config.breathing.inhale_sec,
    config.breathing.hold_sec,
    config.breathing.exhale_sec,
    elapsedSec
  );

  const isBreathing = status.mode === "breathing_478";
  const isSunrise = status.mode === "sunrise_preview";
  const isOff = status.mode === "off";
  const isNightGuard = status.mode === "night_guard";

  const orbScale = isBreathing ? 0.8 + 0.34 * breath.intensity : isOff ? 0.78 : 0.96;
  const orbBg = isOff
    ? "radial-gradient(circle, #382e26 0%, #241d17 100%)"
    : isSunrise
      ? "radial-gradient(circle, #fff0cf 0%, #e59b32 58%, #9c4a14 100%)"
      : isNightGuard
        ? "radial-gradient(circle, #7a4b14 0%, #3a2209 70%, #21150a 100%)"
        : "radial-gradient(circle, #f3b84c 0%, #c98500 58%, #6d3a08 100%)";

  const phaseText = (() => {
    if (isOff) return lang === "zh" ? "已关灯" : "Lamp Off";
    if (isNightGuard) return lang === "zh" ? "夜间值守" : "Night Guard";
    if (isSunrise) return lang === "zh" ? "日出模拟" : "Sunrise";
    if (!isBreathing) return `${status.cct_kelvin}K`;
    if (breath.phase === "inhale") return lang === "zh" ? "缓缓吸气" : "Inhale";
    if (breath.phase === "hold") return lang === "zh" ? "平稳屏息" : "Hold";
    return lang === "zh" ? "放松呼气" : "Exhale";
  })();

  const subText = isBreathing
    ? `${breath.phaseRemainingSec}s · ${config.breathing.inhale_sec}-${config.breathing.hold_sec}-${config.breathing.exhale_sec}`
    : isNightGuard
      ? lang === "zh"
        ? "离床自动亮脚底暖光"
        : "Auto footlight armed"
      : `${status.brightness_pct}%`;

  const modes: Array<{ id: LampMode; zh: string; en: string }> = [
    { id: "amber_manual", zh: "晚安琥珀光", en: "Amber Dusk" },
    { id: "breathing_478", zh: "4-7-8 呼吸助眠", en: "4-7-8 Breathing" },
    { id: "night_guard", zh: "夜间值守模式", en: "Night Guard" },
    { id: "sunrise_preview", zh: "日出渐变预览", en: "Sunrise Preview" },
    { id: "off", zh: "关闭光源", en: "Turn Off" }
  ];

  return (
    <section className="panel" aria-label={lang === "zh" ? "床头灯与呼吸引导控制" : "Bedside Lamp & Breathing Control"}>
      <div className="panel-head">
        <div>
          <h2 className="panel-title">
            {lang === "zh" ? "床头光效与呼吸引导" : "Circadian Lamp & Breathing Halo"}
          </h2>
          <p className="panel-subtitle">
            {lang === "zh"
              ? "25 kHz 无频闪恒流 PWM · 夜间通道 0% 蓝光"
              : "25 kHz flicker-free CC PWM · 0% blue in sleep modes"}
          </p>
        </div>
      </div>

      <div className="halo-stage">
        <div className="halo-orb-wrap">
          <div
            className="halo-outer-ring"
            style={{
              transform: `scale(${orbScale.toFixed(3)})`,
              boxShadow: isOff ? "none" : `0 0 ${Math.round(22 + 24 * (isBreathing ? breath.intensity : status.brightness_pct / 100))}px rgba(201,133,0,0.34)`
            }}
          />
          <div
            className="halo-core"
            data-testid="halo-phase"
            style={{
              background: orbBg,
              transform: `scale(${(0.88 + 0.16 * (isBreathing ? breath.intensity : 0.6)).toFixed(3)})`
            }}
          >
            <span className="halo-phase-label" style={{ color: isOff || isNightGuard ? "#efe5d8" : "#1a1106" }}>
              {phaseText}
            </span>
            <span className="halo-countdown" style={{ color: isOff || isNightGuard ? "#c2b3a1" : "#3a250a" }}>
              {subText}
            </span>
          </div>
        </div>
      </div>

      <div className="mode-grid">
        {modes.map((m) => (
          <button
            key={m.id}
            type="button"
            data-testid={`mode-btn-${m.id}`}
            className={`mode-btn ${status.mode === m.id ? "active" : ""}`}
            onClick={() => onModeChange(m.id)}
          >
            {lang === "zh" ? m.zh : m.en}
          </button>
        ))}
      </div>

      <div className="slider-block">
        <div className="slider-head">
          <label htmlFor="brightness-slider">{lang === "zh" ? "手动亮度 (CIE1931 伽马)" : "Brightness (CIE1931)"}</label>
          <span>{status.brightness_pct}%</span>
        </div>
        <input
          id="brightness-slider"
          type="range"
          min={3}
          max={100}
          value={status.brightness_pct}
          onChange={(e) => onModeChange("amber_manual", Number(e.target.value), status.cct_kelvin)}
        />
      </div>

      <div className="slider-block">
        <div className="slider-head">
          <label htmlFor="cct-slider">{lang === "zh" ? "色温 (1800K 琥珀 → 4000K 晨光)" : "Color Temp (1800K–4000K)"}</label>
          <span>{status.cct_kelvin} K</span>
        </div>
        <input
          id="cct-slider"
          type="range"
          min={1800}
          max={4000}
          step={50}
          value={status.cct_kelvin}
          onChange={(e) => onModeChange("amber_manual", status.brightness_pct, Number(e.target.value))}
        />
      </div>

      <div className="telemetry-strip">
        <div className="tele-cell">
          <div className="tele-label">{lang === "zh" ? "LED 功率 / 电流" : "LED Power"}</div>
          <div className="tele-val">{status.led_w.toFixed(2)}W · {status.led_ma.toFixed(0)}mA</div>
        </div>
        <div className="tele-cell">
          <div className="tele-label">{lang === "zh" ? "灯环 NTC 温度" : "Ring NTC"}</div>
          <div className="tele-val">{status.ntc_ring_c.toFixed(1)} °C</div>
        </div>
        <div className="tele-cell">
          <div className="tele-label">{lang === "zh" ? "雷达模块" : "Radar"}</div>
          <div className="tele-val">{status.radar_model}</div>
        </div>
      </div>
    </section>
  );
}
