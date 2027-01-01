import React, { useEffect, useRef, useState } from 'react';
import type { LabelDocument, LabelElement, RasterOutput } from '../types';

interface CanvasEditorProps {
  doc: LabelDocument;
  raster: RasterOutput;
  selectedId: string | null;
  zoom: number;
  onSelect: (id: string | null) => void;
  onUpdateElement: (id: string, patch: Partial<LabelElement>) => void;
}

export const CanvasEditor: React.FC<CanvasEditorProps> = ({
  doc,
  raster,
  selectedId,
  zoom,
  onSelect,
  onUpdateElement,
}) => {
  const bgCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const [dragState, setDragState] = useState<{
    id: string;
    mode: 'move' | 'resize';
    startClientX: number;
    startClientY: number;
    origX: number;
    origY: number;
    origW: number;
    origH: number;
  } | null>(null);

  // Paint crisp 1-bit raster onto background preview canvas
  useEffect(() => {
    const c = bgCanvasRef.current;
    if (!c) return;
    c.width = raster.widthDots;
    c.height = raster.heightDots;
    const ctx = c.getContext('2d')!;
    const img = ctx.createImageData(raster.widthDots, raster.heightDots);

    for (let y = 0; y < raster.heightDots; y++) {
      for (let x = 0; x < raster.widthDots; x++) {
        const bit = (raster.bitmap[y * raster.widthBytes + (x >> 3)] >> (7 - (x & 7))) & 1;
        const o = (y * raster.widthDots + x) * 4;
        if (bit) {
          img.data[o] = 28;
          img.data[o + 1] = 34;
          img.data[o + 2] = 38;
          img.data[o + 3] = 255;
        } else {
          img.data[o] = 255;
          img.data[o + 1] = 255;
          img.data[o + 2] = 255;
          img.data[o + 3] = 255;
        }
      }
    }
    ctx.putImageData(img, 0, 0);
  }, [raster]);

  useEffect(() => {
    if (!dragState) return;
    const handleMove = (e: PointerEvent) => {
      const dx = Math.round((e.clientX - dragState.startClientX) / zoom);
      const dy = Math.round((e.clientY - dragState.startClientY) / zoom);
      if (dragState.mode === 'move') {
        const nx = Math.max(0, Math.min(raster.widthDots - 12, dragState.origX + dx));
        const ny = Math.max(0, Math.min(raster.heightDots - 12, dragState.origY + dy));
        onUpdateElement(dragState.id, { x: nx, y: ny });
      } else {
        const nw = Math.max(24, Math.min(raster.widthDots - dragState.origX, dragState.origW + dx));
        const nh = Math.max(16, Math.min(raster.heightDots - dragState.origY, dragState.origH + dy));
        onUpdateElement(dragState.id, { width: nw, height: nh });
      }
    };
    const handleUp = () => setDragState(null);
    window.addEventListener('pointermove', handleMove);
    window.addEventListener('pointerup', handleUp);
    return () => {
      window.removeEventListener('pointermove', handleMove);
      window.removeEventListener('pointerup', handleUp);
    };
  }, [dragState, zoom, raster.widthDots, raster.heightDots, onUpdateElement]);

  const dispW = Math.round(raster.widthDots * zoom);
  const dispH = Math.round(raster.heightDots * zoom);

  return (
    <div
      className="canvas-frame"
      data-testid="wysiwyg-canvas"
      style={{ width: dispW, height: dispH }}
      onPointerDown={(e) => {
        if (e.target === e.currentTarget || e.target === bgCanvasRef.current) {
          onSelect(null);
        }
      }}
    >
      <canvas
        ref={bgCanvasRef}
        style={{
          width: dispW,
          height: dispH,
          display: 'block',
          imageRendering: 'pixelated',
          pointerEvents: 'none',
        }}
      />

      {/* Interactive Drag/Resize Overlay Handles */}
      {doc.elements.map((el) => {
        const isSel = el.id === selectedId;
        return (
          <div
            key={el.id}
            data-testid={`canvas-el-${el.id}`}
            className={`canvas-el-box ${isSel ? 'selected' : ''}`}
            style={{
              left: el.x * zoom,
              top: el.y * zoom,
              width: el.width * zoom,
              height: el.height * zoom,
            }}
            onPointerDown={(e) => {
              e.stopPropagation();
              onSelect(el.id);
              setDragState({
                id: el.id,
                mode: 'move',
                startClientX: e.clientX,
                startClientY: e.clientY,
                origX: el.x,
                origY: el.y,
                origW: el.width,
                origH: el.height,
              });
            }}
          >
            {isSel && (
              <div
                data-testid={`resize-${el.id}`}
                className="resize-handle"
                onPointerDown={(e) => {
                  e.stopPropagation();
                  setDragState({
                    id: el.id,
                    mode: 'resize',
                    startClientX: e.clientX,
                    startClientY: e.clientY,
                    origX: el.x,
                    origY: el.y,
                    origW: el.width,
                    origH: el.height,
                  });
                }}
              />
            )}
          </div>
        );
      })}
    </div>
  );
};
