import { BUILTIN_ICONS } from '../data/presets';
import type { KeyConfig } from '../types';
import { buildIconRleFrame, rgbaToRgb565 } from './streamkeyProtocol';

export const ICON_DIM = 72;

export async function renderKeyToRgb565(key: KeyConfig): Promise<Uint16Array> {
  const canvas = document.createElement('canvas');
  canvas.width = ICON_DIM;
  canvas.height = ICON_DIM;
  const ctx = canvas.getContext('2d');
  if (!ctx) return new Uint16Array(ICON_DIM * ICON_DIM);

  const grad = ctx.createLinearGradient(0, 0, ICON_DIM, ICON_DIM);
  grad.addColorStop(0, key.visual.bgStart);
  grad.addColorStop(1, key.visual.bgEnd);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, ICON_DIM, ICON_DIM);

  // Subtle accent inner frame matching Phase 1 illuminated keycap look
  ctx.strokeStyle = key.visual.accentColor;
  ctx.lineWidth = 2;
  ctx.strokeRect(2, 2, ICON_DIM - 4, ICON_DIM - 4);

  if (key.visual.iconType === 'image' && key.visual.iconValue) {
    await new Promise<void>((resolve) => {
      const img = new Image();
      img.onload = () => {
        const size = key.visual.showLabel ? 42 : 54;
        const offset = (ICON_DIM - size) / 2;
        ctx.drawImage(img, offset, key.visual.showLabel ? 8 : offset, size, size);
        resolve();
      };
      img.onerror = () => resolve();
      img.src = key.visual.iconValue;
    });
  } else if (key.visual.iconType === 'emoji') {
    ctx.font = '30px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(key.visual.iconValue, ICON_DIM / 2, key.visual.showLabel ? 29 : 36);
  } else {
    const preset = BUILTIN_ICONS.find((ic) => ic.id === key.visual.iconValue) ?? BUILTIN_ICONS[0];
    ctx.save();
    ctx.translate(ICON_DIM / 2, key.visual.showLabel ? 29 : 36);
    ctx.scale(0.58, 0.58);
    ctx.translate(-36, -36);
    ctx.fillStyle = key.visual.accentColor;
    const p2d = new Path2D(preset.svgPath);
    ctx.fill(p2d);
    ctx.restore();
  }

  if (key.visual.showLabel && key.visual.label) {
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 10px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'bottom';
    ctx.fillText(key.visual.label.slice(0, 8), ICON_DIM / 2, ICON_DIM - 5);
  }

  const imgData = ctx.getImageData(0, 0, ICON_DIM, ICON_DIM).data;
  const pixels = new Uint16Array(ICON_DIM * ICON_DIM);
  for (let i = 0; i < pixels.length; i++) {
    const idx = i * 4;
    pixels[i] = rgbaToRgb565(imgData[idx], imgData[idx + 1], imgData[idx + 2]);
  }
  return pixels;
}

export async function encodeKeyIconPacket(pageId: number, keyIdx: number, key: KeyConfig, seq: number) {
  const pixels = await renderKeyToRgb565(key);
  return buildIconRleFrame(pageId, keyIdx, ICON_DIM, ICON_DIM, pixels, seq);
}
