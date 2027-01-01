import type { LedNode, Rgb, StudioState } from '../core/types.ts';

export class WallCanvas {
  private canvas: HTMLCanvasElement;
  private ctx: CanvasRenderingContext2D;
  private offscreen: HTMLCanvasElement;
  private offCtx: CanvasRenderingContext2D;
  private imgData: ImageData;
  readonly sampleW = 96;
  readonly sampleH = 54;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('2D context unavailable');
    this.ctx = ctx;

    this.offscreen = document.createElement('canvas');
    this.offscreen.width = this.sampleW;
    this.offscreen.height = this.sampleH;
    const offCtx = this.offscreen.getContext('2d');
    if (!offCtx) throw new Error('Offscreen 2D context unavailable');
    this.offCtx = offCtx;
    this.imgData = offCtx.createImageData(this.sampleW, this.sampleH);
  }

  getSampleBuffer(): Uint8ClampedArray {
    return this.imgData.data;
  }

  commitSampleBuffer(): void {
    this.offCtx.putImageData(this.imgData, 0, 0);
  }

  /** Capture from live video element if user enabled browser screen share */
  drawVideoToSample(video: HTMLVideoElement): Uint8ClampedArray {
    this.offCtx.drawImage(video, 0, 0, this.sampleW, this.sampleH);
    const frame = this.offCtx.getImageData(0, 0, this.sampleW, this.sampleH);
    this.imgData.data.set(frame.data);
    return this.imgData.data;
  }

  render(state: StudioState, nodes: LedNode[], displayPixels: Rgb[], isLiveVideo: boolean): void {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = this.canvas.getBoundingClientRect();
    const cssW = Math.max(320, Math.round(rect.width));
    const cssH = Math.max(220, Math.round(rect.height));
    const targetW = Math.round(cssW * dpr);
    const targetH = Math.round(cssH * dpr);
    if (this.canvas.width !== targetW || this.canvas.height !== targetH) {
      this.canvas.width = targetW;
      this.canvas.height = targetH;
    }

    const ctx = this.ctx;
    ctx.save();
    ctx.scale(dpr, dpr);

    // 1. Dark studio wall background with subtle radial vignette
    const wallBg = ctx.createRadialGradient(cssW * 0.5, cssH * 0.48, 20, cssW * 0.5, cssH * 0.5, cssW * 0.72);
    wallBg.addColorStop(0, '#161b26');
    wallBg.addColorStop(1, '#090c12');
    ctx.fillStyle = wallBg;
    ctx.fillRect(0, 0, cssW, cssH);

    // Subtle matte wall vertical rib grid
    ctx.strokeStyle = 'rgba(255,255,255,0.025)';
    ctx.lineWidth = 1;
    for (let x = 24; x < cssW; x += 28) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, cssH);
      ctx.stroke();
    }

    // 2. Virtual 16:9 monitor/TV placement centered with generous wall halo margins
    const maxScreenW = cssW * 0.64;
    const maxScreenH = cssH * 0.62;
    let screenW = maxScreenW;
    let screenH = screenW * (9 / 16);
    if (screenH > maxScreenH) {
      screenH = maxScreenH;
      screenW = screenH * (16 / 9);
    }
    const sx = (cssW - screenW) / 2;
    const sy = (cssH - screenH) / 2 - 4;

    // 3. Realistic 45-degree inclined-rail ambient wall bleed (additive radial blooms)
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    const throwDist = Math.min(cssW, cssH) * 0.085;
    const bloomRadius = Math.min(cssW, cssH) * 0.24;
    const energyGain = Math.min(1, 34 / Math.max(18, nodes.length)) * 0.56 + 0.14;

    for (let i = 0; i < nodes.length; i++) {
      const node = nodes[i];
      const col = displayPixels[i];
      if (!col || (col.r === 0 && col.g === 0 && col.b === 0)) continue;

      const gx = sx + node.nx * screenW + node.dx * throwDist;
      const gy = sy + node.ny * screenH + node.dy * throwDist;

      const grad = ctx.createRadialGradient(gx, gy, 2, gx, gy, bloomRadius);
      grad.addColorStop(0, `rgba(${col.r},${col.g},${col.b},${(0.46 * energyGain).toFixed(3)})`);
      grad.addColorStop(0.42, `rgba(${col.r},${col.g},${col.b},${(0.20 * energyGain).toFixed(3)})`);
      grad.addColorStop(1, `rgba(${col.r},${col.g},${col.b},0)`);
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(gx, gy, bloomRadius, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // 4. Desk surface silhouette + subtle reflection underneath TV
    const deskY = sy + screenH + Math.min(46, cssH * 0.11);
    if (deskY < cssH - 8) {
      const deskGrad = ctx.createLinearGradient(0, deskY, 0, cssH);
      deskGrad.addColorStop(0, '#131823');
      deskGrad.addColorStop(1, '#090b10');
      ctx.fillStyle = deskGrad;
      ctx.fillRect(0, deskY, cssW, cssH - deskY);
      ctx.strokeStyle = 'rgba(255,255,255,0.07)';
      ctx.beginPath();
      ctx.moveTo(0, deskY);
      ctx.lineTo(cssW, deskY);
      ctx.stroke();

      // Monitor stand neck
      ctx.fillStyle = '#1b2230';
      ctx.fillRect(cssW / 2 - 14, sy + screenH + 6, 28, deskY - (sy + screenH + 6));
      ctx.fillStyle = '#252f42';
      ctx.fillRect(cssW / 2 - 64, deskY - 5, 128, 7);
    }

    // 5. Display chassis bezel & drop shadow
    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,0.85)';
    ctx.shadowBlur = 24;
    ctx.shadowOffsetY = 8;
    ctx.fillStyle = '#0d1017';
    this.roundRect(ctx, sx - 6, sy - 6, screenW + 12, screenH + 12, 8);
    ctx.fill();
    ctx.restore();

    // 6. Inner screen content
    ctx.save();
    this.roundRect(ctx, sx, sy, screenW, screenH, 4);
    ctx.clip();

    if (state.tab === 'sync') {
      ctx.imageSmoothingEnabled = true;
      ctx.drawImage(this.offscreen, sx, sy, screenW, screenH);
      // Optional edge sample depth overlay
      if (state.showSampleZones) {
        const dW = screenW * (state.sampleDepthPct / 100);
        const dH = screenH * (state.sampleDepthPct / 100);
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.72)';
        ctx.setLineDash([5, 4]);
        ctx.lineWidth = 1.2;
        ctx.strokeRect(sx + dW, sy + dH, screenW - dW * 2, screenH - dH * 2);
        ctx.setLineDash([]);
      }
    } else {
      // Dark standby cinema screen when running PC-free RGBIC or Standalone mode
      const scrGrad = ctx.createLinearGradient(sx, sy, sx + screenW, sy + screenH);
      scrGrad.addColorStop(0, '#0f1420');
      scrGrad.addColorStop(1, '#090d16');
      ctx.fillStyle = scrGrad;
      ctx.fillRect(sx, sy, screenW, screenH);

      ctx.fillStyle = 'rgba(226, 232, 240, 0.88)';
      ctx.font = '600 15px system-ui, -apple-system, sans-serif';
      ctx.textAlign = 'center';
      const title = state.tab === 'segments'
        ? (state.lang === 'zh' ? 'RGBIC 分段渐变独立模式' : 'RGBIC Custom Gradient Segments')
        : (state.lang === 'zh' ? 'ESP32-S3 无电脑独立灯效模式' : 'Standalone PC-Free Controller Mode');
      ctx.fillText(title, sx + screenW / 2, sy + screenH / 2 - 6);
      ctx.fillStyle = 'rgba(148, 163, 184, 0.75)';
      ctx.font = '12px ui-monospace, SFMono-Regular, monospace';
      ctx.fillText(
        `${nodes.length} LEDs · ${state.stripType === 'SK6812_GRBW' ? 'SK6812 RGBW' : 'WS2812B GRB'} · RMT DMA 60 FPS`,
        sx + screenW / 2,
        sy + screenH / 2 + 16,
      );
    }

    // Subtle top-left badge inside display
    ctx.fillStyle = 'rgba(9, 12, 18, 0.65)';
    this.roundRect(ctx, sx + 10, sy + 10, 148, 22, 11);
    ctx.fill();
    ctx.fillStyle = state.tab === 'sync' ? '#38bdf8' : '#a78bfa';
    ctx.beginPath();
    ctx.arc(sx + 22, sy + 21, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '600 11px ui-monospace, SFMono-Regular, monospace';
    ctx.textAlign = 'left';
    const badgeText = state.tab === 'sync'
      ? (isLiveVideo ? 'LIVE SCREEN' : `SYNC: ${state.movieScene.toUpperCase()}`)
      : state.tab === 'segments' ? 'RGBIC SEGMENTS' : 'STANDALONE MCU';
    ctx.fillText(badgeText, sx + 32, sy + 25);
    ctx.restore();

    // Crisp outer bezel highlight
    ctx.strokeStyle = 'rgba(255,255,255,0.14)';
    ctx.lineWidth = 1;
    this.roundRect(ctx, sx - 6, sy - 6, screenW + 12, screenH + 12, 8);
    ctx.stroke();

    // 7. Individual addressable LED beads around perimeter (showing CH_A / CH_B split)
    if (state.showLedNodes) {
      const offset = 12;
      for (let i = 0; i < nodes.length; i++) {
        const node = nodes[i];
        const col = displayPixels[i] || { r: 0, g: 0, b: 0 };
        const px = sx + node.nx * screenW + node.dx * offset;
        const py = sy + node.ny * screenH + node.dy * offset;

        ctx.fillStyle = `rgb(${col.r},${col.g},${col.b})`;
        ctx.beginPath();
        ctx.arc(px, py, nodes.length > 160 ? 2.4 : 3.2, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = node.channel === 'A' ? 'rgba(56,189,248,0.55)' : 'rgba(244,114,182,0.55)';
        ctx.lineWidth = 0.8;
        ctx.stroke();
      }
    }

    ctx.restore();
  }

  private roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number): void {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }
}
