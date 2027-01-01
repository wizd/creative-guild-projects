import React from 'react';
import { canResetFault, SimulatorSnapshot } from '../domain/simulator';

interface Props {
  snap: SimulatorSnapshot;
  onToggleDryRun: () => void;
  onInjectOverTemp: () => void;
  onCoolDownTank: () => void;
  onResetInterlock: () => void;
}

export const SafetyPanel: React.FC<Props> = ({
  snap,
  onToggleDryRun,
  onInjectOverTemp,
  onCoolDownTank,
  onResetInterlock,
}) => {
  const isLocked = snap.state === 'FAULT_LOCKOUT';
  const resetAllowed = canResetFault(snap);

  return (
    <div className={`card safety-card ${isLocked ? 'safety-alarm' : ''}`} data-testid="safety-panel">
      <div className="card-header">
        <div>
          <h3>安全互锁演练与硬件隔离状态 · Safety Interlock</h3>
          <p className="card-sub">
            96×48mm 控制板仅跑 5V SELV 低压，双路 3750Vrms 光耦与 6.6mm 隔离槽物理隔离外置 SSR
          </p>
        </div>
        <span className={`status-pill ${isLocked ? 'pill-danger' : 'pill-safe'}`} data-testid="interlock-status">
          {isLocked ? `LOCKOUT: ${snap.fault}` : 'INTERLOCK ARMED'}
        </span>
      </div>

      <div className="safety-metrics">
        <div className="metric-box">
          <span>液位浮球开关 (GPIO2)</span>
          <strong className={snap.liquidPresent ? 'ok-text' : 'err-text'}>
            {snap.liquidPresent ? '液位正常 (CLOSED)' : '干烧告警 (OPEN!)'}
          </strong>
        </div>
        <div className="metric-box">
          <span>60°C 超温强制断电</span>
          <strong className={snap.tankTempC < 60 ? 'ok-text' : 'err-text'}>
            {snap.tankTempC.toFixed(1)}°C / 60.0°C
          </strong>
        </div>
        <div className="metric-box">
          <span>双路光耦 SSR 输出</span>
          <strong>
            US:{snap.ssrUltrasonicOn ? 'ON' : 'OFF'} · HEAT:{snap.ssrHeaterOn ? 'ON' : 'OFF'}
          </strong>
        </div>
      </div>

      <div className="btn-row">
        <button
          type="button"
          className="btn btn-warn"
          data-testid="btn-toggle-dryrun"
          onClick={onToggleDryRun}
        >
          {snap.liquidPresent ? '模拟干烧浮球断开 (Dry-Run)' : '恢复槽体注水 (Refill Tank)'}
        </button>

        <button
          type="button"
          className="btn btn-danger"
          data-testid="btn-inject-overtemp"
          onClick={onInjectOverTemp}
        >
          注入 61.5°C 超温故障 (Over-Temp)
        </button>

        {snap.tankTempC >= 55 && (
          <button
            type="button"
            className="btn btn-secondary"
            data-testid="btn-cooldown"
            onClick={onCoolDownTank}
          >
            快速冷却至 42°C
          </button>
        )}

        {isLocked && (
          <button
            type="button"
            className="btn btn-primary"
            data-testid="btn-reset-interlock"
            disabled={!resetAllowed}
            onClick={onResetInterlock}
          >
            {resetAllowed ? '确认故障已排除并解锁' : '需先注水且降温 < 55°C 方可解锁'}
          </button>
        )}
      </div>
    </div>
  );
};
