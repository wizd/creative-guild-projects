import type { FrameTelemetry } from '../core/types.ts';

/**
 * Renders a 1:1 scale SVG hardware overview of the 74x44mm BiasSync TV PCB aligned to Phase 1 MECHANICAL_INTERFACE.json,
 * with live dual-channel CH_A / CH_B current bars.
 */
export function renderPcbSvg(telemetry: FrameTelemetry, chACount: number, chBCount: number, maxChannelMa: number): string {
  const chAPct = Math.min(100, Math.round((telemetry.chAMa / Math.max(1, maxChannelMa)) * 100));
  const chBPct = Math.min(100, Math.round((telemetry.chBMa / Math.max(1, maxChannelMa)) * 100));
  const chAColor = chAPct > 92 ? '#f43f5e' : '#38bdf8';
  const chBColor = chBPct > 92 ? '#f43f5e' : '#f472b6';

  // Coordinates: mech [-37..+37, -22..+22] mapped to SVG viewBox [0..370, 0..220] (5 px/mm)
  const sx = (mx: number) => (mx + 37) * 5;
  const sy = (my: number) => (22 - my) * 5;

  return `
  <div class="pcb-card">
    <svg viewBox="0 0 385 236" class="pcb-svg" role="img" aria-label="BiasSync TV 74x44mm PCB Interface Layout">
      <!-- Board 74x44mm -->
      <rect x="0" y="0" width="370" height="220" rx="6" fill="#0e3b2e" stroke="#34d399" stroke-width="2" />
      <!-- +X Harness Keepout Zone (X > 29, Y in [-15, 15]) -->
      <rect x="${sx(29)}" y="${sy(15)}" width="${8 * 5}" height="${30 * 5}" fill="rgba(251,191,36,0.12)" stroke="#fbbf24" stroke-dasharray="3 2" stroke-width="1" />
      <!-- 4x M2.5 Mounting Holes (±33, ±18) + Ø8mm Keepout -->
      ${[[-33, -18], [33, -18], [-33, 18], [33, 18]]
        .map(
          ([hx, hy]) => `
        <circle cx="${sx(hx)}" cy="${sy(hy)}" r="20" fill="none" stroke="rgba(248,113,113,0.45)" stroke-dasharray="2 2" />
        <circle cx="${sx(hx)}" cy="${sy(hy)}" r="7.5" fill="#090c12" stroke="#f87171" stroke-width="1.4" />`,
        )
        .join('')}
      <!-- U1 ESP32-S3-MINI-1 (-18, +4) -->
      <rect x="${sx(-25.7)}" y="${sy(14.25)}" width="77" height="102.5" rx="3" fill="#1e293b" stroke="#94a3b8" stroke-width="1.2" />
      <text x="${sx(-18)}" y="${sy(4)}" fill="#e2e8f0" font-size="9" font-family="monospace" text-anchor="middle">ESP32-S3</text>
      <text x="${sx(-18)}" y="${sy(1)}" fill="#94a3b8" font-size="7.5" font-family="monospace" text-anchor="middle">RMT DMA</text>
      <!-- U3 SN74AHCT125 (+13, +3) -->
      <rect x="${sx(9.8)}" y="${sy(7.4)}" width="32" height="44" rx="2" fill="#1e293b" stroke="#38bdf8" stroke-width="1.2" />
      <text x="${sx(13)}" y="${sy(2.6)}" fill="#38bdf8" font-size="7.5" font-family="monospace" text-anchor="middle">AHCT125</text>
      <!-- C1 1000uF Bulk Cap (+2, +2) -->
      <rect x="${sx(-2.2)}" y="${sy(8.2)}" width="42" height="62" rx="8" fill="#172554" stroke="#60a5fa" stroke-width="1.2" />
      <text x="${sx(2)}" y="${sy(2)}" fill="#93c5fd" font-size="7.5" font-family="monospace" text-anchor="middle">1000µF</text>
      <!-- U4 INMP441 Mic (-2, +15.5) -->
      <rect x="${sx(-4.4)}" y="${sy(17.4)}" width="24" height="19" rx="2" fill="#312e81" stroke="#a78bfa" />
      <text x="${sx(-2)}" y="${sy(15)}" fill="#ddd6fe" font-size="6.8" font-family="monospace" text-anchor="middle">MIC</text>
      <!-- Optical Window (+23, 0): U5 VEML7700 + U6 IRM-H638T -->
      <rect x="${sx(19.5)}" y="${sy(9.5)}" width="35" height="95" rx="6" fill="rgba(45,212,191,0.14)" stroke="#2dd4bf" stroke-dasharray="3 2" />
      <text x="${sx(23)}" y="${sy(4.5)}" fill="#5eead4" font-size="7" font-family="monospace" text-anchor="middle">ALS</text>
      <text x="${sx(23)}" y="${sy(-4.5)}" fill="#5eead4" font-size="7" font-family="monospace" text-anchor="middle">IR38k</text>
      <!-- F1 5A PPTC + D1 SMBJ5.0A -->
      <rect x="${sx(17.75)}" y="${sy(-15.4)}" width="37.5" height="26" rx="2" fill="#451a03" stroke="#f59e0b" />
      <text x="${sx(21.5)}" y="${sy(-18.5)}" fill="#fcd34d" font-size="7" font-family="monospace" text-anchor="middle">5A PTC</text>
      <!-- J1 USB-C (-12, -20.5..face -24.4) -->
      <rect x="${sx(-16.5)}" y="${sy(-16.6)}" width="45" height="39" rx="3" fill="#334155" stroke="#38bdf8" stroke-width="1.5" />
      <text x="${sx(-12)}" y="${sy(-21)}" fill="#e2e8f0" font-size="8" font-family="monospace" text-anchor="middle">USB-C</text>
      <!-- J2 DC5521 (+12, -17.9..face -24.4) -->
      <rect x="${sx(7.5)}" y="${sy(-11.4)}" width="45" height="65" rx="3" fill="#334155" stroke="#f59e0b" stroke-width="1.5" />
      <text x="${sx(12)}" y="${sy(-18)}" fill="#fde68a" font-size="8" font-family="monospace" text-anchor="middle">5V DC</text>
      <!-- J3 CH_A (+32.5, -8) & J4 CH_B (+32.5, +8) -->
      <rect x="${sx(30)}" y="${sy(-4)}" width="25" height="40" rx="2" fill="#0c4a6e" stroke="#38bdf8" stroke-width="1.4" />
      <text x="${sx(32.5)}" y="${sy(-8.5)}" fill="#7dd3fc" font-size="7.5" font-family="monospace" text-anchor="middle">CH_A</text>
      <rect x="${sx(30)}" y="${sy(12)}" width="25" height="40" rx="2" fill="#701a75" stroke="#f472b6" stroke-width="1.4" />
      <text x="${sx(32.5)}" y="${sy(7.5)}" fill="#f9a8d4" font-size="7.5" font-family="monospace" text-anchor="middle">CH_B</text>
      <!-- Dimension label -->
      <text x="8" y="232" fill="#94a3b8" font-size="9" font-family="monospace">74.0 × 44.0 × 1.6 mm · 4×Ø3.0 NPTH (±33, ±18) · Aligned to Phase 1 MECHANICAL_INTERFACE.json</text>
    </svg>
    <div class="pcb-meters">
      <div class="meter-row">
        <div class="meter-head"><span>CH_A (${chACount} LEDs · GPIO10)</span><strong>${telemetry.chAMa} / ${maxChannelMa} mA</strong></div>
        <div class="meter-bar"><div class="meter-fill" style="width:${chAPct}%;background:${chAColor}"></div></div>
      </div>
      <div class="meter-row">
        <div class="meter-head"><span>CH_B (${chBCount} LEDs · GPIO11)</span><strong>${telemetry.chBMa} / ${maxChannelMa} mA</strong></div>
        <div class="meter-bar"><div class="meter-fill" style="width:${chBPct}%;background:${chBColor}"></div></div>
      </div>
    </div>
  </div>`;
}
