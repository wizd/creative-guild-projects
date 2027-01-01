import type { LabelDocument, LabelElement, MediaWidthMm, RasterOutput } from '../types';
import { encodeCode128B } from './code128';
import { generateQrMatrix } from './qrcode';
import { ditherRgbaToMono } from './dithering';
import { drawSmdPackageOnCanvas } from './smdIcons';

export const DPI = 203;
export const DOTS_PER_MM = 8; // 203.2 DPI = 8.0 dots/mm
export const MAX_PRINT_DOTS = 384; // 48 mm print line (FTP-628MCL / PT48D)

export function mediaWidthToDots(widthMm: MediaWidthMm): number {
  const raw = Math.min(MAX_PRINT_DOTS, Math.round(widthMm * DOTS_PER_MM));
  return Math.max(64, Math.floor(raw / 8) * 8);
}

export function heightMmToDots(heightMm: number): number {
  return Math.max(80, Math.min(1200, Math.round(heightMm * DOTS_PER_MM)));
}

const imageCache = new Map<string, HTMLImageElement>();

export function preloadImage(dataUrl: string): Promise<HTMLImageElement | null> {
  if (!dataUrl) return Promise.resolve(null);
  const cached = imageCache.get(dataUrl);
  if (cached && cached.complete) return Promise.resolve(cached);
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      imageCache.set(dataUrl, img);
      resolve(img);
    };
    img.onerror = () => resolve(null);
    img.src = dataUrl;
  });
}

function drawElement(ctx: CanvasRenderingContext2D, el: LabelElement): void {
  ctx.save();
  const cx = el.x + el.width / 2;
  const cy = el.y + el.height / 2;
  if (el.rotation !== 0) {
    ctx.translate(cx, cy);
    ctx.rotate((el.rotation * Math.PI) / 180);
    ctx.translate(-cx, -cy);
  }

  switch (el.type) {
    case 'text': {
      if (el.inverted) {
        ctx.fillStyle = '#000000';
        ctx.beginPath();
        ctx.roundRect(el.x, el.y, el.width, el.height, el.pillRadius);
        ctx.fill();
      }
      ctx.fillStyle = el.inverted ? '#FFFFFF' : '#000000';
      const weight = el.bold ? '700' : '400';
      const style = el.italic ? 'italic' : 'normal';
      ctx.font = `${style} ${weight} ${el.fontSize}px ${el.fontFamily}`;
      ctx.textBaseline = 'middle';
      ctx.textAlign = el.align;

      const lines = (el.text || '').split('\n');
      const lineHeight = el.fontSize * 1.18;
      const startY = el.y + el.height / 2 - ((lines.length - 1) * lineHeight) / 2;
      const padX = el.inverted ? 8 : 2;
      const drawX =
        el.align === 'center'
          ? el.x + el.width / 2
          : el.align === 'right'
            ? el.x + el.width - padX
            : el.x + padX;

      lines.forEach((ln, idx) => {
        ctx.fillText(ln, drawX, startY + idx * lineHeight, Math.max(10, el.width - padX * 2));
      });
      break;
    }

    case 'barcode': {
      const encoded = encodeCode128B(el.value);
      const totalMods = encoded.modules.length;
      const textAreaH = el.showText ? 18 : 0;
      const barH = Math.max(16, el.height - textAreaH - 4);
      const modW = Math.max(1, Math.min(el.barScale, el.width / totalMods));
      const drawnW = totalMods * modW;
      const offsetX = el.x + (el.width - drawnW) / 2;

      ctx.fillStyle = '#000000';
      for (let i = 0; i < totalMods; i++) {
        if (encoded.modules[i]) {
          ctx.fillRect(offsetX + i * modW, el.y + 2, Math.ceil(modW), barH);
        }
      }
      if (el.showText) {
        ctx.font = '600 13px "DejaVu Sans Mono", monospace';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'bottom';
        ctx.fillText(encoded.sanitized, el.x + el.width / 2, el.y + el.height - 1, el.width);
      }
      break;
    }

    case 'qr': {
      const qr = generateQrMatrix(el.value, el.ecLevel);
      const quiet = 2;
      const side = Math.min(el.width, el.height);
      const cell = Math.max(1, Math.floor(side / (qr.size + quiet * 2)));
      const totalPx = cell * (qr.size + quiet * 2);
      const ox = el.x + Math.floor((el.width - totalPx) / 2) + quiet * cell;
      const oy = el.y + Math.floor((el.height - totalPx) / 2) + quiet * cell;

      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(el.x, el.y, el.width, el.height);
      ctx.fillStyle = '#000000';
      for (let r = 0; r < qr.size; r++) {
        for (let c = 0; c < qr.size; c++) {
          if (qr.modules[r * qr.size + c]) {
            ctx.fillRect(ox + c * cell, oy + r * cell, cell, cell);
          }
        }
      }
      break;
    }

    case 'smd': {
      drawSmdPackageOnCanvas(
        ctx,
        el.packageId,
        el.x,
        el.y,
        el.width,
        el.height,
        el.partLabel,
        el.subLabel,
      );
      break;
    }

    case 'image': {
      const img = imageCache.get(el.dataUrl);
      const iw = Math.max(8, Math.round(el.width));
      const ih = Math.max(8, Math.round(el.height));
      if (img && img.complete && img.naturalWidth > 0) {
        const tmp = document.createElement('canvas');
        tmp.width = iw;
        tmp.height = ih;
        const tctx = tmp.getContext('2d')!;
        tctx.fillStyle = '#FFFFFF';
        tctx.fillRect(0, 0, iw, ih);
        tctx.drawImage(img, 0, 0, iw, ih);
        const imgData = tctx.getImageData(0, 0, iw, ih);
        const mono = ditherRgbaToMono(
          imgData.data,
          iw,
          ih,
          el.dither,
          el.threshold,
          el.contrast,
          el.invert,
        );
        const outData = tctx.createImageData(iw, ih);
        for (let i = 0; i < mono.length; i++) {
          const v = mono[i] ? 0 : 255;
          outData.data[i * 4] = v;
          outData.data[i * 4 + 1] = v;
          outData.data[i * 4 + 2] = v;
          outData.data[i * 4 + 3] = 255;
        }
        tctx.putImageData(outData, 0, 0);
        ctx.drawImage(tmp, el.x, el.y);
      } else {
        ctx.strokeStyle = '#000000';
        ctx.strokeRect(el.x, el.y, el.width, el.height);
      }
      break;
    }

    case 'shape': {
      ctx.strokeStyle = '#000000';
      ctx.lineWidth = el.strokeWidth;
      if (el.shape === 'rect') {
        ctx.beginPath();
        ctx.roundRect(el.x + 1, el.y + 1, el.width - 2, el.height - 2, el.cornerRadius);
        ctx.stroke();
      } else {
        if (el.shape === 'dashed') {
          ctx.setLineDash([4, 4]);
        }
        ctx.beginPath();
        ctx.moveTo(el.x, el.y + el.height / 2);
        ctx.lineTo(el.x + el.width, el.y + el.height / 2);
        ctx.stroke();
      }
      break;
    }
  }

  ctx.restore();
}

export function rasterizeDocument(doc: LabelDocument): RasterOutput {
  const widthDots = mediaWidthToDots(doc.mediaWidthMm);
  const widthBytes = widthDots / 8;
  const heightDots = heightMmToDots(doc.labelHeightMm);

  const canvas = document.createElement('canvas');
  canvas.width = widthDots;
  canvas.height = heightDots;
  const ctx = canvas.getContext('2d', { willReadFrequently: true })!;
  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, widthDots, heightDots);

  for (const el of doc.elements) {
    drawElement(ctx, el);
  }

  const rgba = ctx.getImageData(0, 0, widthDots, heightDots).data;
  const bitmap = new Uint8Array(widthBytes * heightDots);
  const lineZonePhases: number[] = new Array(heightDots);

  let totalBlackDots = 0;
  let maxLineDots = 0;
  let peakStrobePhases = 0;
  let totalTimeUs = 0;

  for (let y = 0; y < heightDots; y++) {
    const groupDots = [0, 0, 0, 0, 0, 0];
    let rowDots = 0;

    for (let x = 0; x < widthDots; x++) {
      const p = (y * widthDots + x) * 4;
      const lum = 0.299 * rgba[p] + 0.587 * rgba[p + 1] + 0.114 * rgba[p + 2];
      if (lum < 140) {
        bitmap[y * widthBytes + (x >> 3)] |= 0x80 >> (x & 7);
        rowDots++;
        const grp = Math.min(5, Math.floor(x / 64));
        groupDots[grp]++;
      }
    }

    totalBlackDots += rowDots;
    if (rowDots > maxLineDots) maxLineDots = rowDots;

    // Mirror firmware thermal_planner.c greedy bin-packing @ 128 dots/phase
    let phases = 0;
    let cur = 0;
    for (let g = 0; g < 6; g++) {
      if (groupDots[g] === 0) continue;
      if (cur > 0 && cur + groupDots[g] > 128) {
        phases++;
        cur = 0;
      }
      cur += groupDots[g];
    }
    if (cur > 0) phases++;
    lineZonePhases[y] = phases;
    if (phases > peakStrobePhases) peakStrobePhases = phases;

    // Stepper advance (2.6 ms/line) + strobe phases (~1.15 ms/phase)
    totalTimeUs += 2600 + phases * (550 + doc.darkness * 60 + 250);
  }

  return {
    widthDots,
    widthBytes,
    heightDots,
    bitmap,
    totalBlackDots,
    fillPercent: (totalBlackDots / (widthDots * heightDots)) * 100,
    maxLineDots,
    peakStrobePhases,
    lineZonePhases,
    estimatedPrintMs: Math.round(totalTimeUs / 1000),
  };
}
