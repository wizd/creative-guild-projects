import React from 'react';
import type { DitherMode, LabelElement, SmdPackageId } from '../types';
import { SMD_PACKAGES } from '../lib/smdIcons';

interface InspectorPanelProps {
  element: LabelElement | null;
  lang: 'zh' | 'en';
  onChange: (patch: Partial<LabelElement>) => void;
  onDelete: () => void;
  onDuplicate: () => void;
}

export const InspectorPanel: React.FC<InspectorPanelProps> = ({
  element,
  lang,
  onChange,
  onDelete,
  onDuplicate,
}) => {
  if (!element) {
    return (
      <div className="panel" data-testid="inspector-empty">
        <div className="panel-title">{lang === 'zh' ? '属性检查器' : 'Inspector'}</div>
        <p style={{ color: 'var(--muted)', margin: 0, fontSize: 12 }}>
          {lang === 'zh'
            ? '点击画布上的任意元素可调整文字、条码、二维码、贴片封装或图片抖动参数；拖动右下角方块可自由缩放。'
            : 'Click any element on the canvas to edit text, barcode, QR, SMD footprint, or dithering settings. Drag the corner handle to resize.'}
        </p>
      </div>
    );
  }

  return (
    <div className="panel" data-testid="inspector-panel">
      <div className="panel-title">
        <span>{lang === 'zh' ? '元素属性' : 'Element Properties'} ({element.type.toUpperCase()})</span>
        <div style={{ display: 'flex', gap: 4 }}>
          <button type="button" className="btn" onClick={onDuplicate}>
            {lang === 'zh' ? '复制' : 'Dup'}
          </button>
          <button type="button" className="btn btn-danger" onClick={onDelete}>
            {lang === 'zh' ? '删除' : 'Del'}
          </button>
        </div>
      </div>

      {/* Geometry */}
      <div className="field-grid-2">
        <div className="field-row">
          <label>X (dots)</label>
          <input
            type="number"
            value={element.x}
            onChange={(e) => onChange({ x: Math.max(0, Number(e.target.value) || 0) })}
          />
        </div>
        <div className="field-row">
          <label>Y (dots)</label>
          <input
            type="number"
            value={element.y}
            onChange={(e) => onChange({ y: Math.max(0, Number(e.target.value) || 0) })}
          />
        </div>
        <div className="field-row">
          <label>{lang === 'zh' ? '宽度 W' : 'Width'}</label>
          <input
            type="number"
            value={element.width}
            onChange={(e) => onChange({ width: Math.max(16, Number(e.target.value) || 24) })}
          />
        </div>
        <div className="field-row">
          <label>{lang === 'zh' ? '高度 H' : 'Height'}</label>
          <input
            type="number"
            value={element.height}
            onChange={(e) => onChange({ height: Math.max(12, Number(e.target.value) || 20) })}
          />
        </div>
      </div>

      {/* Text specific */}
      {element.type === 'text' && (
        <>
          <div className="field-row">
            <label>{lang === 'zh' ? '中英文内容' : 'Text Content'}</label>
            <textarea
              data-testid="inspector-text-input"
              rows={2}
              value={element.text}
              onChange={(e) => onChange({ text: e.target.value })}
            />
          </div>
          <div className="field-grid-2">
            <div className="field-row">
              <label>{lang === 'zh' ? '字号 (px)' : 'Font Size'}</label>
              <input
                type="number"
                min={10}
                max={96}
                value={element.fontSize}
                onChange={(e) => onChange({ fontSize: Math.max(10, Number(e.target.value) || 18) })}
              />
            </div>
            <div className="field-row">
              <label>{lang === 'zh' ? '对齐' : 'Align'}</label>
              <select
                value={element.align}
                onChange={(e) => onChange({ align: e.target.value as 'left' | 'center' | 'right' })}
              >
                <option value="left">Left</option>
                <option value="center">Center</option>
                <option value="right">Right</option>
              </select>
            </div>
          </div>
          <div className="check-row">
            <label>
              <input
                type="checkbox"
                checked={element.bold}
                onChange={(e) => onChange({ bold: e.target.checked })}
              />{' '}
              {lang === 'zh' ? '加粗' : 'Bold'}
            </label>
            <label>
              <input
                type="checkbox"
                checked={element.inverted}
                onChange={(e) => onChange({ inverted: e.target.checked })}
              />{' '}
              {lang === 'zh' ? '黑底反白徽章' : 'Inverted Pill'}
            </label>
          </div>
        </>
      )}

      {/* Barcode specific */}
      {element.type === 'barcode' && (
        <>
          <div className="field-row">
            <label>{lang === 'zh' ? 'Code128 条码内容 (ASCII)' : 'Code128 Value (ASCII)'}</label>
            <input
              type="text"
              data-testid="inspector-barcode-input"
              value={element.value}
              onChange={(e) => onChange({ value: e.target.value })}
            />
          </div>
          <div className="check-row">
            <label>
              <input
                type="checkbox"
                checked={element.showText}
                onChange={(e) => onChange({ showText: e.target.checked })}
              />{' '}
              {lang === 'zh' ? '显示下方明文' : 'Show HRI Text'}
            </label>
          </div>
        </>
      )}

      {/* QR specific */}
      {element.type === 'qr' && (
        <>
          <div className="field-row">
            <label>{lang === 'zh' ? 'QR 二维码内容' : 'QR Payload'}</label>
            <input
              type="text"
              data-testid="inspector-qr-input"
              value={element.value}
              onChange={(e) => onChange({ value: e.target.value })}
            />
          </div>
          <div className="field-row">
            <label>{lang === 'zh' ? '纠错等级' : 'Error Correction'}</label>
            <select
              value={element.ecLevel}
              onChange={(e) => onChange({ ecLevel: e.target.value as 'L' | 'M' | 'Q' | 'H' })}
            >
              <option value="L">L (7%)</option>
              <option value="M">M (15%)</option>
              <option value="Q">Q (25%)</option>
              <option value="H">H (30%)</option>
            </select>
          </div>
        </>
      )}

      {/* SMD package specific */}
      {element.type === 'smd' && (
        <>
          <div className="field-row">
            <label>{lang === 'zh' ? '贴片封装图标' : 'SMD Package Icon'}</label>
            <select
              data-testid="inspector-smd-select"
              value={element.packageId}
              onChange={(e) => {
                const pkgId = e.target.value as SmdPackageId;
                const meta = SMD_PACKAGES.find((p) => p.id === pkgId);
                onChange({
                  packageId: pkgId,
                  partLabel: meta ? meta.defaultPart : element.partLabel,
                  subLabel: meta ? meta.defaultSub : element.subLabel,
                });
              }}
            >
              {SMD_PACKAGES.map((p) => (
                <option key={p.id} value={p.id}>
                  {lang === 'zh' ? `${p.nameZh} (${p.dimsMm})` : `${p.nameEn} (${p.dimsMm})`}
                </option>
              ))}
            </select>
          </div>
          <div className="field-row">
            <label>{lang === 'zh' ? '参数主标 (阻值/容值/型号)' : 'Part Value'}</label>
            <input
              type="text"
              value={element.partLabel}
              onChange={(e) => onChange({ partLabel: e.target.value })}
            />
          </div>
          <div className="field-row">
            <label>{lang === 'zh' ? '封装/精度副标' : 'Sub Label'}</label>
            <input
              type="text"
              value={element.subLabel}
              onChange={(e) => onChange({ subLabel: e.target.value })}
            />
          </div>
        </>
      )}

      {/* Dithered Image specific */}
      {element.type === 'image' && (
        <>
          <div className="field-row">
            <label>{lang === 'zh' ? '1-bit 抖动算法' : '1-Bit Dithering Algorithm'}</label>
            <select
              data-testid="inspector-dither-select"
              value={element.dither}
              onChange={(e) => onChange({ dither: e.target.value as DitherMode })}
            >
              <option value="floyd-steinberg">Floyd-Steinberg (Error Diffusion)</option>
              <option value="atkinson">Atkinson (High Contrast Retro)</option>
              <option value="bayer4x4">Ordered Bayer 4×4</option>
              <option value="threshold">Hard Threshold</option>
            </select>
          </div>
          <div className="field-grid-2">
            <div className="field-row">
              <label>{lang === 'zh' ? `阈值 (${element.threshold})` : `Threshold (${element.threshold})`}</label>
              <input
                type="range"
                min={40}
                max={220}
                value={element.threshold}
                onChange={(e) => onChange({ threshold: Number(e.target.value) })}
              />
            </div>
            <div className="field-row">
              <label>{lang === 'zh' ? `对比度 (${element.contrast})` : `Contrast (${element.contrast})`}</label>
              <input
                type="range"
                min={-80}
                max={80}
                value={element.contrast}
                onChange={(e) => onChange({ contrast: Number(e.target.value) })}
              />
            </div>
          </div>
          <div className="check-row">
            <label>
              <input
                type="checkbox"
                checked={element.invert}
                onChange={(e) => onChange({ invert: e.target.checked })}
              />{' '}
              {lang === 'zh' ? '反相打印' : 'Invert Pixels'}
            </label>
          </div>
        </>
      )}
    </div>
  );
};
