import React, { useState } from 'react';
import { getPalette } from '../../shared/epd-palette';
import type { ArtworkRecord, DeviceRecord } from '../../shared/types';

interface Props {
  artwork: ArtworkRecord | null;
  cacheBust: number;
  devices: DeviceRecord[];
  onPushToDevice: (deviceId: string, artworkId: string) => void;
}

export const FramePreview: React.FC<Props> = ({ artwork, cacheBust, devices, onPushToDevice }) => {
  const [viewMode, setViewMode] = useState<'epd' | 'original' | 'split'>('epd');
  const [splitPct, setSplitPct] = useState(50);

  if (!artwork) {
    return (
      <div className="card">
        <p>Select or generate an artwork to preview it inside the VoiceCanvas 7.3&quot; Spectra 6 frame.</p>
      </div>
    );
  }

  const palette = getPalette(artwork.ditherOptions.palette);
  const previewUrl = `/api/artworks/${artwork.id}/preview.png?v=${cacheBust}`;
  const originalUrl = `/api/artworks/${artwork.id}/original.png?v=${cacheBust}`;
  const epdUrl = `/api/artworks/${artwork.id}/frame.epd6`;

  return (
    <div className="card">
      <div className="card-title">
        <span>{artwork.title}</span>
        <span className="chip">{artwork.ditherOptions.palette === 'spectra6' ? 'Spectra 6 (6-Color)' : 'ACeP 7-Color'}</span>
      </div>

      <div className="walnut-frame" aria-label="VoiceCanvas Walnut Frame Preview">
        <div className="passepartout">
          <div className="bevel-throat">
            <div className="epd-viewport">
              {viewMode === 'original' ? (
                <img src={originalUrl} alt={`${artwork.title} original`} className="original-img" />
              ) : viewMode === 'epd' ? (
                <img src={previewUrl} alt={`${artwork.title} 6-color e-paper dither`} />
              ) : (
                <>
                  <img src={previewUrl} alt={`${artwork.title} 6-color e-paper dither`} />
                  <img
                    src={originalUrl}
                    alt={`${artwork.title} original split`}
                    className="original-img"
                    style={{ clipPath: `inset(0 ${100 - splitPct}% 0 0)` }}
                  />
                  <div className="compare-divider" style={{ left: `${splitPct}%` }} />
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {viewMode === 'split' && (
        <div className="field" style={{ marginTop: 12, marginBottom: 4 }}>
          <label>
            <span>Original RGB ({splitPct}%)</span>
            <span>6-Color E-Ink Dither ({100 - splitPct}%)</span>
          </label>
          <input
            type="range"
            min={5}
            max={95}
            value={splitPct}
            onChange={(e) => setSplitPct(Number(e.target.value))}
          />
        </div>
      )}

      <div className="frame-toolbar">
        <div className="segmented" role="group" aria-label="Preview mode">
          <button type="button" className={viewMode === 'epd' ? 'active' : ''} onClick={() => setViewMode('epd')}>
            6-Color E-Ink
          </button>
          <button type="button" className={viewMode === 'split' ? 'active' : ''} onClick={() => setViewMode('split')}>
            Split Compare
          </button>
          <button
            type="button"
            className={viewMode === 'original' ? 'active' : ''}
            onClick={() => setViewMode('original')}
          >
            Original RGB
          </button>
        </div>

        <div className="btn-row">
          {devices[0] && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => onPushToDevice(devices[0].id, artwork.id)}
            >
              Push to {devices[0].name.split('·')[0].trim()}
            </button>
          )}
          <a className="btn btn-sm" href={epdUrl} download={`${artwork.id}.epd6`}>
            Download .epd6 ({(artwork.epdSizeBytes / 1024).toFixed(1)} KB)
          </a>
        </div>
      </div>

      <div className="histogram-bar" title="Hardware 6-Color Ink Distribution">
        {palette.map((c) => {
          const pct = artwork.paletteHistogram[c.name] || 0;
          if (pct <= 0) return null;
          return (
            <div
              key={c.name}
              style={{
                width: `${pct}%`,
                backgroundColor: `rgb(${c.paperRgb.join(',')})`,
              }}
              title={`${c.name} (${c.zhName}): ${pct}%`}
            />
          );
        })}
      </div>

      <div className="histogram-legend">
        {palette.map((c) => (
          <span key={c.name}>
            <span className="swatch-dot" style={{ backgroundColor: `rgb(${c.paperRgb.join(',')})` }} />
            {c.zhName} {artwork.paletteHistogram[c.name] ?? 0}%
          </span>
        ))}
      </div>

      <div className="meta-strip">
        <span className="chip">800×480 4-bit</span>
        <span className="chip">Algo: {artwork.ditherOptions.algorithm}</span>
        <span className="chip">CRC32: 0x{(artwork.crc32 >>> 0).toString(16).padStart(8, '0')}</span>
        <span className="chip">Adapter: {artwork.adapter}</span>
      </div>
    </div>
  );
};
