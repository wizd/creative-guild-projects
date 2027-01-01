/**
 * Lightweight deterministic 3D isometric renderer for the SolarAlert Radio
 * rugged enclosure (134x76x44mm charcoal ABS + safety-orange TPU bumpers/handle
 * + 6V solar panel + 40mm speaker + OLED + telescopic antenna + 1W spotlight).
 */

interface Vec3 {
  x: number;
  y: number;
  z: number;
}

interface BoxSpec {
  cx: number;
  cy: number;
  cz: number;
  w: number;
  h: number;
  d: number;
  color: string;
}

function shadeHex(hex: string, factor: number): string {
  const n = parseInt(hex.slice(1), 16);
  const r = Math.min(255, Math.max(0, Math.round(((n >> 16) & 255) * factor)));
  const g = Math.min(255, Math.max(0, Math.round(((n >> 8) & 255) * factor)));
  const b = Math.min(255, Math.max(0, Math.round((n & 255) * factor)));
  return `rgb(${r},${g},${b})`;
}

export function drawEnclosurePreview(
  canvas: HTMLCanvasElement,
  yawDeg: number,
  options: { sosActive: boolean; alertActive: boolean; antennaExtended: boolean; freqLabel: string },
): void {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(300, Math.round(rect.width));
  const height = Math.max(200, Math.round(rect.height));
  if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
    canvas.width = width * dpr;
    canvas.height = height * dpr;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, width, height);

  const yaw = (yawDeg * Math.PI) / 180;
  const pitch = (-18 * Math.PI) / 180;
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);

  const scale = Math.min(width / 235, height / 155);
  const ox = width * 0.5;
  const oy = height * 0.58;

  const project = (p: Vec3) => {
    const x1 = p.x * cy - p.z * sy;
    const z1 = p.x * sy + p.z * cy;
    const y2 = p.y * cp - z1 * sp;
    const z2 = p.y * sp + z1 * cp;
    return { x: ox + x1 * scale, y: oy - y2 * scale, z: z2 };
  };

  const boxes: BoxSpec[] = [
    // Main rugged body (134x76x44mm)
    { cx: 0, cy: 0, cz: 0, w: 132, h: 74, d: 42, color: '#27303c' },
    // 4 Safety-Orange TPU corner bumpers
    { cx: -61, cy: 32, cz: 0, w: 20, h: 20, d: 46, color: '#f95b17' },
    { cx: 61, cy: 32, cz: 0, w: 20, h: 20, d: 46, color: '#f95b17' },
    { cx: -61, cy: -32, cz: 0, w: 20, h: 20, d: 46, color: '#f95b17' },
    { cx: 61, cy: -32, cz: 0, w: 20, h: 20, d: 46, color: '#f95b17' },
    // Top integrated carry handle
    { cx: -38, cy: 48, cz: 0, w: 12, h: 22, d: 15, color: '#f95b17' },
    { cx: 38, cy: 48, cz: 0, w: 12, h: 22, d: 15, color: '#f95b17' },
    { cx: 0, cy: 58, cz: 0, w: 88, h: 11, d: 17, color: '#f95b17' },
    // Back monocrystalline 6V solar panel
    { cx: 0, cy: 0, cz: -22.5, w: 94, h: 54, d: 2, color: '#143874' },
    // Front 40mm speaker grille bezel
    { cx: -30, cy: -2, cz: 22, w: 42, h: 42, d: 2.5, color: '#1c232d' },
    // OLED screen glass
    { cx: 14, cy: 14, cz: 22, w: 32, h: 18, d: 2, color: options.alertActive ? '#4a0d12' : '#08202c' },
    // Rotary tuning dial
    { cx: 44, cy: -14, cz: 26, w: 16, h: 16, d: 10, color: '#b4bcc8' },
    // SOS red button
    { cx: -1, cy: -16, cz: 23, w: 8, h: 8, d: 4, color: options.sosActive ? '#ff2c2c' : '#c91c22' },
    // Right-side 1W spotlight bezel
    { cx: 69, cy: 10, cz: 0, w: 6, h: 18, d: 18, color: '#c4ccd6' },
  ];

  if (options.antennaExtended) {
    boxes.push({ cx: 54, cy: 76, cz: -8, w: 3.2, h: 78, d: 3.2, color: '#cbd5e1' });
  }

  const faces: { pts: { x: number; y: number }[]; depth: number; fill: string }[] = [];
  const faceDefs: { idx: number[]; shade: number }[] = [
    { idx: [0, 1, 2, 3], shade: 0.72 }, // back -Z
    { idx: [4, 5, 6, 7], shade: 1.05 }, // front +Z
    { idx: [0, 1, 5, 4], shade: 0.62 }, // bottom -Y
    { idx: [3, 2, 6, 7], shade: 1.18 }, // top +Y
    { idx: [0, 3, 7, 4], shade: 0.82 }, // left -X
    { idx: [1, 2, 6, 5], shade: 0.92 }, // right +X
  ];

  for (const b of boxes) {
    const hw = b.w / 2;
    const hh = b.h / 2;
    const hd = b.d / 2;
    const v: Vec3[] = [
      { x: b.cx - hw, y: b.cy - hh, z: b.cz - hd },
      { x: b.cx + hw, y: b.cy - hh, z: b.cz - hd },
      { x: b.cx + hw, y: b.cy + hh, z: b.cz - hd },
      { x: b.cx - hw, y: b.cy + hh, z: b.cz - hd },
      { x: b.cx - hw, y: b.cy - hh, z: b.cz + hd },
      { x: b.cx + hw, y: b.cy - hh, z: b.cz + hd },
      { x: b.cx + hw, y: b.cy + hh, z: b.cz + hd },
      { x: b.cx - hw, y: b.cy + hh, z: b.cz + hd },
    ];
    const pv = v.map(project);
    for (const fd of faceDefs) {
      const pts = fd.idx.map((i) => pv[i]);
      const depth = pts.reduce((acc, pt) => acc + pt.z, 0) / 4;
      faces.push({ pts, depth, fill: shadeHex(b.color, fd.shade) });
    }
  }

  faces.sort((a, b) => a.depth - b.depth);
  for (const f of faces) {
    ctx.beginPath();
    ctx.moveTo(f.pts[0].x, f.pts[0].y);
    for (let i = 1; i < f.pts.length; i++) ctx.lineTo(f.pts[i].x, f.pts[i].y);
    ctx.closePath();
    ctx.fillStyle = f.fill;
    ctx.fill();
    ctx.strokeStyle = 'rgba(0,0,0,0.22)';
    ctx.lineWidth = 0.7;
    ctx.stroke();
  }

  // HUD caption
  ctx.fillStyle = 'rgba(147, 161, 181, 0.9)';
  ctx.font = '11px ui-monospace, SFMono-Regular, monospace';
  ctx.fillText(`3D CAD PREVIEW · 134×76×44mm · ${options.freqLabel}`, 12, height - 10);
}
