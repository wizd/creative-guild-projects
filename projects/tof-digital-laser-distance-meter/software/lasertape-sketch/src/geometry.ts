import type { DatumMode, DisplayUnit, FloorPlanMetrics, WallSegment } from './types.js';

export function formatDistance(mm: number, unit: DisplayUnit): string {
  if (unit === 'm') {
    return `${(mm / 1000).toFixed(3)} m`;
  }
  if (unit === 'in') {
    return `${(mm / 25.4).toFixed(2)} in`;
  }
  return `${Math.round(mm)} mm`;
}

export function appendWallSegment(
  segments: WallSegment[],
  lengthMm: number,
  angleDeg: number,
  options: {
    label?: string;
    datum?: DatumMode;
    pitchDeg?: number;
    rollDeg?: number;
    levelLocked?: boolean;
    autoClosed?: boolean;
  } = {},
): WallSegment {
  const prev = segments[segments.length - 1];
  const x1 = prev ? prev.x2Mm : 0;
  const y1 = prev ? prev.y2Mm : 0;
  const rad = (angleDeg * Math.PI) / 180;
  const x2 = Math.round((x1 + lengthMm * Math.cos(rad)) * 10) / 10;
  const y2 = Math.round((y1 + lengthMm * Math.sin(rad)) * 10) / 10;
  const nextId = segments.length > 0 ? segments[segments.length - 1].id + 1 : 1;

  return {
    id: nextId,
    label: options.label?.trim() || `Wall W${nextId}`,
    lengthMm: Math.round(lengthMm * 10) / 10,
    angleDeg: ((angleDeg % 360) + 360) % 360,
    datum: options.datum ?? 'rear',
    pitchDeg: options.pitchDeg ?? 0,
    rollDeg: options.rollDeg ?? 0,
    levelLocked: options.levelLocked ?? true,
    x1Mm: x1,
    y1Mm: y1,
    x2Mm: x2,
    y2Mm: y2,
    timestampIso: new Date().toISOString(),
    autoClosed: options.autoClosed,
  };
}

export function buildClosingSegment(segments: WallSegment[]): WallSegment | null {
  if (segments.length < 2) {
    return null;
  }
  const last = segments[segments.length - 1];
  const dx = 0 - last.x2Mm;
  const dy = 0 - last.y2Mm;
  const gap = Math.hypot(dx, dy);
  if (gap < 1.0) {
    return null;
  }
  const angleDeg = ((Math.atan2(dy, dx) * 180) / Math.PI + 360) % 360;
  const nextId = last.id + 1;
  return {
    id: nextId,
    label: `Wall W${nextId} (Close)`,
    lengthMm: Math.round(gap * 10) / 10,
    angleDeg: Math.round(angleDeg * 10) / 10,
    datum: last.datum,
    pitchDeg: 0,
    rollDeg: 0,
    levelLocked: true,
    x1Mm: last.x2Mm,
    y1Mm: last.y2Mm,
    x2Mm: 0,
    y2Mm: 0,
    timestampIso: new Date().toISOString(),
    autoClosed: true,
  };
}

export function computeFloorPlanMetrics(segments: WallSegment[]): FloorPlanMetrics {
  if (segments.length === 0) {
    return {
      segmentCount: 0,
      perimeterMm: 0,
      areaM2: 0,
      closureGapMm: 0,
      isClosed: false,
      bboxMinX: 0,
      bboxMaxX: 0,
      bboxMinY: 0,
      bboxMaxY: 0,
      widthMm: 0,
      heightMm: 0,
      centroidX: 0,
      centroidY: 0,
    };
  }

  const pts: Array<{ x: number; y: number }> = [{ x: segments[0].x1Mm, y: segments[0].y1Mm }];
  let perimeterMm = 0;
  for (const s of segments) {
    perimeterMm += s.lengthMm;
    pts.push({ x: s.x2Mm, y: s.y2Mm });
  }

  const first = pts[0];
  const last = pts[pts.length - 1];
  const closureGapMm = Math.round(Math.hypot(last.x - first.x, last.y - first.y) * 10) / 10;
  const isClosed = segments.length >= 3 && closureGapMm <= 25.0;

  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  for (const p of pts) {
    if (p.x < minX) minX = p.x;
    if (p.x > maxX) maxX = p.x;
    if (p.y < minY) minY = p.y;
    if (p.y > maxY) maxY = p.y;
  }

  // Shoelace polygon area & centroid (using implicit closure to origin when >= 3 walls)
  let signedArea2 = 0;
  let cxAcc = 0;
  let cyAcc = 0;
  const poly = isClosed ? pts.slice(0, -1) : pts;
  if (poly.length >= 3) {
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i];
      const b = poly[(i + 1) % poly.length];
      const cross = a.x * b.y - b.x * a.y;
      signedArea2 += cross;
      cxAcc += (a.x + b.x) * cross;
      cyAcc += (a.y + b.y) * cross;
    }
  }
  const areaMm2 = Math.abs(signedArea2) * 0.5;
  const areaM2 = Math.round((areaMm2 / 1_000_000) * 1000) / 1000;
  const centroidX = Math.abs(signedArea2) > 1e-3 ? cxAcc / (3 * signedArea2) : (minX + maxX) * 0.5;
  const centroidY = Math.abs(signedArea2) > 1e-3 ? cyAcc / (3 * signedArea2) : (minY + maxY) * 0.5;

  return {
    segmentCount: segments.length,
    perimeterMm: Math.round(perimeterMm * 10) / 10,
    areaM2,
    closureGapMm,
    isClosed,
    bboxMinX: minX,
    bboxMaxX: maxX,
    bboxMinY: minY,
    bboxMaxY: maxY,
    widthMm: Math.round((maxX - minX) * 10) / 10,
    heightMm: Math.round((maxY - minY) * 10) / 10,
    centroidX,
    centroidY,
  };
}

export function calcQuickGeometry(segments: WallSegment[]): {
  areaM2: number | null;
  volumeM3: number | null;
  pythagorasHeightMm: number | null;
} {
  const n = segments.length;
  const areaM2 =
    n >= 2
      ? Math.round((segments[n - 2].lengthMm / 1000) * (segments[n - 1].lengthMm / 1000) * 1000) / 1000
      : null;
  const volumeM3 =
    n >= 3
      ? Math.round(
          (segments[n - 3].lengthMm / 1000) *
            (segments[n - 2].lengthMm / 1000) *
            (segments[n - 1].lengthMm / 1000) *
            1000,
        ) / 1000
      : null;

  let pythagorasHeightMm: number | null = null;
  if (n >= 2) {
    const a = segments[n - 2].lengthMm;
    const b = segments[n - 1].lengthMm;
    const hyp = Math.max(a, b);
    const leg = Math.min(a, b);
    if (hyp > leg + 1) {
      pythagorasHeightMm = Math.round(Math.sqrt(hyp * hyp - leg * leg) * 10) / 10;
    }
  }
  return { areaM2, volumeM3, pythagorasHeightMm };
}

function escapeXml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/** Generate a standalone, publication-grade annotated 2D SVG floor plan with mm dimension lines. */
export function exportFloorPlanSvg(
  segments: WallSegment[],
  roomName: string,
  unit: DisplayUnit = 'mm',
): string {
  const metrics = computeFloorPlanMetrics(segments);
  const svgW = 1000;
  const svgH = 720;
  const padX = 110;
  const padTop = 95;
  const padBottom = 115;

  const drawW = svgW - padX * 2;
  const drawH = svgH - padTop - padBottom;
  const spanX = Math.max(metrics.widthMm, 500);
  const spanY = Math.max(metrics.heightMm, 500);
  const scale = Math.min(drawW / spanX, drawH / spanY);

  const offsetX = padX + (drawW - spanX * scale) * 0.5 - metrics.bboxMinX * scale;
  const offsetY = padTop + (drawH - spanY * scale) * 0.5 - metrics.bboxMinY * scale;

  const tx = (x: number): number => Math.round((x * scale + offsetX) * 10) / 10;
  const ty = (y: number): number => Math.round((y * scale + offsetY) * 10) / 10;

  const polyPts =
    segments.length > 0
      ? [{ x: segments[0].x1Mm, y: segments[0].y1Mm }, ...segments.map((s) => ({ x: s.x2Mm, y: s.y2Mm }))]
      : [];

  const polyAttr = polyPts.map((p) => `${tx(p.x)},${ty(p.y)}`).join(' ');

  const wallMarkup: string[] = [];
  for (const s of segments) {
    const x1 = tx(s.x1Mm);
    const y1 = ty(s.y1Mm);
    const x2 = tx(s.x2Mm);
    const y2 = ty(s.y2Mm);
    const dx = x2 - x1;
    const dy = y2 - y1;
    const segLenPx = Math.hypot(dx, dy) || 1;
    // Outward normal for dimension line offset
    const nx = dy / segLenPx;
    const ny = -dx / segLenPx;
    const dimOff = 24;
    const dx1 = x1 + nx * dimOff;
    const dy1 = y1 + ny * dimOff;
    const dx2 = x2 + nx * dimOff;
    const dy2 = y2 + ny * dimOff;
    const mx = (dx1 + dx2) * 0.5;
    const my = (dy1 + dy2) * 0.5;

    const primaryLabel = `${Math.round(s.lengthMm)} mm`;
    const subLabel = unit === 'mm' ? `${(s.lengthMm / 1000).toFixed(2)} m` : formatDistance(s.lengthMm, unit);
    const wallStroke = s.autoClosed ? '#f97316' : '#0f172a';
    const dashAttr = s.autoClosed ? ' stroke-dasharray="8 5"' : '';

    wallMarkup.push(`
      <g class="wall-seg">
        <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${wallStroke}" stroke-width="5" stroke-linecap="round"${dashAttr} />
        <line x1="${x1}" y1="${y1}" x2="${dx1.toFixed(1)}" y2="${dy1.toFixed(1)}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3" />
        <line x1="${x2}" y1="${y2}" x2="${dx2.toFixed(1)}" y2="${dy2.toFixed(1)}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3" />
        <line x1="${dx1.toFixed(1)}" y1="${dy1.toFixed(1)}" x2="${dx2.toFixed(1)}" y2="${dy2.toFixed(1)}" stroke="#0284c7" stroke-width="1.5" marker-start="url(#tick)" marker-end="url(#tick)" />
        <rect x="${(mx - 44).toFixed(1)}" y="${(my - 13).toFixed(1)}" width="88" height="24" rx="4" fill="#ffffff" stroke="#cbd5e1" stroke-width="1" />
        <text x="${mx.toFixed(1)}" y="${(my + 3).toFixed(1)}" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11.5" font-weight="700" fill="#0f172a">${escapeXml(primaryLabel)}</text>
        <text x="${mx.toFixed(1)}" y="${(my + 22).toFixed(1)}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="9.5" fill="#64748b">${escapeXml(s.label)} (${escapeXml(subLabel)})</text>
      </g>`);
  }

  const vertexMarkup = polyPts
    .map(
      (p, idx) =>
        `<circle cx="${tx(p.x)}" cy="${ty(p.y)}" r="4.5" fill="#ffffff" stroke="#f97316" stroke-width="2.2" />` +
        `<text x="${tx(p.x) + 7}" y="${ty(p.y) - 7}" font-family="ui-monospace, monospace" font-size="10" fill="#475569">P${idx}</text>`,
    )
    .join('\n');

  const fillMarkup =
    segments.length >= 3
      ? `<polygon points="${polyAttr}" fill="rgba(14, 165, 233, 0.10)" stroke="none" />` +
        `<text x="${tx(metrics.centroidX)}" y="${ty(metrics.centroidY) - 6}" text-anchor="middle" font-family="system-ui, sans-serif" font-size="22" font-weight="800" fill="#0369a1">${metrics.areaM2.toFixed(2)} m²</text>` +
        `<text x="${tx(metrics.centroidX)}" y="${ty(metrics.centroidY) + 15}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="12" fill="#475569">Perimeter ${(metrics.perimeterMm / 1000).toFixed(2)} m (${Math.round(metrics.perimeterMm)} mm)</text>`
      : '';

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${svgW} ${svgH}" width="${svgW}" height="${svgH}">
  <defs>
    <pattern id="grid" width="25" height="25" patternUnits="userSpaceOnUse">
      <path d="M 25 0 L 0 0 0 25" fill="none" stroke="#e2e8f0" stroke-width="0.8" />
    </pattern>
    <marker id="tick" viewBox="0 0 8 8" refX="4" refY="4" markerWidth="6" markerHeight="6" orient="auto">
      <circle cx="4" cy="4" r="2.2" fill="#0284c7" />
    </marker>
  </defs>
  <rect width="${svgW}" height="${svgH}" fill="#f8fafc" />
  <rect x="24" y="24" width="${svgW - 48}" height="${svgH - 48}" fill="url(#grid)" stroke="#cbd5e1" stroke-width="1.5" rx="8" />
  <g transform="translate(42, 54)">
    <text x="0" y="0" font-family="system-ui, sans-serif" font-size="18" font-weight="800" fill="#0f172a">LaserTape Mini — 2D Floor Plan Sketch: ${escapeXml(roomName)}</text>
    <text x="0" y="19" font-family="ui-monospace, monospace" font-size="11" fill="#64748b">MIT Open-Source ToF Distance Meter &amp; Digital Level | Scale 1 px = ${(1 / scale).toFixed(1)} mm | Dimensions in mm</text>
  </g>
  ${fillMarkup}
  ${wallMarkup.join('\n')}
  ${vertexMarkup}
  <g transform="translate(42, ${svgH - 42})">
    <text x="0" y="0" font-family="ui-monospace, monospace" font-size="11.5" fill="#334155">Walls: ${metrics.segmentCount} | Area: ${metrics.areaM2.toFixed(2)} m² | Perimeter: ${Math.round(metrics.perimeterMm)} mm | Span: ${Math.round(metrics.widthMm)} × ${Math.round(metrics.heightMm)} mm | Closure Gap: ${metrics.closureGapMm.toFixed(1)} mm</text>
  </g>
</svg>
`;
}

export function exportMeasurementsCsv(segments: WallSegment[], roomName: string): string {
  const header = [
    'id',
    'room',
    'label',
    'length_mm',
    'length_m',
    'angle_deg',
    'datum',
    'pitch_deg',
    'roll_deg',
    'level_locked',
    'x1_mm',
    'y1_mm',
    'x2_mm',
    'y2_mm',
    'timestamp_iso',
  ];
  const esc = (v: string | number | boolean): string => {
    const s = String(v);
    return s.includes(',') || s.includes('"') || s.includes('\n') ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const rows = segments.map((s) =>
    [
      s.id,
      roomName,
      s.label,
      s.lengthMm.toFixed(1),
      (s.lengthMm / 1000).toFixed(4),
      s.angleDeg.toFixed(1),
      s.datum,
      s.pitchDeg.toFixed(1),
      s.rollDeg.toFixed(1),
      s.levelLocked,
      s.x1Mm.toFixed(1),
      s.y1Mm.toFixed(1),
      s.x2Mm.toFixed(1),
      s.y2Mm.toFixed(1),
      s.timestampIso,
    ]
      .map(esc)
      .join(','),
  );
  return [header.join(','), ...rows].join('\n') + '\n';
}
