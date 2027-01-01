import type { SmdPackageId } from '../types';

export interface SmdPackageMeta {
  id: SmdPackageId;
  nameEn: string;
  nameZh: string;
  defaultPart: string;
  defaultSub: string;
  dimsMm: string;
}

export const SMD_PACKAGES: readonly SmdPackageMeta[] = [
  { id: 'res_0603', nameEn: '0603 Resistor', nameZh: '0603 贴片电阻', defaultPart: '10kΩ 1%', defaultSub: '0603 · 1/10W', dimsMm: '1.6×0.8mm' },
  { id: 'cap_0603', nameEn: '0603 MLCC Cap', nameZh: '0603 贴片电容', defaultPart: '100nF 50V', defaultSub: '0603 · X7R', dimsMm: '1.6×0.8mm' },
  { id: 'res_0402', nameEn: '0402 Resistor', nameZh: '0402 微型电阻', defaultPart: '4.7kΩ 1%', defaultSub: '0402 · 1/16W', dimsMm: '1.0×0.5mm' },
  { id: 'cap_0805', nameEn: '0805 MLCC Cap', nameZh: '0805 贴片电容', defaultPart: '10µF 16V', defaultSub: '0805 · X5R', dimsMm: '2.0×1.25mm' },
  { id: 'res_1206', nameEn: '1206 Power Res', nameZh: '1206 功率电阻', defaultPart: '0.22Ω 1%', defaultSub: '1206 · 1/4W', dimsMm: '3.2×1.6mm' },
  { id: 'led_0603', nameEn: '0603 SMD LED', nameZh: '0603 贴片发光管', defaultPart: 'LED SEAFOAM', defaultSub: '0603 · 20mA', dimsMm: '1.6×0.8mm' },
  { id: 'diode_sod123', nameEn: 'SOD-123 Diode', nameZh: 'SOD-123 二极管', defaultPart: '1N5819W', defaultSub: 'SOD-123 · 40V', dimsMm: '2.7×1.6mm' },
  { id: 'sot23', nameEn: 'SOT-23 MOSFET', nameZh: 'SOT-23 场效应管', defaultPart: '2N7002', defaultSub: 'SOT-23 · 60V', dimsMm: '2.9×1.3mm' },
  { id: 'soic8', nameEn: 'SOIC-8 IC', nameZh: 'SOIC-8 芯片封装', defaultPart: 'TP4056 / AO4407', defaultSub: 'SOIC-8 · 1.27p', dimsMm: '4.9×3.9mm' },
  { id: 'qfn32', nameEn: 'QFN-32 IC', nameZh: 'QFN-32 无引脚封装', defaultPart: 'TPS61088', defaultSub: 'VQFN · 0.5p', dimsMm: '5.0×5.0mm' },
  { id: 'usbc', nameEn: 'USB-C 16P', nameZh: 'USB-C 母座封装', defaultPart: 'TYPE-C 16P', defaultSub: '5V · 5.1k CC', dimsMm: '8.9×7.3mm' },
  { id: 'esp32_s3', nameEn: 'ESP32-S3 Mini', nameZh: 'ESP32-S3 模组', defaultPart: 'ESP32-S3-MINI', defaultSub: 'BLE5 · 8MB', dimsMm: '15.4×20.5mm' },
];

export function drawSmdPackageOnCanvas(
  ctx: CanvasRenderingContext2D,
  pkg: SmdPackageId,
  x: number,
  y: number,
  w: number,
  h: number,
  partLabel: string,
  subLabel: string,
): void {
  ctx.save();
  ctx.strokeStyle = '#000000';
  ctx.fillStyle = '#000000';
  ctx.lineWidth = 2;

  // Outer card frame
  ctx.strokeRect(x + 1, y + 1, w - 2, h - 2);

  // Left icon box (square-ish, ~38% of width)
  const iconBoxW = Math.min(Math.round(w * 0.4), h - 8);
  const ix = x + 6;
  const iy = y + Math.round((h - iconBoxW) / 2);
  const cx = ix + iconBoxW / 2;
  const cy = iy + iconBoxW / 2;
  const s = iconBoxW;

  if (pkg.startsWith('res_') || pkg.startsWith('cap_') || pkg === 'led_0603' || pkg === 'diode_sod123') {
    // 2-terminal SMD chip pad + schematic symbol
    const padW = Math.max(8, Math.round(s * 0.22));
    const padH = Math.round(s * 0.44);
    ctx.fillRect(ix + 2, cy - padH / 2, padW, padH);
    ctx.fillRect(ix + s - padW - 2, cy - padH / 2, padW, padH);
    ctx.strokeRect(ix + padW + 2, cy - padH / 2, s - padW * 2 - 4, padH);

    if (pkg.startsWith('res_')) {
      // Crisp zigzag resistor mark inside body
      ctx.beginPath();
      const bx = ix + padW + 5;
      const bw = s - padW * 2 - 10;
      ctx.moveTo(bx, cy);
      ctx.lineTo(bx + bw * 0.2, cy - 6);
      ctx.lineTo(bx + bw * 0.4, cy + 6);
      ctx.lineTo(bx + bw * 0.6, cy - 6);
      ctx.lineTo(bx + bw * 0.8, cy + 6);
      ctx.lineTo(bx + bw, cy);
      ctx.stroke();
    } else if (pkg.startsWith('cap_')) {
      // Parallel capacitor plates
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx - 4, cy - padH * 0.34);
      ctx.lineTo(cx - 4, cy + padH * 0.34);
      ctx.moveTo(cx + 4, cy - padH * 0.34);
      ctx.lineTo(cx + 4, cy + padH * 0.34);
      ctx.stroke();
    } else {
      // Diode / LED triangle + cathode bar
      ctx.beginPath();
      ctx.moveTo(cx - 6, cy - 7);
      ctx.lineTo(cx - 6, cy + 7);
      ctx.lineTo(cx + 4, cy);
      ctx.closePath();
      ctx.fill();
      ctx.fillRect(cx + 5, cy - 7, 3, 14);
      if (pkg === 'led_0603') {
        ctx.beginPath();
        ctx.moveTo(cx, cy - 11);
        ctx.lineTo(cx + 6, cy - 17);
        ctx.moveTo(cx + 5, cy - 10);
        ctx.lineTo(cx + 11, cy - 16);
        ctx.stroke();
      }
    }
  } else if (pkg === 'sot23') {
    const bw = s * 0.56;
    const bh = s * 0.36;
    ctx.strokeRect(cx - bw / 2, cy - bh / 2, bw, bh);
    ctx.fillRect(cx - 4, cy - bh / 2 - 8, 8, 8);
    ctx.fillRect(cx - bw / 2 + 3, cy + bh / 2, 8, 8);
    ctx.fillRect(cx + bw / 2 - 11, cy + bh / 2, 8, 8);
  } else if (pkg === 'soic8') {
    const bw = s * 0.5;
    const bh = s * 0.68;
    ctx.strokeRect(cx - bw / 2, cy - bh / 2, bw, bh);
    ctx.beginPath();
    ctx.arc(cx - bw / 2 + 5, cy - bh / 2 + 5, 2.5, 0, Math.PI * 2);
    ctx.fill();
    for (let i = 0; i < 4; i++) {
      const py = cy - bh / 2 + 4 + i * ((bh - 12) / 3);
      ctx.fillRect(cx - bw / 2 - 8, py, 8, 4);
      ctx.fillRect(cx + bw / 2, py, 8, 4);
    }
  } else if (pkg === 'qfn32') {
    const side = s * 0.64;
    ctx.strokeRect(cx - side / 2, cy - side / 2, side, side);
    ctx.fillRect(cx - side * 0.24, cy - side * 0.24, side * 0.48, side * 0.48);
    for (let i = 0; i < 5; i++) {
      const off = -side / 2 + 4 + i * ((side - 11) / 4);
      ctx.fillRect(cx + off, cy - side / 2 - 5, 3, 5);
      ctx.fillRect(cx + off, cy + side / 2, 3, 5);
      ctx.fillRect(cx - side / 2 - 5, cy + off, 5, 3);
      ctx.fillRect(cx + side / 2, cy + off, 5, 3);
    }
  } else if (pkg === 'usbc') {
    const bw = s * 0.78;
    const bh = s * 0.36;
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.roundRect(cx - bw / 2, cy - bh / 2, bw, bh, bh / 2);
    ctx.stroke();
    ctx.fillRect(cx - bw * 0.3, cy - 2, bw * 0.6, 4);
  } else {
    // ESP32-S3 module with RF PCB antenna meander at top
    const bw = s * 0.62;
    const bh = s * 0.78;
    ctx.strokeRect(cx - bw / 2, cy - bh / 2, bw, bh);
    ctx.fillRect(cx - bw / 2 + 3, cy - bh / 2 + bh * 0.28, bw - 6, bh * 0.66);
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 9px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('S3', cx, cy + bh * 0.12);
    ctx.fillStyle = '#000000';
    // Meander antenna trace at top
    ctx.beginPath();
    ctx.moveTo(cx - bw * 0.32, cy - bh / 2 + bh * 0.22);
    ctx.lineTo(cx - bw * 0.32, cy - bh / 2 + 4);
    ctx.lineTo(cx, cy - bh / 2 + 4);
    ctx.lineTo(cx, cy - bh / 2 + bh * 0.2);
    ctx.lineTo(cx + bw * 0.3, cy - bh / 2 + bh * 0.2);
    ctx.lineTo(cx + bw * 0.3, cy - bh / 2 + 4);
    ctx.stroke();
  }

  // Right text metadata
  const tx = ix + iconBoxW + 8;
  const maxTw = Math.max(20, x + w - tx - 6);
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#000000';
  const mainSize = Math.max(12, Math.min(20, Math.round(h * 0.32)));
  ctx.font = `700 ${mainSize}px "DejaVu Sans", "Noto Sans CJK SC", sans-serif`;
  ctx.fillText(partLabel || '10kΩ 1%', tx, y + h * 0.36, maxTw);

  const subSize = Math.max(10, Math.min(14, Math.round(h * 0.22)));
  ctx.font = `600 ${subSize}px monospace`;
  ctx.fillText(subLabel || '0603', tx, y + h * 0.68, maxTw);

  ctx.restore();
}

/**
 * Generate a rich grayscale maker emblem PNG DataURL completely offline
 * so users & E2E tests can preview dithered image import immediately.
 */
export function createSampleMakerImageDataUrl(): string {
  const c = document.createElement('canvas');
  c.width = 160;
  c.height = 120;
  const ctx = c.getContext('2d')!;

  // Smooth radial gradient background to showcase Floyd-Steinberg vs Bayer dithering
  const grad = ctx.createRadialGradient(80, 56, 8, 80, 60, 88);
  grad.addColorStop(0, '#FFFFFF');
  grad.addColorStop(0.55, '#B0B8C0');
  grad.addColorStop(1, '#202830');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 160, 120);

  // Stylized gear & chip emblem
  ctx.save();
  ctx.translate(80, 60);
  ctx.fillStyle = '#111111';
  for (let i = 0; i < 8; i++) {
    ctx.rotate(Math.PI / 4);
    ctx.fillRect(-7, -42, 14, 14);
  }
  ctx.beginPath();
  ctx.arc(0, 0, 32, 0, Math.PI * 2);
  ctx.fill();

  const innerGrad = ctx.createLinearGradient(-22, -22, 22, 22);
  innerGrad.addColorStop(0, '#F5F5F5');
  innerGrad.addColorStop(1, '#666666');
  ctx.fillStyle = innerGrad;
  ctx.beginPath();
  ctx.arc(0, 0, 21, 0, Math.PI * 2);
  ctx.fill();

  ctx.fillStyle = '#111111';
  ctx.font = 'bold 14px monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('086', 0, 1);
  ctx.restore();

  return c.toDataURL('image/png');
}
