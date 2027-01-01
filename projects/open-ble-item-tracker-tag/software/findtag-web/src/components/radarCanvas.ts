import { TrackedTag } from '../core/simulator';
import { Locale } from '../i18n';

export function zoneColor(tag: TrackedTag): string {
  if (tag.lostMode) return '#ef4444';
  switch (tag.zone) {
    case 'immediate':
      return '#10b981';
    case 'near':
      return '#38bdf8';
    case 'far':
      return '#f59e0b';
    case 'weak':
      return '#f43f5e';
  }
}

export class RadarRenderer {
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private sweepRad = 0;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('2D context unavailable');
    this.ctx = ctx;
  }

  public render(tags: TrackedTag[], selectedId: string, locale: Locale, timeMs: number): void {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = this.canvas.getBoundingClientRect();
    const cssSize = Math.max(240, Math.min(rect.width || 420, 440));
    const targetPx = Math.round(cssSize * dpr);
    if (this.canvas.width !== targetPx || this.canvas.height !== targetPx) {
      this.canvas.width = targetPx;
      this.canvas.height = targetPx;
    }

    const ctx = this.ctx;
    ctx.save();
    ctx.scale(dpr, dpr);

    const w = cssSize;
    const h = cssSize;
    const cx = w / 2;
    const cy = h / 2;
    const maxR = w * 0.44;
    const maxMeters = 12.0;

    // Background radial glow
    const bg = ctx.createRadialGradient(cx, cy, 4, cx, cy, maxR * 1.15);
    bg.addColorStop(0, '#0f293a');
    bg.addColorStop(0.65, '#091522');
    bg.addColorStop(1, '#060c14');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Concentric calibrated distance rings (1m, 3.5m, 7m, 12m)
    const rings = [
      { m: 1.0, label: '1m' },
      { m: 3.5, label: '3.5m' },
      { m: 7.0, label: '7m' },
      { m: 12.0, label: '12m' },
    ];
    ctx.lineWidth = 1;
    ctx.font = '600 10px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.textAlign = 'center';

    for (const rSpec of rings) {
      const rr = (Math.sqrt(rSpec.m / maxMeters)) * maxR;
      ctx.beginPath();
      ctx.arc(cx, cy, rr, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.22)';
      ctx.stroke();
      ctx.fillStyle = 'rgba(148, 163, 184, 0.72)';
      ctx.fillText(rSpec.label, cx, cy - rr + 12);
    }

    // Crosshairs
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.14)';
    ctx.beginPath();
    ctx.moveTo(cx - maxR, cy);
    ctx.lineTo(cx + maxR, cy);
    ctx.moveTo(cx, cy - maxR);
    ctx.lineTo(cx, cy + maxR);
    ctx.stroke();

    // Rotating radar sweep sector
    this.sweepRad = ((timeMs / 2400) % 1) * Math.PI * 2;
    for (let i = 0; i < 16; i++) {
      const a0 = this.sweepRad - (i + 1) * 0.045;
      const a1 = this.sweepRad - i * 0.045;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, maxR, a0, a1);
      ctx.closePath();
      ctx.fillStyle = `rgba(45, 212, 191, ${(1 - i / 16) * 0.13})`;
      ctx.fill();
    }

    // Center receiver node (Phone / Browser)
    ctx.beginPath();
    ctx.arc(cx, cy, 5.5, 0, Math.PI * 2);
    ctx.fillStyle = '#e2e8f0';
    ctx.fill();
    ctx.beginPath();
    ctx.arc(cx, cy, 10, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(226, 232, 240, 0.45)';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Selected tag RSSI signal strength concentric pulse ring
    const selected = tags.find((t) => t.id === selectedId) ?? tags[0];
    if (selected) {
      const selR = Math.min(maxR, Math.sqrt(Math.min(selected.estimatedDistanceM, maxMeters) / maxMeters) * maxR);
      const col = zoneColor(selected);
      ctx.beginPath();
      ctx.arc(cx, cy, selR, 0, Math.PI * 2);
      ctx.strokeStyle = col;
      ctx.lineWidth = 2.2;
      ctx.setLineDash([6, 4]);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Draw all tracked tags
    for (const tag of tags) {
      const isSelected = tag.id === selectedId;
      const normD = Math.min(tag.estimatedDistanceM, maxMeters) / maxMeters;
      const r = Math.max(18, Math.sqrt(normD) * maxR);
      const rad = (tag.bearingDeg * Math.PI) / 180;
      const tx = cx + r * Math.cos(rad);
      const ty = cy + r * Math.sin(rad);
      const col = zoneColor(tag);

      // Ringing acoustic pulse waves
      if (tag.ringing) {
        for (let k = 0; k < 3; k++) {
          const phase = ((timeMs / 900) + k * 0.33) % 1;
          ctx.beginPath();
          ctx.arc(tx, ty, 10 + phase * 34, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(251, 146, 60, ${(1 - phase) * 0.85})`;
          ctx.lineWidth = 2;
          ctx.stroke();
        }
      }

      // LED blink halo
      if (tag.ledBlinking && Math.floor(timeMs / 250) % 2 === 0) {
        ctx.beginPath();
        ctx.arc(tx, ty, 16, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(56, 189, 248, 0.38)';
        ctx.fill();
      }

      // Selection ring
      if (isSelected) {
        ctx.beginPath();
        ctx.arc(tx, ty, 13, 0, Math.PI * 2);
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      // Blip dot
      ctx.beginPath();
      ctx.arc(tx, ty, isSelected ? 8.5 : 6.5, 0, Math.PI * 2);
      ctx.fillStyle = col;
      ctx.fill();

      // Label pill
      const shortName = locale === 'zh' ? tag.nameZh.split('·')[0].trim() : tag.nameEn.split('·')[0].trim();
      const label = `${shortName} (${tag.estimatedDistanceM.toFixed(1)}m)`;
      ctx.font = '600 11px system-ui, -apple-system, sans-serif';
      const tw = ctx.measureText(label).width;
      const lx = Math.max(tw / 2 + 8, Math.min(w - tw / 2 - 8, tx));
      const ly = ty > cy ? ty + 22 : ty - 16;

      ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
      ctx.strokeStyle = isSelected ? col : 'rgba(148, 163, 184, 0.35)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(lx - tw / 2 - 6, ly - 10, tw + 12, 18, 6);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = '#f8fafc';
      ctx.textAlign = 'center';
      ctx.fillText(label, lx, ly + 3);
    }

    ctx.restore();
  }
}

export function renderRssiSparkline(canvas: HTMLCanvasElement, tag: TrackedTag): void {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(220, canvas.clientWidth || 320);
  const h = 72;
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
  }
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.fillStyle = '#09111d';
  ctx.fillRect(0, 0, w, h);

  // Subtle dBm grid lines (-50, -70, -90)
  ctx.strokeStyle = 'rgba(148, 163, 184, 0.14)';
  ctx.lineWidth = 1;
  for (const dbm of [-50, -70, -90]) {
    const y = h - ((dbm - -100) / 60) * (h - 14) - 7;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }

  const pts = tag.history;
  if (pts.length > 1) {
    const mapX = (i: number) => 8 + (i / (pts.length - 1)) * (w - 16);
    const mapY = (dbm: number) => h - (Math.max(0, Math.min(1, (dbm + 100) / 60))) * (h - 14) - 7;

    // Raw noisy RSSI dots
    ctx.fillStyle = 'rgba(148, 163, 184, 0.48)';
    for (let i = 0; i < pts.length; i++) {
      ctx.beginPath();
      ctx.arc(mapX(i), mapY(pts[i].raw), 2.1, 0, Math.PI * 2);
      ctx.fill();
    }

    // Kalman filtered curve
    ctx.beginPath();
    pts.forEach((p, i) => {
      const x = mapX(i);
      const y = mapY(p.filtered);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = zoneColor(tag);
    ctx.lineWidth = 2.2;
    ctx.stroke();
  }

  ctx.fillStyle = 'rgba(203, 213, 225, 0.78)';
  ctx.font = '600 10px ui-monospace, monospace';
  ctx.fillText(`Raw: ${tag.rawRssi.toFixed(1)} dBm`, 8, 14);
  ctx.fillStyle = zoneColor(tag);
  ctx.textAlign = 'right';
  ctx.fillText(`Kalman: ${tag.filteredRssi.toFixed(1)} dBm`, w - 8, 14);
  ctx.restore();
}
