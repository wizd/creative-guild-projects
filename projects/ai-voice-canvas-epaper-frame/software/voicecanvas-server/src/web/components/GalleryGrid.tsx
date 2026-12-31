import React from 'react';
import type { ArtworkRecord, DeviceRecord } from '../../shared/types';

interface Props {
  artworks: ArtworkRecord[];
  selectedId: string | null;
  cacheBust: number;
  devices: DeviceRecord[];
  onSelect: (art: ArtworkRecord) => void;
  onPushToDevice: (deviceId: string, artworkId: string) => void;
  onDelete: (id: string) => void;
}

export const GalleryGrid: React.FC<Props> = ({
  artworks,
  selectedId,
  cacheBust,
  devices,
  onSelect,
  onPushToDevice,
  onDelete,
}) => {
  return (
    <div className="gallery-grid">
      {artworks.map((art) => (
        <article key={art.id} className={`art-card ${art.id === selectedId ? 'selected' : ''}`}>
          <img
            className="art-thumb"
            src={`/api/artworks/${art.id}/preview.png?v=${cacheBust}`}
            alt={art.title}
            onClick={() => onSelect(art)}
          />
          <div className="art-body">
            <h3 className="art-title">{art.title}</h3>
            <p className="art-prompt">{art.prompt}</p>
            <div className="meta-strip" style={{ marginTop: 2 }}>
              <span className="chip">{art.sourceType}</span>
              <span className="chip">{art.style}</span>
              <span className="chip">{art.ditherOptions.algorithm}</span>
            </div>
            <div className="btn-row" style={{ marginTop: 'auto', paddingTop: 6 }}>
              <button type="button" className="btn btn-sm" onClick={() => onSelect(art)}>
                Inspect
              </button>
              {devices[0] && (
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => onPushToDevice(devices[0].id, art.id)}
                >
                  Push to Frame
                </button>
              )}
              <a className="btn btn-sm" href={`/api/artworks/${art.id}/frame.epd6`} download={`${art.id}.epd6`}>
                .epd6
              </a>
              <button type="button" className="btn btn-sm" onClick={() => onDelete(art.id)}>
                Delete
              </button>
            </div>
          </div>
        </article>
      ))}
    </div>
  );
};
