import React, { useState } from 'react';
import type { ArtworkRecord, DeviceRecord, PlaylistRecord } from '../../shared/types';

interface Props {
  devices: DeviceRecord[];
  playlists: PlaylistRecord[];
  artworks: ArtworkRecord[];
  onCreate: (payload: {
    name: string;
    location: string;
    orientation: 'landscape' | 'portrait';
    sleepMinutes: number;
    activePlaylistId: string | null;
  }) => Promise<void>;
  onUpdate: (
    id: string,
    patch: { activePlaylistId?: string | null; pinnedArtworkId?: string | null; sleepMinutes?: number },
  ) => Promise<void>;
  onSimulateWake: (device: DeviceRecord) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export const DeviceManager: React.FC<Props> = ({
  devices,
  playlists,
  artworks,
  onCreate,
  onUpdate,
  onSimulateWake,
  onDelete,
}) => {
  const [name, setName] = useState('');
  const [location, setLocation] = useState('');
  const [orientation, setOrientation] = useState<'landscape' | 'portrait'>('landscape');
  const [sleepMinutes, setSleepMinutes] = useState(60);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await onCreate({
      name: name.trim(),
      location: location.trim(),
      orientation,
      sleepMinutes,
      activePlaylistId: playlists[0]?.id ?? null,
    });
    setName('');
    setLocation('');
  };

  return (
    <div className="two-col">
      <form className="card" onSubmit={handleCreate}>
        <div className="card-title">
          <span>Register ESP32-S3 Frame · 注册画框设备</span>
        </div>
        <div className="field">
          <label htmlFor="dev-name">Frame Name</label>
          <input
            id="dev-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Study Desk Frame"
            required
          />
        </div>
        <div className="field">
          <label htmlFor="dev-loc">Location</label>
          <input
            id="dev-loc"
            type="text"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Desk Easel (40° Landscape)"
          />
        </div>
        <div className="slider-grid">
          <div className="field">
            <label htmlFor="dev-orient">Orientation</label>
            <select
              id="dev-orient"
              value={orientation}
              onChange={(e) => setOrientation(e.target.value as 'landscape' | 'portrait')}
            >
              <option value="landscape">Landscape (800×480)</option>
              <option value="portrait">Portrait (480×800)</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor="dev-sleep">Deep Sleep (min)</label>
            <input
              id="dev-sleep"
              type="number"
              min={5}
              max={1440}
              value={sleepMinutes}
              onChange={(e) => setSleepMinutes(Number(e.target.value))}
            />
          </div>
        </div>
        <button type="submit" className="btn btn-primary">
          Register Frame · 注册设备
        </button>
      </form>

      <div className="list-stack">
        {devices.map((dev) => (
          <div key={dev.id} className="device-card">
            <div className="card-title">
              <span>{dev.name}</span>
              <span className="chip">{dev.id}</span>
            </div>
            <div className="telemetry-row">
              <span className="chip">Orientation: {dev.orientation}</span>
              <span className="chip">Wake: every {dev.sleepMinutes}m</span>
              <span className="chip">
                Battery: {dev.lastBatteryPct != null ? `${dev.lastBatteryPct}% (${dev.lastBatteryMv} mV)` : 'Awaiting boot'}
              </span>
              {dev.lastWakeReason && <span className="chip">Last Wake: {dev.lastWakeReason}</span>}
            </div>

            <div className="slider-grid">
              <div className="field">
                <label>Active Playlist</label>
                <select
                  value={dev.activePlaylistId || ''}
                  onChange={(e) =>
                    onUpdate(dev.id, { activePlaylistId: e.target.value || null, pinnedArtworkId: null })
                  }
                >
                  <option value="">None (Latest Artwork)</option>
                  {playlists.map((pl) => (
                    <option key={pl.id} value={pl.id}>
                      {pl.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Pinned Artwork (Overrides Playlist)</label>
                <select
                  value={dev.pinnedArtworkId || ''}
                  onChange={(e) => onUpdate(dev.id, { pinnedArtworkId: e.target.value || null })}
                >
                  <option value="">Follow Playlist</option>
                  {artworks.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="code-box" style={{ marginBottom: 10 }}>
              {`# ESP32-S3 Firmware Wakeup API (Bearer Auth)
GET  /api/devices/${dev.id}/next-frame
GET  /api/devices/${dev.id}/next-frame.epd6
POST /api/devices/${dev.id}/voice   (16kHz 16-bit mono WAV)
Authorization: Bearer ${dev.token}`}
            </div>

            <div className="btn-row">
              <button type="button" className="btn btn-primary btn-sm" onClick={() => onSimulateWake(dev)}>
                Simulate ESP32-S3 Wake Poll
              </button>
              <button type="button" className="btn btn-sm" onClick={() => onDelete(dev.id)}>
                Remove Device
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
