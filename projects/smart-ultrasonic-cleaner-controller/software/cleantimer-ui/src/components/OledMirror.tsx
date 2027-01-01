import React from 'react';
import { CleaningRecipe } from '../domain/recipes';
import { formatMmSs, SimulatorSnapshot } from '../domain/simulator';

interface Props {
  recipe: CleaningRecipe;
  snap: SimulatorSnapshot;
}

export const OledMirror: React.FC<Props> = ({ recipe, snap }) => {
  const progressPct =
    recipe.durationSec > 0
      ? Math.min(100, Math.round((snap.elapsedSec / recipe.durationSec) * 100))
      : 0;

  const isFault = snap.state === 'FAULT_LOCKOUT';
  const pulseTag =
    recipe.degasMode === 'none'
      ? 'CONT'
      : snap.ssrUltrasonicOn
        ? 'DG:ON'
        : 'DG:--';

  return (
    <div className="oled-chassis" data-testid="oled-mirror">
      <div className="oled-bezel-top">
        <span className="oled-badge">1.3&quot; SH1106 128×64 OLED LIVE MIRROR</span>
        <div className="hw-leds">
          <span className={`hw-led ${snap.ssrUltrasonicOn ? 'led-us-on' : ''}`}>
            <i /> US SSR (U3)
          </span>
          <span className={`hw-led ${snap.ssrHeaterOn ? 'led-ht-on' : ''}`}>
            <i /> HEAT SSR (U4)
          </span>
        </div>
      </div>

      <div className={`oled-screen ${isFault ? 'oled-fault' : ''}`}>
        <div className="oled-row oled-header">
          <span>{recipe.nameEn.slice(0, 18)}</span>
          <span>[{snap.state}]</span>
        </div>

        {isFault ? (
          <div className="oled-fault-body">
            <div className="oled-fault-title">!! FAULT LOCKOUT !!</div>
            <div className="oled-fault-code">CODE: {snap.fault}</div>
            <div className="oled-fault-sub">
              BOTH SSR FORCED OFF • T:{snap.tankTempC.toFixed(1)}°C
            </div>
          </div>
        ) : (
          <>
            <div className="oled-main-row">
              <span className="oled-timer" data-testid="oled-timer">
                {formatMmSs(snap.remainingSec)}
              </span>
              <span className={`oled-pulse-pill ${snap.ssrUltrasonicOn ? 'active' : ''}`}>
                {pulseTag}
              </span>
            </div>

            <div className="oled-row oled-temp-row">
              <span>
                T: <strong>{snap.tankTempC.toFixed(1)}°C</strong>
              </span>
              <span>
                {recipe.heaterEnabled
                  ? `SET ${recipe.targetTempC.toFixed(0)}°C (PID ${snap.heaterDutyPct.toFixed(0)}%)`
                  : 'HEATER: OFF'}
              </span>
            </div>

            <div className="oled-progress-track">
              <div className="oled-progress-fill" style={{ width: `${progressPct}%` }} />
            </div>
          </>
        )}

        <div className="oled-row oled-footer">
          <span>US:{snap.ssrUltrasonicOn ? '1' : '0'}</span>
          <span>HT:{snap.ssrHeaterOn ? '1' : '0'}</span>
          <span>FLOAT:{snap.liquidPresent ? 'OK' : 'DRY!'}</span>
          <span>ISO:3.75kV</span>
        </div>
      </div>
    </div>
  );
};
