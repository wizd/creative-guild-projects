import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { LabelDocument, LabelElement, MediaWidthMm } from './types';
import { PRESET_TEMPLATES } from './lib/presets';
import { mediaWidthToDots, preloadImage, rasterizeDocument } from './lib/rasterizer';
import { buildEscPosStream } from './lib/escposEncoder';
import { createSampleMakerImageDataUrl } from './lib/smdIcons';
import { CanvasEditor } from './components/CanvasEditor';
import { ThermalPreview } from './components/ThermalPreview';
import { InspectorPanel } from './components/InspectorPanel';
import { ExportModal } from './components/ExportModal';

const WIDTH_OPTIONS: readonly MediaWidthMm[] = [15, 25, 30, 40, 50, 58];

function cloneDoc(doc: LabelDocument): LabelDocument {
  return JSON.parse(JSON.stringify(doc)) as LabelDocument;
}

export const App: React.FC = () => {
  const [lang, setLang] = useState<'zh' | 'en'>('zh');
  const [doc, setDoc] = useState<LabelDocument>(() => cloneDoc(PRESET_TEMPLATES[0].doc));
  const [selectedId, setSelectedId] = useState<string | null>(PRESET_TEMPLATES[0].doc.elements[3].id);
  const [zoom, setZoom] = useState<number>(() =>
    typeof window !== 'undefined' && window.innerWidth < 640 ? 0.85 : 1.35,
  );
  const [showExport, setShowExport] = useState<boolean>(false);
  const [imageRev, setImageRev] = useState<number>(0);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Preload any image elements so rasterizer paints them immediately
  useEffect(() => {
    const imgs = doc.elements.filter((e) => e.type === 'image');
    if (imgs.length === 0) return;
    let alive = true;
    Promise.all(imgs.map((e) => preloadImage(e.dataUrl))).then(() => {
      if (alive) setImageRev((v) => v + 1);
    });
    return () => {
      alive = false;
    };
  }, [doc.elements]);

  const raster = useMemo(() => {
    void imageRev;
    return rasterizeDocument(doc);
  }, [doc, imageRev]);

  const stream = useMemo(
    () =>
      buildEscPosStream({
        widthBytes: raster.widthBytes,
        heightDots: raster.heightDots,
        bitmap: raster.bitmap,
        darkness: doc.darkness,
        mode: doc.encodingMode,
      }),
    [raster, doc.darkness, doc.encodingMode],
  );

  const selectedEl = useMemo(
    () => doc.elements.find((e) => e.id === selectedId) ?? null,
    [doc.elements, selectedId],
  );

  const updateElement = useCallback((id: string, patch: Partial<LabelElement>) => {
    setDoc((prev) => ({
      ...prev,
      elements: prev.elements.map((e) => (e.id === id ? ({ ...e, ...patch } as LabelElement) : e)),
    }));
  }, []);

  const addElement = useCallback((el: LabelElement) => {
    setDoc((prev) => ({ ...prev, elements: [...prev.elements, el] }));
    setSelectedId(el.id);
  }, []);

  const handleAddText = () => {
    const id = `txt-${Date.now()}`;
    addElement({
      id,
      type: 'text',
      x: 16,
      y: 20,
      width: Math.min(220, raster.widthDots - 24),
      height: 36,
      rotation: 0,
      text: lang === 'zh' ? '标签文本 / Label' : 'Label Text',
      fontSize: 22,
      fontFamily: '"DejaVu Sans", "Noto Sans CJK SC", sans-serif',
      bold: true,
      italic: false,
      align: 'left',
      inverted: false,
      pillRadius: 4,
    });
  };

  const handleAddBarcode = () => {
    const id = `bc-${Date.now()}`;
    addElement({
      id,
      type: 'barcode',
      x: 12,
      y: 40,
      width: Math.min(260, raster.widthDots - 24),
      height: 70,
      rotation: 0,
      value: 'LS-086-CODE128',
      showText: true,
      barScale: 2,
    });
  };

  const handleAddQr = () => {
    const id = `qr-${Date.now()}`;
    const size = Math.min(110, raster.widthDots - 20);
    addElement({
      id,
      type: 'qr',
      x: 16,
      y: 24,
      width: size,
      height: size,
      rotation: 0,
      value: 'LS-086-QR',
      ecLevel: 'M',
    });
  };

  const handleAddSmd = () => {
    const id = `smd-${Date.now()}`;
    addElement({
      id,
      type: 'smd',
      x: 10,
      y: 28,
      width: Math.min(260, raster.widthDots - 20),
      height: 82,
      rotation: 0,
      packageId: 'cap_0603',
      partLabel: '100nF 50V',
      subLabel: '0603 · X7R MLCC',
    });
  };

  const handleAddSampleImage = () => {
    const dataUrl = createSampleMakerImageDataUrl();
    const id = `img-${Date.now()}`;
    addElement({
      id,
      type: 'image',
      x: 20,
      y: 24,
      width: Math.min(140, raster.widthDots - 32),
      height: 105,
      rotation: 0,
      dataUrl,
      name: 'maker-emblem-086.png',
      dither: 'floyd-steinberg',
      threshold: 128,
      contrast: 15,
      invert: false,
    });
  };

  const handleImageFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        const id = `img-${Date.now()}`;
        addElement({
          id,
          type: 'image',
          x: 16,
          y: 20,
          width: Math.min(160, raster.widthDots - 24),
          height: 120,
          rotation: 0,
          dataUrl: reader.result,
          name: file.name,
          dither: 'floyd-steinberg',
          threshold: 128,
          contrast: 0,
          invert: false,
        });
      }
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  const handleAddFrame = () => {
    const id = `shp-${Date.now()}`;
    addElement({
      id,
      type: 'shape',
      x: 8,
      y: 8,
      width: raster.widthDots - 16,
      height: raster.heightDots - 16,
      rotation: 0,
      shape: 'rect',
      strokeWidth: 2,
      cornerRadius: 6,
    });
  };

  const handleWidthChange = (w: MediaWidthMm) => {
    const newMaxDots = mediaWidthToDots(w);
    setDoc((prev) => ({
      ...prev,
      mediaWidthMm: w,
      elements: prev.elements.map((el) => ({
        ...el,
        x: Math.min(el.x, Math.max(0, newMaxDots - 24)),
        width: Math.min(el.width, newMaxDots - 8),
      })),
    }));
  };

  const handleDeleteSelected = () => {
    if (!selectedId) return;
    setDoc((prev) => ({
      ...prev,
      elements: prev.elements.filter((e) => e.id !== selectedId),
    }));
    setSelectedId(null);
  };

  const handleDuplicateSelected = () => {
    if (!selectedEl) return;
    const copy = {
      ...JSON.parse(JSON.stringify(selectedEl)),
      id: `${selectedEl.type}-${Date.now()}`,
      x: Math.min(raster.widthDots - 24, selectedEl.x + 12),
      y: Math.min(raster.heightDots - 20, selectedEl.y + 12),
    } as LabelElement;
    addElement(copy);
  };

  return (
    <div className="studio-shell">
      <header className="studio-header">
        <div className="brand-group">
          <div className="brand-chevron">»</div>
          <div>
            <div className="brand-title">
              LabelSnap <span className="brand-badge">BT</span>
            </div>
            <div className="brand-sub">
              {lang === 'zh'
                ? '203 DPI 零安装浏览器热敏标签工作室 · WebBLE / WebSerial / 离线 ESC/POS'
                : '203 DPI Zero-Install Pocket Thermal Label Studio · WebBLE / WebSerial / Offline ESC/POS'}
            </div>
          </div>
        </div>

        <div className="header-controls">
          <select
            className="header-select"
            data-testid="preset-select"
            aria-label="Template Preset"
            defaultValue={PRESET_TEMPLATES[0].id}
            onChange={(e) => {
              const found = PRESET_TEMPLATES.find((t) => t.id === e.target.value);
              if (found) {
                const next = cloneDoc(found.doc);
                setDoc(next);
                setSelectedId(next.elements[0]?.id ?? null);
              }
            }}
          >
            {PRESET_TEMPLATES.map((t) => (
              <option key={t.id} value={t.id}>
                {lang === 'zh' ? t.nameZh : t.nameEn}
              </option>
            ))}
          </select>

          <div className="width-pills" role="group" aria-label="Media Width">
            {WIDTH_OPTIONS.map((w) => (
              <button
                key={w}
                type="button"
                data-testid={`width-btn-${w}`}
                className={`width-pill ${doc.mediaWidthMm === w ? 'active' : ''}`}
                onClick={() => handleWidthChange(w)}
              >
                {w}mm
              </button>
            ))}
          </div>

          <button
            type="button"
            className="btn btn-secondary"
            data-testid="lang-toggle"
            onClick={() => setLang((l) => (l === 'zh' ? 'en' : 'zh'))}
          >
            {lang === 'zh' ? 'EN' : '中文'}
          </button>

          <button
            type="button"
            className="btn btn-primary"
            data-testid="open-export-btn"
            onClick={() => setShowExport(true)}
          >
            {lang === 'zh' ? '打印 / 生成 ESC/POS' : 'Print / Export ESC/POS'}
          </button>
        </div>
      </header>

      <main className="workbench">
        {/* Left: Elements & Layers */}
        <aside className="panel">
          <div className="panel-title">
            <span>{lang === 'zh' ? '添加元素' : 'Insert Elements'}</span>
          </div>
          <div className="tool-grid">
            <button type="button" className="tool-btn" data-testid="add-text-btn" onClick={handleAddText}>
              <span className="tool-icon">Aa中</span>
              <span>{lang === 'zh' ? '中英文文本' : 'Text'}</span>
            </button>
            <button type="button" className="tool-btn" data-testid="add-barcode-btn" onClick={handleAddBarcode}>
              <span className="tool-icon">|||</span>
              <span>{lang === 'zh' ? 'Code128 条码' : 'Code128'}</span>
            </button>
            <button type="button" className="tool-btn" data-testid="add-qr-btn" onClick={handleAddQr}>
              <span className="tool-icon">▣</span>
              <span>{lang === 'zh' ? 'QR 二维码' : 'QR Code'}</span>
            </button>
            <button type="button" className="tool-btn" data-testid="add-smd-btn" onClick={handleAddSmd}>
              <span className="tool-icon">SMD</span>
              <span>{lang === 'zh' ? '贴片阻容封装' : 'SMD Icon'}</span>
            </button>
            <button
              type="button"
              className="tool-btn"
              data-testid="add-sample-img-btn"
              onClick={handleAddSampleImage}
            >
              <span className="tool-icon">░▒▓</span>
              <span>{lang === 'zh' ? '抖动示例图' : 'Dither Demo'}</span>
            </button>
            <button
              type="button"
              className="tool-btn"
              onClick={() => fileInputRef.current?.click()}
            >
              <span className="tool-icon">IMG</span>
              <span>{lang === 'zh' ? '导入本地图' : 'Upload Img'}</span>
            </button>
            <button type="button" className="tool-btn" onClick={handleAddFrame} style={{ gridColumn: 'span 2' }}>
              <span className="tool-icon">▢</span>
              <span>{lang === 'zh' ? '圆角外框' : 'Rounded Border'}</span>
            </button>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            style={{ display: 'none' }}
            onChange={handleImageFileChange}
          />

          <div className="panel-title">
            <span>{lang === 'zh' ? '打印参数' : 'Print Settings'}</span>
          </div>
          <div className="field-grid-2">
            <div className="field-row">
              <label>{lang === 'zh' ? '标签长度 (mm)' : 'Length (mm)'}</label>
              <input
                type="number"
                min={12}
                max={120}
                value={doc.labelHeightMm}
                onChange={(e) =>
                  setDoc((prev) => ({
                    ...prev,
                    labelHeightMm: Math.max(12, Math.min(120, Number(e.target.value) || 34)),
                  }))
                }
              />
            </div>
            <div className="field-row">
              <label>{lang === 'zh' ? `浓度 (${doc.darkness}/15)` : `Darkness (${doc.darkness})`}</label>
              <input
                type="range"
                min={1}
                max={15}
                value={doc.darkness}
                onChange={(e) => setDoc((prev) => ({ ...prev, darkness: Number(e.target.value) }))}
              />
            </div>
          </div>

          <div className="panel-title" style={{ marginTop: 10 }}>
            <span>{lang === 'zh' ? '图层元素' : 'Layers'}</span>
            <span>{doc.elements.length}</span>
          </div>
          <div className="layer-list" data-testid="layer-list">
            {doc.elements.map((el) => (
              <div
                key={el.id}
                className={`layer-item ${el.id === selectedId ? 'selected' : ''}`}
                onClick={() => setSelectedId(el.id)}
              >
                <span>
                  [{el.type.toUpperCase()}]{' '}
                  {el.type === 'text'
                    ? el.text.slice(0, 14)
                    : el.type === 'barcode' || el.type === 'qr'
                      ? el.value.slice(0, 14)
                      : el.type === 'smd'
                        ? el.partLabel.slice(0, 14)
                        : el.type === 'image'
                          ? el.name.slice(0, 14)
                          : el.shape}
                </span>
                <span style={{ opacity: 0.6 }}>
                  {el.x},{el.y}
                </span>
              </div>
            ))}
          </div>
        </aside>

        {/* Center: WYSIWYG Canvas */}
        <section className="panel stage-panel">
          <div className="stage-bar">
            <div>
              <strong>{doc.mediaWidthMm} × {doc.labelHeightMm} mm</strong>
              <span style={{ color: 'var(--muted)', marginLeft: 8 }}>
                {raster.widthDots} × {raster.heightDots} dots @ 203 DPI ({doc.gapMode})
              </span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <button type="button" className="btn" onClick={() => setZoom((z) => Math.max(0.75, +(z - 0.2).toFixed(2)))}>
                −
              </button>
              <span style={{ fontFamily: 'monospace', minWidth: 42, textAlign: 'center' }}>
                {Math.round(zoom * 100)}%
              </span>
              <button type="button" className="btn" onClick={() => setZoom((z) => Math.min(2.2, +(z + 0.2).toFixed(2)))}>
                +
              </button>
            </div>
          </div>

          <CanvasEditor
            doc={doc}
            raster={raster}
            selectedId={selectedId}
            zoom={zoom}
            onSelect={setSelectedId}
            onUpdateElement={updateElement}
          />
        </section>

        {/* Right: Inspector + 203 DPI Thermal Output Preview */}
        <aside className="right-stack">
          <InspectorPanel
            element={selectedEl}
            lang={lang}
            onChange={(patch) => {
              if (selectedId) updateElement(selectedId, patch);
            }}
            onDelete={handleDeleteSelected}
            onDuplicate={handleDuplicateSelected}
          />
          <ThermalPreview
            doc={doc}
            raster={raster}
            lang={lang}
            streamBytes={stream.bytes.length}
            compressionRatio={stream.compressionRatio}
          />
        </aside>
      </main>

      {showExport && (
        <ExportModal
          doc={doc}
          raster={raster}
          stream={stream}
          lang={lang}
          onChangeEncoding={(mode) => setDoc((prev) => ({ ...prev, encodingMode: mode }))}
          onClose={() => setShowExport(false)}
        />
      )}
    </div>
  );
};
