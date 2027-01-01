import React from "react";
import {
  GimbalTelemetry,
  MotionProfile,
  PidParams,
  PresetSlot,
  TUNING_PROFILES,
} from "../core/gimbalEngine";
import { Lang, STRINGS } from "../core/i18n";

interface Props {
  lang: Lang;
  telemetry: GimbalTelemetry;
  presets: [PresetSlot, PresetSlot, PresetSlot];
  pid: PidParams;
  profile: MotionProfile;
  autoTrack: boolean;
  onToggleAutoTrack: () => void;
  onRecallPreset: (slot: 1 | 2 | 3) => void;
  onSavePreset: (slot: 1 | 2 | 3) => void;
  onTogglePrivacy: () => void;
  onHardwareButtonClick: () => void;
  onUpdatePid: (next: PidParams) => void;
  onUpdateProfile: (next: MotionProfile) => void;
  onApplyTuningPreset: (key: keyof typeof TUNING_PROFILES) => void;
}

export const ControlPanel: React.FC<Props> = ({
  lang,
  telemetry,
  presets,
  pid,
  profile,
  autoTrack,
  onToggleAutoTrack,
  onRecallPreset,
  onSavePreset,
  onTogglePrivacy,
  onHardwareButtonClick,
  onUpdatePid,
  onUpdateProfile,
  onApplyTuningPreset,
}) => {
  const t = STRINGS[lang];
  const inPrivacy =
    telemetry.state === "PRIVACY_PARKING" || telemetry.state === "PRIVACY_PARKED";

  const presetNames: Record<1 | 2 | 3, string> = {
    1: t.preset1,
    2: t.preset2,
    3: t.preset3,
  };

  return (
    <div className="control-stack">
      {/* Tracking & Presets */}
      <div className="card">
        <div className="card-head">
          <h3>{t.presetsTitle}</h3>
          <button
            type="button"
            className={`btn btn-sm ${autoTrack ? "btn-emerald" : "btn-ghost"}`}
            data-testid="toggle-autotrack"
            onClick={onToggleAutoTrack}
          >
            {autoTrack ? t.trackingOn : t.trackingPaused}
          </button>
        </div>

        <div className="preset-list">
          {presets.map((p) => (
            <div key={p.slot} className="preset-row">
              <button
                type="button"
                className={`btn preset-btn ${telemetry.activePreset === p.slot ? "btn-active" : ""}`}
                data-testid={`preset-${p.slot}`}
                onClick={() => onRecallPreset(p.slot)}
              >
                <span className="preset-idx">{p.slot}</span>
                <span className="preset-name">{presetNames[p.slot]}</span>
                <span className="preset-angles mono">
                  {p.pan >= 0 ? "+" : ""}
                  {p.pan}°, {p.tilt >= 0 ? "+" : ""}
                  {p.tilt}°
                </span>
              </button>
              <button
                type="button"
                className="btn btn-xs btn-ghost"
                data-testid={`save-preset-${p.slot}`}
                onClick={() => onSavePreset(p.slot)}
                title={t.saveCurrent}
              >
                {t.saveCurrent}
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Physical Privacy Bow-Down Mode + SW1 Hardware Button Simulator */}
      <div className={`card ${inPrivacy ? "card-privacy-active" : ""}`}>
        <div className="card-head">
          <h3>{t.privacyTitle}</h3>
          <span className="mono badge-copper">-90°</span>
        </div>
        <div className="privacy-actions">
          <button
            type="button"
            className={`btn btn-full ${inPrivacy ? "btn-emerald" : "btn-copper"}`}
            data-testid="privacy-toggle"
            onClick={onTogglePrivacy}
          >
            {inPrivacy ? t.privacyExit : t.privacyEnter}
          </button>
          <button
            type="button"
            className="btn btn-full btn-ghost hw-btn"
            data-testid="hw-button-sw1"
            onClick={onHardwareButtonClick}
          >
            <span>{t.hwBtnLabel}</span>
            <small>{t.hwBtnHint}</small>
          </button>
        </div>
      </div>

      {/* PID & S-Curve Tuner */}
      <div className="card">
        <div className="card-head">
          <h3>{t.tunerTitle}</h3>
        </div>
        <div className="tuning-pills">
          <button
            type="button"
            className="btn btn-xs btn-ghost"
            onClick={() => onApplyTuningPreset("cinema")}
          >
            {t.profileCinema}
          </button>
          <button
            type="button"
            className="btn btn-xs btn-ghost"
            onClick={() => onApplyTuningPreset("responsive")}
          >
            {t.profileResponsive}
          </button>
          <button
            type="button"
            className="btn btn-xs btn-ghost"
            onClick={() => onApplyTuningPreset("lock")}
          >
            {t.profileLock}
          </button>
        </div>

        <div className="slider-grid">
          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.kp}</span>
              <strong className="mono" data-testid="val-kp">{pid.kp.toFixed(2)}</strong>
            </div>
            <input
              type="range"
              min="0.3"
              max="3.0"
              step="0.05"
              value={pid.kp}
              data-testid="slider-kp"
              onChange={(e) => onUpdatePid({ ...pid, kp: Number(e.target.value) })}
            />
          </label>

          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.ki}</span>
              <strong className="mono">{pid.ki.toFixed(2)}</strong>
            </div>
            <input
              type="range"
              min="0"
              max="0.5"
              step="0.01"
              value={pid.ki}
              onChange={(e) => onUpdatePid({ ...pid, ki: Number(e.target.value) })}
            />
          </label>

          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.kd}</span>
              <strong className="mono">{pid.kd.toFixed(2)}</strong>
            </div>
            <input
              type="range"
              min="0"
              max="0.4"
              step="0.01"
              value={pid.kd}
              onChange={(e) => onUpdatePid({ ...pid, kd: Number(e.target.value) })}
            />
          </label>

          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.deadzone}</span>
              <strong className="mono" data-testid="val-deadzone">
                {(pid.deadzone * 100).toFixed(1)}%
              </strong>
            </div>
            <input
              type="range"
              min="0"
              max="0.18"
              step="0.005"
              value={pid.deadzone}
              data-testid="slider-deadzone"
              onChange={(e) => onUpdatePid({ ...pid, deadzone: Number(e.target.value) })}
            />
          </label>

          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.maxVel}</span>
              <strong className="mono">{profile.maxVel}</strong>
            </div>
            <input
              type="range"
              min="30"
              max="180"
              step="5"
              value={profile.maxVel}
              onChange={(e) =>
                onUpdateProfile({ ...profile, maxVel: Number(e.target.value) })
              }
            />
          </label>

          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.maxAccel}</span>
              <strong className="mono">{profile.maxAccel}</strong>
            </div>
            <input
              type="range"
              min="60"
              max="500"
              step="10"
              value={profile.maxAccel}
              onChange={(e) =>
                onUpdateProfile({ ...profile, maxAccel: Number(e.target.value) })
              }
            />
          </label>

          <label className="slider-row">
            <div className="slider-meta">
              <span>{t.maxJerk}</span>
              <strong className="mono">{profile.maxJerk}</strong>
            </div>
            <input
              type="range"
              min="200"
              max="2000"
              step="50"
              value={profile.maxJerk}
              onChange={(e) =>
                onUpdateProfile({ ...profile, maxJerk: Number(e.target.value) })
              }
            />
          </label>
        </div>
      </div>
    </div>
  );
};
