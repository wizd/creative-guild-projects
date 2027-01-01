import { computeFloorPlanMetrics, formatDistance } from './geometry.js';
import type { DisplayUnit, WallSegment } from './types.js';

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export function renderInteractiveFloorPlanSvg(
  segments: WallSegment[],
  unit: DisplayUnit,
  pendingAngleDeg: number,
  pendingDistanceMm: number,
): string {
  const svgW = 860;
  const svgH = 540;
  const padX = 128;
  const padY = 82;

  if (segments.length === 0) {
    return `
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${svgW} ${svgH}" class="floorplan-svg" role="img" aria-label="2D Floor Plan Canvas">
        <defs>
          <pattern id="canvas-grid" width="28" height="28" patternUnits="userSpaceOnUse">
            <path d="M 28 0 L 0 0 0 28" fill="none" stroke="rgba(148,163,184,0.14)" stroke-width="1" />
          </pattern>
        </defs>
        <rect width="${svgW}" height="${svgH}" fill="#0b1120" />
        <rect width="${svgW}" height="${svgH}" fill="url(#canvas-grid)" />
        <circle cx="${svgW / 2}" cy="${svgH / 2}" r="6" fill="#f97316" />
        <text x="${svgW / 2}" y="${svgH / 2 - 22}" text-anchor="middle" fill="#e2e8f0" font-size="16" font-weight="700">Origin P0 (0, 0 mm)</text>
        <text x="${svgW / 2}" y="${svgH / 2 + 28}" text-anchor="middle" fill="#94a3b8" font-size="13">Capture a laser reading or load an Offline Room Demo to draw walls</text>
      </svg>`;
  }

  const metrics = computeFloorPlanMetrics(segments);
  const drawW = svgW - padX * 2;
  const drawH = svgH - padY * 2;
  const spanX = Math.max(metrics.widthMm, 600);
  const spanY = Math.max(metrics.heightMm, 600);
  const scale = Math.min(drawW / spanX, drawH / spanY);

  const offsetX = padX + (drawW - spanX * scale) * 0.5 - metrics.bboxMinX * scale;
  const offsetY = padY + (drawH - spanY * scale) * 0.5 - metrics.bboxMinY * scale;

  const tx = (x: number): number => Math.round((x * scale + offsetX) * 10) / 10;
  const ty = (y: number): number => Math.round((y * scale + offsetY) * 10) / 10;

  const pts = [{ x: segments[0].x1Mm, y: segments[0].y1Mm }, ...segments.map((s) => ({ x: s.x2Mm, y: s.y2Mm }))];
  const polyAttr = pts.map((p) => `${tx(p.x)},${ty(p.y)}`).join(' ');

  const placedBoxes: Array<{ x: number; y: number; w: number; h: number }> = [];
  const wallSvg = segments
    .map((s) => {
      const x1 = tx(s.x1Mm);
      const y1 = ty(s.y1Mm);
      const x2 = tx(s.x2Mm);
      const y2 = ty(s.y2Mm);
      const dx = x2 - x1;
      const dy = y2 - y1;
      const lenPx = Math.hypot(dx, dy) || 1;
      const nx = dy / lenPx;
      const ny = -dx / lenPx;
      const isVert = Math.abs(dy) > Math.abs(dx);
      const off = 24;
      const dx1 = x1 + nx * off;
      const dy1 = y1 + ny * off;
      const dx2 = x2 + nx * off;
      const dy2 = y2 + ny * off;
      const labelOff = isVert ? 38 : 16;
      let mx = (dx1 + dx2) * 0.5 + nx * labelOff;
      let my = (dy1 + dy2) * 0.5 + ny * labelOff;
      const bw = 96;
      const bh = 33;

      // De-overlap dimension callouts around concave L-corners
      for (let attempt = 0; attempt < 4; attempt++) {
        const hit = placedBoxes.some(
          (b) => Math.abs(mx - b.x) < (bw + b.w) * 0.52 && Math.abs(my - b.y) < (bh + b.h) * 0.56,
        );
        if (!hit) break;
        if (isVert) {
          my += 30;
          mx += nx * 18;
        } else {
          mx += 44;
        }
      }
      placedBoxes.push({ x: mx, y: my, w: bw, h: bh });

      const mmText = `${Math.round(s.lengthMm)} mm`;
      const altText = unit === 'mm' ? `${(s.lengthMm / 1000).toFixed(2)} m` : formatDistance(s.lengthMm, unit);
      const stroke = s.autoClosed ? '#fb923c' : '#38bdf8';
      const dash = s.autoClosed ? ' stroke-dasharray="7 5"' : '';

      return `
        <g data-wall-id="${s.id}">
          <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="4.5" stroke-linecap="round"${dash} />
          <line x1="${x1}" y1="${y1}" x2="${dx1.toFixed(1)}" y2="${dy1.toFixed(1)}" stroke="#475569" stroke-width="1" stroke-dasharray="2 3" />
          <line x1="${x2}" y1="${y2}" x2="${dx2.toFixed(1)}" y2="${dy2.toFixed(1)}" stroke="#475569" stroke-width="1" stroke-dasharray="2 3" />
          <line x1="${dx1.toFixed(1)}" y1="${dy1.toFixed(1)}" x2="${dx2.toFixed(1)}" y2="${dy2.toFixed(1)}" stroke="#f97316" stroke-width="1.4" />
          <rect x="${(mx - bw / 2).toFixed(1)}" y="${(my - bh / 2).toFixed(1)}" width="${bw}" height="${bh}" rx="5" fill="#0f172a" fill-opacity="0.95" stroke="#334155" stroke-width="1" />
          <text x="${mx.toFixed(1)}" y="${(my - 2).toFixed(1)}" text-anchor="middle" fill="#f8fafc" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700">${escapeHtml(mmText)}</text>
          <text x="${mx.toFixed(1)}" y="${(my + 11).toFixed(1)}" text-anchor="middle" fill="#94a3b8" font-size="8.8">${escapeHtml(s.label.slice(0, 14))} · ${escapeHtml(altText)}</text>
        </g>`;
    })
    .join('\n');

  // Preview ray from last point in next heading direction when room is not closed
  const lastPt = pts[pts.length - 1];
  const rad = (pendingAngleDeg * Math.PI) / 180;
  const previewX = tx(lastPt.x + Math.min(pendingDistanceMm, 1200) * Math.cos(rad));
  const previewY = ty(lastPt.y + Math.min(pendingDistanceMm, 1200) * Math.sin(rad));
  const previewRay = !metrics.isClosed
    ? `<line x1="${tx(lastPt.x)}" y1="${ty(lastPt.y)}" x2="${previewX}" y2="${previewY}" stroke="#ef4444" stroke-width="1.8" stroke-dasharray="5 4" opacity="0.85" />` +
      `<circle cx="${previewX}" cy="${previewY}" r="3.5" fill="#ef4444" />`
    : '';

  const verticesSvg = pts
    .map(
      (p, i) =>
        `<circle cx="${tx(p.x)}" cy="${ty(p.y)}" r="4.5" fill="#0f172a" stroke="#f97316" stroke-width="2.2" />` +
        `<text x="${tx(p.x) + 7}" y="${ty(p.y) - 6}" fill="#cbd5e1" font-family="ui-monospace, monospace" font-size="10">P${i}</text>`,
    )
    .join('\n');

  const areaOverlay =
    segments.length >= 3
      ? `<polygon points="${polyAttr}" fill="rgba(56, 189, 248, 0.12)" stroke="none" />` +
        `<text x="${tx(metrics.centroidX)}" y="${ty(metrics.centroidY) - 6}" text-anchor="middle" fill="#7dd3fc" font-size="22" font-weight="800">${metrics.areaM2.toFixed(2)} m²</text>` +
        `<text x="${tx(metrics.centroidX)}" y="${ty(metrics.centroidY) + 15}" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="11.5">Perimeter ${(metrics.perimeterMm / 1000).toFixed(2)} m</text>`
      : '';

  return `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${svgW} ${svgH}" class="floorplan-svg" role="img" aria-label="2D Floor Plan Canvas">
      <defs>
        <pattern id="canvas-grid" width="28" height="28" patternUnits="userSpaceOnUse">
          <path d="M 28 0 L 0 0 0 28" fill="none" stroke="rgba(148,163,184,0.14)" stroke-width="1" />
        </pattern>
      </defs>
      <rect width="${svgW}" height="${svgH}" fill="#0b1120" />
      <rect width="${svgW}" height="${svgH}" fill="url(#canvas-grid)" />
      ${areaOverlay}
      ${previewRay}
      ${wallSvg}
      ${verticesSvg}
    </svg>`;
}
