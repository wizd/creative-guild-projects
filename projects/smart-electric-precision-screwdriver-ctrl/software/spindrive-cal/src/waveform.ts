import { HARD_OC_MA, type TelemetrySample, milliampsToTorqueNm } from "./protocol.js";

export interface WaveformOptions {
  samples: TelemetrySample[];
  activeThreshMa: number;
  activeTier: 1 | 2 | 3;
}

/**
 * High-DPI Canvas 2D precision oscilloscope waveform renderer for motor current & torque.
 */
export function renderWaveform(canvas: HTMLCanvasElement, opts: WaveformOptions): void {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(320, Math.round(rect.width || 720));
  const height = Math.max(220, Math.round(rect.height || 290));

  if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
    canvas.width = width * dpr;
    canvas.height = height * dpr;
  }

  ctx.save();
  ctx.scale(dpr, dpr);

  // Background
  ctx.fillStyle = "#0b1017";
  ctx.fillRect(0, 0, width, height);

  const padL = 56;
  const padR = 54;
  const padT = 24;
  const padB = 34;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const maxMa = 1850;
  const samples = opts.samples;
  const maxT = samples.length > 0 ? Math.max(400, samples[samples.length - 1].t_ms) : 460;

  const xOf = (t: number) => padL + (t / maxT) * plotW;
  const yOf = (ma: number) => padT + plotH - (Math.min(maxMa, Math.max(0, ma)) / maxMa) * plotH;

  // Phase shading bands
  if (samples.length > 1) {
    for (let i = 0; i < samples.length - 1; i++) {
      const s = samples[i];
      const nextT = samples[i + 1].t_ms;
      let fill: string | null = null;
      if (s.state === "SOFT_START") fill = "rgba(245, 158, 11, 0.08)";
      else if (s.state === "BRAKING") fill = "rgba(244, 63, 94, 0.16)";
      else if (s.state === "RELIEF_PULSE") fill = "rgba(56, 189, 248, 0.16)";
      else if (s.state === "FAULT_OVERCURRENT") fill = "rgba(239, 68, 68, 0.20)";
      if (fill) {
        const x1 = xOf(s.t_ms);
        const x2 = xOf(nextT);
        ctx.fillStyle = fill;
        ctx.fillRect(x1, padT, Math.max(1.5, x2 - x1), plotH);
      }
    }
  }

  // Grid lines & axis labels
  ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
  ctx.lineWidth = 1;
  ctx.font = "11px 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace";

  const yTicks = [0, 300, 600, 900, 1200, 1500, 1800];
  for (const ma of yTicks) {
    const y = yOf(ma);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(padL + plotW, y);
    ctx.stroke();

    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "right";
    ctx.fillText(`${ma}`, padL - 8, y + 4);

    ctx.fillStyle = "#64748b";
    ctx.textAlign = "left";
    ctx.fillText(`${milliampsToTorqueNm(ma).toFixed(2)}`, padL + plotW + 6, y + 4);
  }

  // Axis unit headers
  ctx.fillStyle = "#cbd5e1";
  ctx.textAlign = "left";
  ctx.fillText("mA", 12, padT - 8);
  ctx.textAlign = "right";
  ctx.fillText("N·m", width - 8, padT - 8);

  const xStep = 100;
  for (let t = 0; t <= maxT; t += xStep) {
    const x = xOf(t);
    ctx.strokeStyle = "rgba(148, 163, 184, 0.10)";
    ctx.beginPath();
    ctx.moveTo(x, padT);
    ctx.lineTo(x, padT + plotH);
    ctx.stroke();

    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "center";
    ctx.fillText(`${t}ms`, x, height - 10);
  }

  // Hard Overcurrent Ceiling (1650 mA)
  const yOc = yOf(HARD_OC_MA);
  ctx.save();
  ctx.setLineDash([4, 4]);
  ctx.strokeStyle = "rgba(239, 68, 68, 0.65)";
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(padL, yOc);
  ctx.lineTo(padL + plotW, yOc);
  ctx.stroke();
  ctx.fillStyle = "#f87171";
  ctx.textAlign = "right";
  ctx.fillText("HARD OC 1650mA", padL + plotW - 4, yOc - 4);
  ctx.restore();

  // Active Torque Tier Stall Threshold Line
  const yTh = yOf(opts.activeThreshMa);
  ctx.save();
  ctx.setLineDash([7, 5]);
  ctx.strokeStyle = "#f97316";
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(padL, yTh);
  ctx.lineTo(padL + plotW, yTh);
  ctx.stroke();
  ctx.fillStyle = "#fb923c";
  ctx.textAlign = "left";
  ctx.fillText(
    `T${opts.activeTier} LIMIT ${opts.activeThreshMa}mA (${milliampsToTorqueNm(opts.activeThreshMa).toFixed(2)} N·m)`,
    padL + 6,
    yTh - 5,
  );
  ctx.restore();

  if (samples.length === 0) {
    ctx.fillStyle = "#64748b";
    ctx.textAlign = "center";
    ctx.font = "13px system-ui, sans-serif";
    ctx.fillText(
      "Trigger a simulated drive cycle or connect SpinDrive Mini via WebSerial to capture current waveform",
      padL + plotW / 2,
      padT + plotH / 2,
    );
    ctx.restore();
    return;
  }

  // Raw current trace (translucent slate-blue showing commutator spikes)
  ctx.strokeStyle = "rgba(148, 163, 184, 0.42)";
  ctx.lineWidth = 1.1;
  ctx.beginPath();
  samples.forEach((s, idx) => {
    const x = xOf(s.t_ms);
    const y = yOf(s.i_raw_ma);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Filtered current trace (crisp cyan-blue curve with subtle area fill)
  ctx.beginPath();
  samples.forEach((s, idx) => {
    const x = xOf(s.t_ms);
    const y = yOf(s.i_filt_ma);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2.4;
  ctx.stroke();

  // Area under filtered curve
  ctx.lineTo(xOf(samples[samples.length - 1].t_ms), padT + plotH);
  ctx.lineTo(xOf(samples[0].t_ms), padT + plotH);
  ctx.closePath();
  const grad = ctx.createLinearGradient(0, padT, 0, padT + plotH);
  grad.addColorStop(0, "rgba(56, 189, 248, 0.24)");
  grad.addColorStop(1, "rgba(56, 189, 248, 0.01)");
  ctx.fillStyle = grad;
  ctx.fill();

  // Mark exact stall trip or overcurrent trip point
  const tripSample = samples.find(
    (s) => s.state === "BRAKING" || s.state === "FAULT_OVERCURRENT",
  );
  if (tripSample) {
    const tx = xOf(tripSample.t_ms);
    const ty = yOf(tripSample.i_filt_ma);
    const isOc = tripSample.state === "FAULT_OVERCURRENT";
    ctx.fillStyle = isOc ? "#ef4444" : "#f97316";
    ctx.beginPath();
    ctx.arc(tx, ty, 5.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#0b1017";
    ctx.lineWidth = 2;
    ctx.stroke();

    const label = isOc
      ? `OC CUTOFF @ ${tripSample.t_ms}ms`
      : `BRAKE+RELIEF @ ${tripSample.t_ms}ms`;
    ctx.font = "bold 11px 'JetBrains Mono', ui-monospace, monospace";
    const tw = ctx.measureText(label).width + 12;
    const bx = Math.min(padL + plotW - tw - 4, Math.max(padL + 4, tx - tw / 2));
    const by = Math.max(padT + 6, ty - 28);
    ctx.fillStyle = isOc ? "rgba(127, 29, 29, 0.92)" : "rgba(154, 52, 18, 0.92)";
    ctx.fillRect(bx, by, tw, 20);
    ctx.fillStyle = "#fff7ed";
    ctx.textAlign = "left";
    ctx.fillText(label, bx + 6, by + 13.5);
  }

  ctx.restore();
}
