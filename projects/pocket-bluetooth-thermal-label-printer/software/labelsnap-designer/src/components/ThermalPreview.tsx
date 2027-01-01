import React, { useEffect, useRef } from 'react';
import type { LabelDocument, RasterOutput } from '../types';

interface ThermalPreviewProps {
  doc: LabelDocument;
  raster: RasterOutput;
  lang: 'zh' | 'en';
  streamBytes: number;
  compressionRatio: number;
}

export const ThermalPreview: React.FC<ThermalPreviewProps> = ({
  doc,
  raster,
  lang,
  streamBytes,
  compressionRatio,
}) => {
  const previewCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const zoneCanvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const c = previewCanvasRef.current;
    if (!c) return;
    c.width = raster.widthDots;
    c.height = raster.heightDots;
    const ctx = c.getContext('2d')!;
    const img = ctx.createImageData(raster.widthDots, raster.heightDots);

    // Subtle thermal paper tone (#FCFBF7) and crisp dark carbon-black thermal dot (#1E2327)
    for (let y = 0; y < raster.heightDots; y++) {
      for (let x = 0; x < raster.widthDots; x++) {
        const bit = (raster.bitmap[y * raster.widthBytes + (x >> 3)] >> (7 - (x & 7))) & 1;
        const o = (y * raster.widthDots + x) * 4;
        if (bit) {
          img.data[o] = 30;
          img.data[o + 1] = 35;
          img.data[o + 2] = 39;
          img.data[o + 3] = 255;
        } else {
          img.data[o] = 252;
          img.data[o + 1] = 251;
          img.data[o + 2] = 247;
          img.data[o + 3] = 255;
        }
      }
    }
    ctx.putImageData(img, 0, 0);
  }, [raster]);

  // Render 6-zone anti-droop phase load indicator strip alongside height
  useEffect(() => {
    const zc = zoneCanvasRef.current;
    if (!zc) return;
    zc.width = 18;
    zc.height = raster.heightDots;
    const ctx = zc.getContext('2d')!;
    ctx.fillStyle = '#ECEAE3';
    ctx.fillRect(0, 0, zc.width, zc.height);
    for (let y = 0; y < raster.heightDots; y++) {
      const ph = raster.lineZonePhases[y] || 0;
      if (ph === 0) continue;
      ctx.fillStyle = ph === 1 ? '#4BB5B0' : ph === 2 ? '#1D4B5F' : '#E65C2E';
      ctx.fillRect(0, y, Math.min(18, ph * 6), 1);
    }
  }, [raster]);

  return (
    <div className="panel" data-testid="thermal-preview-panel">
      <div className="panel-title">
        <span>{lang === 'zh' ? '203 DPI 实时热敏出纸预览' : '203 DPI Thermal Output Preview'}</span>
        <span>{raster.widthDots}×{raster.heightDots} dots</span>
      </div>

      <div className="printer-slot" />
      <div className="thermal-paper-wrap">
        <div className="thermal-paper" style={{ maxWidth: 310 }}>
          <div style={{ display: 'flex', gap: 6, alignItems: 'stretch', maxWidth: '100%' }}>
            <canvas
              ref={previewCanvasRef}
              className="thermal-canvas"
              data-testid="thermal-preview-canvas"
              style={{ width: Math.min(268, Math.round(raster.widthDots * 0.72)) }}
            />
            <canvas
              ref={zoneCanvasRef}
              title={lang === 'zh' ? '分区加热防压降相数分布 (绿=1相, 蓝=2相, 橙=3+相)' : 'Strobe partition phases per line'}
              style={{ width: 10, height: 'auto', borderRadius: 2 }}
            />
          </div>
          <div className="serrated-edge" />
        </div>
      </div>

      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-label">{lang === 'zh' ? '黑点占比 / 峰值' : 'Black Fill / Peak'}</div>
          <div className="metric-val" data-testid="metric-fill">
            {raster.fillPercent.toFixed(1)}% · {raster.maxLineDots}/384
          </div>
        </div>
        <div className="metric-card">
          <div className="metric-label">{lang === 'zh' ? '防压降分区峰值' : 'Anti-Droop Phases'}</div>
          <div className="metric-val" data-testid="metric-phases">
            {raster.peakStrobePhases}×64–128 dots
          </div>
        </div>
        <div className="metric-card">
          <div className="metric-label">{lang === 'zh' ? 'ESC/POS 字节流' : 'ESC/POS Stream'}</div>
          <div className="metric-val" data-testid="metric-bytes">
            {streamBytes} B {doc.encodingMode === 'rle' ? `(${Math.round(compressionRatio * 100)}%)` : '(RAW)'}
          </div>
        </div>
        <div className="metric-card">
          <div className="metric-label">{lang === 'zh' ? '预计出纸耗时' : 'Est. Print Time'}</div>
          <div className="metric-val">
            {(raster.estimatedPrintMs / 1000).toFixed(2)} s
          </div>
        </div>
      </div>
    </div>
  );
};
