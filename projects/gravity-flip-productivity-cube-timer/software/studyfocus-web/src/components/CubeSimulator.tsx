import React, { useEffect, useRef, useState } from 'react';
import {
  AlertMode,
  FACE_METAS,
  FaceIndex,
  LOCK_DURATION_MS,
  TimerState,
  formatMmSs,
} from '../core/cubeEngine';

interface CubeSimulatorProps {
  lang: 'zh' | 'en';
  faceMinutes: readonly number[];
  alertMode: AlertMode;
  faceDownPause: boolean;
  hardwareMute: boolean;
  onSessionComplete: (faceIndex: FaceIndex, plannedMinutes: number, elapsedSeconds: number, completed: boolean) => void;
}

export const CubeSimulator: React.FC<CubeSimulatorProps> = ({
  lang,
  faceMinutes,
  alertMode,
  faceDownPause,
  hardwareMute,
  onSessionComplete,
}) => {
  const [targetFace, setTargetFace] = useState<FaceIndex>(3); // Default -X (25 min)
  const [lockedFace, setLockedFace] = useState<FaceIndex>(3);
  const [activeFace, setActiveFace] = useState<FaceIndex>(3);
  const [lockProgress, setLockProgress] = useState<number>(1);
  const [timerState, setTimerState] = useState<TimerState>('IDLE');
  const [remainingMs, setRemainingMs] = useState<number>(faceMinutes[3] * 60_000);
  const [plannedMinutes, setPlannedMinutes] = useState<number>(faceMinutes[3]);
  const [hapticPulse, setHapticPulse] = useState<boolean>(false);
  const [statusNotice, setStatusNotice] = useState<string>('');

  const lockTimerRef = useRef<number | null>(null);
  const tickRef = useRef<number | null>(null);

  // Sync idle display when user edits face minutes
  useEffect(() => {
    if (timerState === 'IDLE') {
      setPlannedMinutes(faceMinutes[lockedFace]);
      setRemainingMs(faceMinutes[lockedFace] * 60_000);
    }
  }, [faceMinutes, lockedFace, timerState]);

  const triggerHaptic = () => {
    setHapticPulse(false);
    window.setTimeout(() => setHapticPulse(true), 10);
    window.setTimeout(() => setHapticPulse(false), 380);
  };

  // Flip handler with genuine 400ms stability lock animation
  const flipToFace = (nextFace: FaceIndex) => {
    if (lockTimerRef.current) {
      window.clearInterval(lockTimerRef.current);
      lockTimerRef.current = null;
    }

    setTargetFace(nextFace);
    setLockProgress(0);
    const startTs = performance.now();

    lockTimerRef.current = window.setInterval(() => {
      const elapsed = performance.now() - startTs;
      const pct = Math.min(1, elapsed / LOCK_DURATION_MS);
      setLockProgress(pct);

      if (elapsed >= LOCK_DURATION_MS) {
        if (lockTimerRef.current) {
          window.clearInterval(lockTimerRef.current);
          lockTimerRef.current = null;
        }
        setLockedFace(nextFace);
        triggerHaptic();

        // Apply exact C++ FSM face-lock rules
        if (nextFace === 5 && faceDownPause && timerState === 'RUNNING' && activeFace !== 5) {
          setTimerState('PAUSED');
          setStatusNotice(
            lang === 'zh'
              ? '已倒扣暂停 · 线性马达双振确认，屏幕熄灭省电'
              : 'Face-down paused · Dual LRA haptic confirm, display dimmed',
          );
          return;
        }

        if (timerState === 'PAUSED' && nextFace === activeFace) {
          setTimerState('RUNNING');
          setStatusNotice(
            lang === 'zh' ? '翻转回原面 · 恢复专注计时' : 'Flipped back · Resuming focus session',
          );
          return;
        }

        const mins = faceMinutes[nextFace];
        setActiveFace(nextFace);
        setPlannedMinutes(mins);
        setRemainingMs(mins * 60_000);
        setTimerState('RUNNING');
        setStatusNotice(
          lang === 'zh'
            ? `稳定锁定 400ms · 开始 ${mins} 分钟专注 (${FACE_METAS[nextFace].axis})`
            : `Locked after 400ms · Started ${mins} min focus (${FACE_METAS[nextFace].axis})`,
        );
      }
    }, 40);
  };

  // Real 1-second countdown ticker while RUNNING
  useEffect(() => {
    if (timerState !== 'RUNNING') {
      if (tickRef.current) {
        window.clearInterval(tickRef.current);
        tickRef.current = null;
      }
      return;
    }

    tickRef.current = window.setInterval(() => {
      setRemainingMs((prev) => {
        if (prev <= 1000) {
          setTimerState('ALERTING');
          triggerHaptic();
          onSessionComplete(activeFace, plannedMinutes, plannedMinutes * 60, true);
          return 0;
        }
        return prev - 1000;
      });
    }, 1000);

    return () => {
      if (tickRef.current) window.clearInterval(tickRef.current);
    };
  }, [timerState, activeFace, plannedMinutes, onSessionComplete]);

  const simulateFastComplete = () => {
    const mins = plannedMinutes || faceMinutes[activeFace];
    setRemainingMs(0);
    setTimerState('ALERTING');
    triggerHaptic();
    onSessionComplete(activeFace, mins, mins * 60, true);
    const modeLabel =
      alertMode === 'SILENT_HAPTIC'
        ? lang === 'zh'
          ? 'DRV2605L LRA 静音震动提醒'
          : 'DRV2605L Silent LRA Haptic Alert'
        : alertMode === 'SOFT_BUZZER'
          ? hardwareMute
            ? lang === 'zh'
              ? '硬件静音开关开启 · 仅 LRA 震动'
              : 'Hardware mute ON · LRA haptic only'
            : lang === 'zh'
              ? '轻柔 4kHz 蜂鸣 + LRA 提醒'
              : 'Soft 4kHz Buzzer + LRA Alert'
          : lang === 'zh'
            ? 'WS2812B 呼吸闪灯 + LRA 提醒'
            : 'WS2812B LED Flash + LRA Alert';
    setStatusNotice(
      lang === 'zh'
        ? `专注完成 (+${mins}m 已写入 Flash 记录) · ${modeLabel}`
        : `Session complete (+${mins}m logged to Flash) · ${modeLabel}`,
    );
  };

  const resetTimer = () => {
    setTimerState('IDLE');
    setPlannedMinutes(faceMinutes[lockedFace]);
    setRemainingMs(faceMinutes[lockedFace] * 60_000);
    setStatusNotice('');
  };

  const meta = FACE_METAS[targetFace];
  const lockedMeta = FACE_METAS[lockedFace];
  const totalMs = Math.max(1, plannedMinutes * 60_000);
  const progressRatio = timerState === 'IDLE' ? 1 : remainingMs / totalMs;
  const radius = 72;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - progressRatio);
  const screenDimmed = timerState === 'PAUSED' && lockedFace === 5 && faceDownPause;

  return (
    <section className="card" data-testid="cube-simulator">
      <div className="card-head">
        <div>
          <h2 className="card-title">
            {lang === 'zh' ? '离线 3D 重力翻转魔方模拟器' : 'Offline 3D Gravity-Flip Cube Simulator'}
          </h2>
          <p className="card-sub">
            {lang === 'zh'
              ? '一翻即计时 · 400ms 防误触锁定 · 倒扣 (-Z) 即暂停 · 屏幕自动旋转'
              : 'Flip to start · 400ms anti-jitter lock · Face-down (-Z) pause · Auto screen rotation'}
          </p>
        </div>
        <span className="pill-badge" data-testid="timer-state-badge">
          <span className={`pill-dot ${timerState === 'RUNNING' ? '' : 'offline'}`} />
          {timerState}
        </span>
      </div>

      <div className="sim-stage">
        {/* 3D CSS Chamfered Cube */}
        <div className="cube-scene">
          <div className="cube-3d" style={{ transform: meta.cubeRotateCss }} data-testid="cube-3d-mesh">
            <div className={`cube-face face-front ${lockedFace === 4 ? 'active-face' : ''}`}>
              <div className="mini-oled-dot">{formatMmSs(remainingMs)}</div>
              <span className="face-axis">+Z · {faceMinutes[4]}m</span>
            </div>
            <div className={`cube-face face-back ${lockedFace === 5 ? 'active-face' : ''}`}>
              <span className="face-num">{faceMinutes[5]}</span>
              <span className="face-axis">-Z · PAUSE</span>
            </div>
            <div className={`cube-face face-right ${lockedFace === 1 ? 'active-face' : ''}`}>
              <span className="face-num">{faceMinutes[1]}</span>
              <span className="face-axis">+X · MIN</span>
            </div>
            <div className={`cube-face face-left ${lockedFace === 3 ? 'active-face' : ''}`}>
              <span className="face-num">{faceMinutes[3]}</span>
              <span className="face-axis">-X · MIN</span>
            </div>
            <div className={`cube-face face-top ${lockedFace === 0 ? 'active-face' : ''}`}>
              <span className="face-num">{faceMinutes[0]}</span>
              <span className="face-axis">+Y · MIN</span>
            </div>
            <div className={`cube-face face-bottom ${lockedFace === 2 ? 'active-face' : ''}`}>
              <span className="face-num">{faceMinutes[2]}</span>
              <span className="face-axis">-Y · MIN</span>
            </div>
          </div>
        </div>

        {/* 1.28" Circular OLED Display Live Preview */}
        <div className="oled-wrap">
          <div
            className={`oled-bezel ${hapticPulse ? 'haptic-pulse' : ''} ${
              timerState === 'ALERTING' && alertMode === 'LED_FLASH' ? 'led-alert' : ''
            }`}
          >
            <div className={`oled-screen ${screenDimmed ? 'dimmed' : ''}`} data-testid="oled-screen">
              <svg className="oled-ring-svg" viewBox="0 0 164 164" aria-hidden="true">
                <circle cx="82" cy="82" r={radius} fill="none" stroke="#1e293b" strokeWidth="6" />
                <circle
                  cx="82"
                  cy="82"
                  r={radius}
                  fill="none"
                  stroke={timerState === 'ALERTING' ? '#10b981' : '#e68a2e'}
                  strokeWidth="6"
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  strokeDashoffset={dashOffset}
                />
              </svg>
              <div
                className="oled-rotator"
                style={{ transform: `rotate(${lockedMeta.displayRotationDeg}deg)` }}
                data-testid="oled-rotator"
              >
                <span className="oled-state">{timerState}</span>
                <span className="oled-time" data-testid="oled-countdown">
                  {formatMmSs(remainingMs)}
                </span>
                <span className="oled-meta">
                  {lockedMeta.axis} · {lockedMeta.displayRotationDeg}°
                </span>
              </div>
            </div>
          </div>
          <span className="card-sub">
            {lang === 'zh'
              ? `1.28" 圆形屏自动旋转: ${lockedMeta.displayRotationDeg}°`
              : `1.28" Circular OLED Rotation: ${lockedMeta.displayRotationDeg}°`}
          </span>
        </div>
      </div>

      {/* Live LIS3DH Gravity Telemetry */}
      <div className="telemetry-row">
        <div className="telemetry-box">
          <div className="telemetry-label">{lang === 'zh' ? '重力向量 (LIS3DH)' : 'Gravity Vec (g)'}</div>
          <div className="telemetry-val" data-testid="gravity-vector">
            ({meta.normal.x.toFixed(1)}, {meta.normal.y.toFixed(1)}, {meta.normal.z.toFixed(1)})
          </div>
        </div>
        <div className="telemetry-box">
          <div className="telemetry-label">{lang === 'zh' ? '400ms 防误触锁定' : '400ms Lock Gate'}</div>
          <div className="telemetry-val">{Math.round(lockProgress * 100)}%</div>
          <div className="lock-bar-track">
            <div className="lock-bar-fill" style={{ width: `${lockProgress * 100}%` }} />
          </div>
        </div>
        <div className="telemetry-box">
          <div className="telemetry-label">{lang === 'zh' ? '屏幕旋转角' : 'Screen Rotation'}</div>
          <div className="telemetry-val" data-testid="screen-rotation-deg">
            {lockedMeta.displayRotationDeg}° ({lockedMeta.axis})
          </div>
        </div>
      </div>

      {/* 6-Face Flip Triggers */}
      <div className="flip-grid">
        {FACE_METAS.map((f) => (
          <button
            key={f.axis}
            type="button"
            className={`flip-btn ${targetFace === f.index ? 'selected' : ''}`}
            onClick={() => flipToFace(f.index)}
            data-testid={`flip-face-${f.index}`}
          >
            <span className="f-min">{faceMinutes[f.index]}m</span>
            <span className="f-ax">{f.index === 5 ? `${f.axis}/停` : f.axis}</span>
          </button>
        ))}
      </div>

      <div className="sim-controls">
        <button
          type="button"
          className="btn btn-primary btn-sm"
          onClick={() => flipToFace(5)}
          data-testid="btn-facedown-pause"
        >
          {lang === 'zh' ? '倒扣暂停 (-Z)' : 'Face-Down Pause (-Z)'}
        </button>
        <button
          type="button"
          className="btn btn-amber btn-sm"
          onClick={simulateFastComplete}
          data-testid="btn-complete-demo"
        >
          {lang === 'zh' ? '快进完成本次专注 (写入热力图)' : 'Complete Demo Session'}
        </button>
        <button type="button" className="btn btn-sm" onClick={resetTimer} data-testid="btn-reset-timer">
          {lang === 'zh' ? '归零重置' : 'Reset'}
        </button>
      </div>

      {statusNotice && (
        <div className="import-banner" style={{ marginTop: 12 }} data-testid="sim-status-notice">
          {statusNotice}
        </div>
      )}
    </section>
  );
};
