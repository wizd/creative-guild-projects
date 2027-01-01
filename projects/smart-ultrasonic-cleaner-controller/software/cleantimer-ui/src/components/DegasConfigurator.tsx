import React from 'react';
import {
  CleaningRecipe,
  computeDegasDutyPct,
  DegasMode,
  MAX_SAFE_SETPOINT_C,
} from '../domain/recipes';

interface Props {
  recipe: CleaningRecipe;
  disabled: boolean;
  onChange: (updated: CleaningRecipe) => void;
}

export const DegasConfigurator: React.FC<Props> = ({ recipe, disabled, onChange }) => {
  const dutyPct = computeDegasDutyPct(recipe, 0);
  const totalWindowSec = 24;

  // Build square-wave SVG path for 24-second preview window
  const buildWavePath = () => {
    const W = 520;
    const yHi = 14;
    const yLo = 52;
    const pts: string[] = [];

    const onSec = recipe.degasMode === 'none' ? totalWindowSec : Math.max(1, recipe.degasOnSec);
    const offSec = recipe.degasMode === 'none' ? 0 : Math.max(1, recipe.degasOffSec);
    const period = onSec + offSec;

    let prevHigh = true;
    for (let s = 0; s <= totalWindowSec; s++) {
      const x = (s / totalWindowSec) * W;
      const isHigh = recipe.degasMode === 'none' ? true : (s % period) < onSec;
      const y = isHigh ? yHi : yLo;
      if (s === 0) {
        pts.push(`M ${x.toFixed(1)} ${y}`);
      } else {
        if (isHigh !== prevHigh) {
          pts.push(`L ${x.toFixed(1)} ${prevHigh ? yHi : yLo}`);
          pts.push(`L ${x.toFixed(1)} ${y}`);
        } else {
          pts.push(`L ${x.toFixed(1)} ${y}`);
        }
      }
      prevHigh = isHigh;
    }
    return pts.join(' ');
  };

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3>除气脉冲占空比与温控参数 · Degas &amp; Thermal Config</h3>
          <p className="card-sub">
            通过周期性停顿打破声场驻波、排出微气泡盲区；温度上限严格锁死 ≤ {MAX_SAFE_SETPOINT_C}°C（60°C 硬件断电）
          </p>
        </div>
        <div className="duty-badge" data-testid="degas-duty-badge">
          占空比 {dutyPct}%
        </div>
      </div>

      <div className="config-grid">
        <label className="field">
          <span>清洗模式 / Degas Mode</span>
          <select
            aria-label="清洗模式"
            disabled={disabled}
            value={recipe.degasMode}
            onChange={(e) => {
              const mode = e.target.value as DegasMode;
              onChange({
                ...recipe,
                degasMode: mode,
                degasOnSec: mode === 'none' ? 0 : Math.max(1, recipe.degasOnSec || 3),
                degasOffSec: mode === 'none' ? 0 : Math.max(1, recipe.degasOffSec || 1),
                stage1DurationSec: mode === 'two_stage' ? recipe.stage1DurationSec ?? 120 : undefined,
                stage2OnSec: mode === 'two_stage' ? recipe.stage2OnSec ?? 5 : undefined,
                stage2OffSec: mode === 'two_stage' ? recipe.stage2OffSec ?? 1 : undefined,
              });
            }}
          >
            <option value="none">连续温和超声 (Continuous)</option>
            <option value="pulse">单段脉冲除气 (Degas Pulse)</option>
            <option value="two_stage">两段除气+扫频深洗 (2-Stage Sweep)</option>
          </select>
        </label>

        <label className="field">
          <span>清洗时长 ({Math.floor(recipe.durationSec / 60)}m {recipe.durationSec % 60}s)</span>
          <input
            type="range"
            aria-label="清洗时长"
            min={30}
            max={1200}
            step={30}
            disabled={disabled}
            value={recipe.durationSec}
            onChange={(e) => onChange({ ...recipe, durationSec: Number(e.target.value) })}
          />
        </label>

        {recipe.degasMode !== 'none' && (
          <>
            <label className="field">
              <span>超声导通时间 ON ({recipe.degasOnSec}s)</span>
              <input
                type="range"
                aria-label="超声导通时间"
                min={1}
                max={10}
                step={1}
                disabled={disabled}
                value={recipe.degasOnSec}
                onChange={(e) => onChange({ ...recipe, degasOnSec: Number(e.target.value) })}
              />
            </label>

            <label className="field">
              <span>除气静置时间 OFF ({recipe.degasOffSec}s)</span>
              <input
                type="range"
                aria-label="除气静置时间"
                min={1}
                max={5}
                step={1}
                disabled={disabled}
                value={recipe.degasOffSec}
                onChange={(e) => onChange({ ...recipe, degasOffSec: Number(e.target.value) })}
              />
            </label>
          </>
        )}

        <label className="field field-toggle">
          <span>温和加热温控使能 (Isolated Heater SSR)</span>
          <input
            type="checkbox"
            aria-label="启用温和加热"
            disabled={disabled}
            checked={recipe.heaterEnabled}
            onChange={(e) => onChange({ ...recipe, heaterEnabled: e.target.checked })}
          />
        </label>

        <label className="field">
          <span>
            目标恒温 ({recipe.targetTempC}°C / 安全上限 {recipe.maxAllowedTempC}°C)
          </span>
          <input
            type="range"
            aria-label="目标水温"
            min={25}
            max={Math.min(recipe.maxAllowedTempC, MAX_SAFE_SETPOINT_C)}
            step={1}
            disabled={disabled || !recipe.heaterEnabled}
            value={recipe.targetTempC}
            onChange={(e) => onChange({ ...recipe, targetTempC: Number(e.target.value) })}
          />
        </label>
      </div>

      <div className="waveform-box">
        <div className="waveform-meta">
          <span>24s 换能器脉冲除气波形预览 (Opto-SSR U3)</span>
          <span>
            {recipe.degasMode === 'none'
              ? '连续输出 100%'
              : `周期 ${recipe.degasOnSec + recipe.degasOffSec}s · 通 ${recipe.degasOnSec}s / 停 ${recipe.degasOffSec}s`}
          </span>
        </div>
        <svg viewBox="0 0 520 72" className="waveform-svg" role="img" aria-label="Degas pulse waveform">
          <line x1="0" y1="52" x2="520" y2="52" stroke="#334155" strokeDasharray="3 3" />
          <line x1="0" y1="14" x2="520" y2="14" stroke="#1e3a5f" strokeDasharray="3 3" />
          <path d={buildWavePath()} fill="none" stroke="#06b6d4" strokeWidth="2.8" strokeLinejoin="miter" />
          <text x="6" y="11" fill="#67e8f9" fontSize="9">ON (40kHz SSR)</text>
          <text x="6" y="66" fill="#94a3b8" fontSize="9">OFF (Degas Bubble Release)</text>
        </svg>
      </div>
    </div>
  );
};
