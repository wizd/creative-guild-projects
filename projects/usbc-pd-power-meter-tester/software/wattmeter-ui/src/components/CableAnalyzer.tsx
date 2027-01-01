import React from 'react';
import {
  evaluateCableImpedance,
  type CableEMarker,
} from '../protocol/pdDecoder';

interface CableAnalyzerProps {
  cableLabel: string;
  emarker: CableEMarker;
  resistanceMohm: number;
}

export const CableAnalyzer: React.FC<CableAnalyzerProps> = ({
  cableLabel,
  emarker,
  resistanceMohm,
}) => {
  const verdict = evaluateCableImpedance(resistanceMohm, emarker);
  const badgeClass =
    verdict.grade === 'PASS' ? 'good' : verdict.grade === 'WARN' ? 'warn' : 'fail';
  const badgeIcon = verdict.grade === 'PASS' ? '✓' : verdict.grade === 'WARN' ? '!' : '✕';

  return (
    <section className="panel" aria-label="Cable E-Marker and Impedance Diagnostics">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Cable E-Marker &amp; Impedance Test</h2>
          <p className="panel-subtitle">{cableLabel}</p>
        </div>
        <span className={`status-pill ${badgeClass}`} data-testid="cable-verdict-badge">
          <span aria-hidden="true">{badgeIcon}</span>
          {verdict.label}
        </span>
      </div>

      <div className="spec-kv-grid">
        <div className="kv-box">
          <div className="kv-key">SOP&apos; E-Marker Chip</div>
          <div className="kv-val">
            {emarker.present
              ? `${emarker.maxVoltageV}V / ${emarker.maxCurrentA}A (${emarker.maxPowerW}W)`
              : 'Not Detected (3A Cap)'}
          </div>
        </div>
        <div className="kv-box">
          <div className="kv-key">Loop Resistance (R_cable)</div>
          <div className="kv-val" data-testid="cable-resistance-val">
            {verdict.resistanceMohm} mΩ
          </div>
        </div>
        <div className="kv-box">
          <div className="kv-key">Projected ΔV @ 5A / I²R Loss</div>
          <div className="kv-val">
            {verdict.dropAt5AV.toFixed(2)} V · {verdict.copperLossAt5AW.toFixed(2)} W
          </div>
        </div>
        <div className="kv-box">
          <div className="kv-key">USB Speed &amp; VID/PID</div>
          <div className="kv-val" style={{ fontSize: 12.5 }}>
            {emarker.usbSpeedLabel} ({emarker.vendorId}/{emarker.productId})
          </div>
        </div>
      </div>

      <p className="verdict-note">{verdict.detail}</p>
    </section>
  );
};
