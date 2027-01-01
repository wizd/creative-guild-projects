import React, { useRef, useState } from 'react';
import {
  buildInteractiveChip8SpriteRom,
  crc32Ieee,
  deserializeCartridge,
  exportCHeader,
  serializeCartridge,
  type CartMode,
  type PocketBitCartridge,
} from '../core/cartridge';
import {
  getSpritePixel,
  invertSprite,
  mirrorSpriteX,
  mirrorSpriteY,
  PALETTE_SWATCHES,
  shiftSprite,
  SPRITE_PRESETS,
  togglePixel,
} from '../core/sprites';

interface PixelStudioProps {
  spriteRows: number[];
  spriteColor: string;
  targetMode: CartMode;
  onSpriteChange: (rows: number[]) => void;
  onColorChange: (hex: string) => void;
  onTargetModeChange: (mode: CartMode) => void;
  onRunCustomChip8: (rom: Uint8Array, title: string) => void;
  onImportCartridge: (cart: PocketBitCartridge) => void;
}

function downloadBlob(data: Uint8Array | string, filename: string, mime: string): void {
  const part: BlobPart = typeof data === 'string' ? data : new Uint8Array(data);
  const blob = new Blob([part], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const PixelStudio: React.FC<PixelStudioProps> = ({
  spriteRows,
  spriteColor,
  targetMode,
  onSpriteChange,
  onColorChange,
  onTargetModeChange,
  onRunCustomChip8,
  onImportCartridge,
}) => {
  const [title, setTitle] = useState('POCKET HERO');
  const [author, setAuthor] = useState('GUILD84');
  const [paintMode, setPaintMode] = useState<'draw' | 'erase'>('draw');
  const [isPainting, setIsPainting] = useState(false);
  const [history, setHistory] = useState<number[][]>([]);
  const [statusMsg, setStatusMsg] = useState('Edit 8×8 pixels — changes inject live into the console!');
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const commitRows = (next: number[]) => {
    setHistory((h) => [...h.slice(-19), spriteRows]);
    onSpriteChange(next);
  };

  const handleCellPaint = (x: number, y: number, forceToggle = false) => {
    const val = forceToggle ? undefined : paintMode === 'draw';
    const next = togglePixel(spriteRows, x, y, val);
    onSpriteChange(next);
  };

  const handleUndo = () => {
    if (history.length === 0) return;
    const prev = history[history.length - 1];
    setHistory((h) => h.slice(0, -1));
    onSpriteChange(prev);
  };

  const buildCurrentCartridge = (): { cart: PocketBitCartridge; rom: Uint8Array; pbcart: Uint8Array } => {
    const rom = buildInteractiveChip8SpriteRom(spriteRows);
    const paletteIdx = Math.max(
      0,
      PALETTE_SWATCHES.findIndex((s) => s.hex.toLowerCase() === spriteColor.toLowerCase()),
    );
    const cart: PocketBitCartridge = {
      mode: targetMode,
      flags: 0,
      title: title.trim() || 'POCKETBIT',
      author: author.trim() || 'GUILD84',
      sprites: [{ rows: [...spriteRows], paletteIdx }],
      bytecode: rom,
    };
    const pbcart = serializeCartridge(cart);
    return { cart, rom, pbcart };
  };

  const handleExportPbcart = () => {
    const { pbcart } = buildCurrentCartridge();
    const crcHex = crc32Ieee(pbcart, pbcart.length - 4).toString(16).padStart(8, '0').toUpperCase();
    const slug = (title || 'pocketbit').toLowerCase().replace(/[^a-z0-9]+/g, '-');
    downloadBlob(pbcart, `${slug}.pbcart`, 'application/octet-stream');
    setStatusMsg(`Exported ${slug}.pbcart (${pbcart.length} bytes · CRC32 0x${crcHex})`);
  };

  const handleExportChip8 = () => {
    const { rom } = buildCurrentCartridge();
    const slug = (title || 'pocketbit').toLowerCase().replace(/[^a-z0-9]+/g, '-');
    downloadBlob(rom, `${slug}.ch8`, 'application/octet-stream');
    setStatusMsg(`Exported standalone ${slug}.ch8 CHIP-8 ROM (${rom.length} bytes)`);
  };

  const handleExportHeader = () => {
    const { rom } = buildCurrentCartridge();
    const header = exportCHeader(title, spriteRows, rom);
    const slug = (title || 'pocketbit').toLowerCase().replace(/[^a-z0-9]+/g, '_');
    downloadBlob(header, `${slug}_cart.h`, 'text/plain;charset=utf-8');
    setStatusMsg(`Exported ESP-IDF C header ${slug}_cart.h`);
  };

  const handleRunInChip8 = () => {
    const { rom } = buildCurrentCartridge();
    onRunCustomChip8(rom, title.trim() || 'CUSTOM SPRITE');
    setStatusMsg(`Compiled & booted "${title}" (${rom.length}B CHIP-8 ROM) on handheld!`);
  };

  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (file.name.endsWith('.pbcart')) {
      const parsed = deserializeCartridge(bytes);
      if (!parsed) {
        setStatusMsg('Invalid .pbcart file or CRC32 checksum mismatch!');
        return;
      }
      setTitle(parsed.title);
      setAuthor(parsed.author);
      onImportCartridge(parsed);
      setStatusMsg(`Loaded verified .pbcart "${parsed.title}" (${bytes.length} bytes · CRC OK)`);
    } else {
      onRunCustomChip8(bytes, file.name.replace(/\.ch8$/i, ''));
      setStatusMsg(`Loaded raw CHIP-8 ROM "${file.name}" (${bytes.length} bytes)`);
    }
    e.target.value = '';
  };

  const hexPreview = spriteRows
    .map((b) => `0x${(b & 0xff).toString(16).padStart(2, '0').toUpperCase()}`)
    .join(', ');

  return (
    <div className="studio-section" data-testid="pixel-studio">
      <div className="studio-row">
        <div className="pixel-grid-panel">
          <div className="section-label">8×8 PIXEL SPRITE CANVAS</div>
          <div
            className="pixel-grid"
            data-testid="pixel-grid"
            onPointerUp={() => setIsPainting(false)}
            onPointerLeave={() => setIsPainting(false)}
          >
            {Array.from({ length: 8 }, (_, y) =>
              Array.from({ length: 8 }, (_, x) => {
                const on = getSpritePixel(spriteRows, x, y);
                return (
                  <button
                    key={`${x}-${y}`}
                    type="button"
                    data-testid={`px-${x}-${y}`}
                    data-active={on ? '1' : '0'}
                    className={`pixel-cell ${on ? 'on' : ''}`}
                    style={on ? { backgroundColor: spriteColor } : undefined}
                    onPointerDown={(e) => {
                      e.preventDefault();
                      setHistory((h) => [...h.slice(-19), spriteRows]);
                      setIsPainting(true);
                      handleCellPaint(x, y, true);
                    }}
                    onPointerEnter={() => {
                      if (isPainting) handleCellPaint(x, y, false);
                    }}
                    aria-label={`Pixel ${x},${y}`}
                  />
                );
              }),
            )}
          </div>
          <code className="hex-readout" data-testid="sprite-hex">
            {`{ ${hexPreview} }`}
          </code>
        </div>

        <div className="pixel-tools-panel">
          <div className="section-label">DRAW &amp; TRANSFORM</div>
          <div className="tool-grid">
            <button
              type="button"
              className={`chip-btn ${paintMode === 'draw' ? 'active' : ''}`}
              onClick={() => setPaintMode('draw')}
            >
              Draw
            </button>
            <button
              type="button"
              className={`chip-btn ${paintMode === 'erase' ? 'active' : ''}`}
              onClick={() => setPaintMode('erase')}
            >
              Erase
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(mirrorSpriteX(spriteRows))}>
              Flip X
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(mirrorSpriteY(spriteRows))}>
              Flip Y
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(invertSprite(spriteRows))}>
              Invert
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(shiftSprite(spriteRows, 0, -1))}>
              Shift ▲
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(shiftSprite(spriteRows, 0, 1))}>
              Shift ▼
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(shiftSprite(spriteRows, -1, 0))}>
              Shift ◄
            </button>
            <button type="button" className="chip-btn" onClick={() => commitRows(shiftSprite(spriteRows, 1, 0))}>
              Shift ►
            </button>
            <button type="button" className="chip-btn" onClick={handleUndo} disabled={history.length === 0}>
              Undo
            </button>
            <button type="button" className="chip-btn danger" onClick={() => commitRows(new Array(8).fill(0))}>
              Clear
            </button>
          </div>

          <div className="section-label" style={{ marginTop: 12 }}>
            PALETTE COLOR
          </div>
          <div className="swatch-row">
            {PALETTE_SWATCHES.map((sw) => (
              <button
                key={sw.hex}
                type="button"
                title={sw.name}
                className={`swatch-btn ${spriteColor === sw.hex ? 'selected' : ''}`}
                style={{ backgroundColor: sw.hex }}
                onClick={() => onColorChange(sw.hex)}
              />
            ))}
          </div>

          <div className="section-label" style={{ marginTop: 12 }}>
            MIT PRESETS
          </div>
          <div className="preset-row">
            {SPRITE_PRESETS.map((p) => (
              <button
                key={p.id}
                type="button"
                className="chip-btn"
                onClick={() => {
                  commitRows([...p.rows]);
                  onColorChange(p.color);
                }}
              >
                {p.name}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Cartridge Metadata & Flashable Export */}
      <div className="cart-export-box">
        <div className="section-label">CARTRIDGE PACKAGER &amp; FLASH EXPORT</div>
        <div className="meta-inputs">
          <label>
            Title
            <input
              type="text"
              maxLength={16}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              data-testid="cart-title-input"
            />
          </label>
          <label>
            Author
            <input
              type="text"
              maxLength={16}
              value={author}
              onChange={(e) => setAuthor(e.target.value)}
            />
          </label>
          <label>
            Inject Target
            <select
              value={targetMode}
              onChange={(e) => onTargetModeChange(Number(e.target.value) as CartMode)}
            >
              <option value={0}>CHIP-8 / Super-CHIP ROM</option>
              <option value={1}>Starline Barrage (Ship)</option>
              <option value={2}>Crypt of 8-Bit (Hero)</option>
              <option value={3}>Neon Pulse (Note Gem)</option>
            </select>
          </label>
        </div>

        <div className="export-actions">
          <button
            type="button"
            className="primary-btn"
            onClick={handleExportPbcart}
            data-testid="btn-export-pbcart"
          >
            ⬇ Export Flashable .pbcart
          </button>
          <button
            type="button"
            className="secondary-btn"
            onClick={handleExportChip8}
            data-testid="btn-export-ch8"
          >
            ⬇ Export .ch8 ROM
          </button>
          <button type="button" className="secondary-btn" onClick={handleExportHeader}>
            ⬇ Export ESP-IDF .h
          </button>
          <button
            type="button"
            className="accent-btn"
            onClick={handleRunInChip8}
            data-testid="btn-run-custom-chip8"
          >
            ▶ Boot Sprite in CHIP-8 VM
          </button>
          <button type="button" className="chip-btn" onClick={() => fileInputRef.current?.click()}>
            ⬆ Load .pbcart/.ch8
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pbcart,.ch8,.c8"
            style={{ display: 'none' }}
            onChange={handleImportFile}
          />
        </div>
        <p className="studio-status" data-testid="studio-status">
          {statusMsg}
        </p>
      </div>
    </div>
  );
};
