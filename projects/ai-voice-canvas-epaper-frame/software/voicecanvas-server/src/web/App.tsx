import React, { useCallback, useEffect, useState } from 'react';
import type {
  AdapterName,
  ArtworkRecord,
  DeviceRecord,
  DitherOptions,
  PlaylistRecord,
  ProceduralStyle,
  ServerConfigInfo,
} from '../shared/types';
import { CreateStudio } from './components/CreateStudio';
import { DeviceManager } from './components/DeviceManager';
import { FramePreview } from './components/FramePreview';
import { GalleryGrid } from './components/GalleryGrid';
import { PlaylistManager } from './components/PlaylistManager';

type TabId = 'studio' | 'gallery' | 'playlists' | 'devices';

export default function App() {
  const [tab, setTab] = useState<TabId>('studio');
  const [config, setConfig] = useState<ServerConfigInfo | null>(null);
  const [artworks, setArtworks] = useState<ArtworkRecord[]>([]);
  const [playlists, setPlaylists] = useState<PlaylistRecord[]>([]);
  const [devices, setDevices] = useState<DeviceRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [cacheBust, setCacheBust] = useState(1);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const notify = useCallback((msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 3200);
  }, []);

  const refreshAll = useCallback(async () => {
    const [cfgRes, artRes, plRes, devRes] = await Promise.all([
      fetch('/api/config'),
      fetch('/api/artworks'),
      fetch('/api/playlists'),
      fetch('/api/devices'),
    ]);
    const cfg = (await cfgRes.json()) as ServerConfigInfo;
    const { artworks: arts } = (await artRes.json()) as { artworks: ArtworkRecord[] };
    const { playlists: pls } = (await plRes.json()) as { playlists: PlaylistRecord[] };
    const { devices: devs } = (await devRes.json()) as { devices: DeviceRecord[] };
    setConfig(cfg);
    setArtworks(arts);
    setPlaylists(pls);
    setDevices(devs);
    setSelectedId((prev) => (prev && arts.some((a) => a.id === prev) ? prev : arts[0]?.id ?? null));
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const selectedArtwork = artworks.find((a) => a.id === selectedId) || artworks[0] || null;

  const handleGenerate = async (payload: {
    prompt: string;
    style: ProceduralStyle;
    adapter: AdapterName;
    sourceType: 'text' | 'voice';
    ditherOptions: DitherOptions;
  }) => {
    setBusy(true);
    try {
      const res = await fetch('/api/artworks/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Generation failed');
      await refreshAll();
      setSelectedId(data.artwork.id);
      setCacheBust((n) => n + 1);
      notify(`Created "${data.artwork.title}" (192.0 KB .epd6 ready)`);
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Generation failed');
    } finally {
      setBusy(false);
    }
  };

  const handleUpload = async (payload: { title: string; imageBase64: string; ditherOptions: DitherOptions }) => {
    setBusy(true);
    try {
      const res = await fetch('/api/artworks/upload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Upload failed');
      await refreshAll();
      setSelectedId(data.artwork.id);
      setCacheBust((n) => n + 1);
      notify(`Converted "${data.artwork.title}" to 6-color Spectra 6 bitmap`);
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setBusy(false);
    }
  };

  const handleRedither = async (artworkId: string, ditherOptions: DitherOptions) => {
    setBusy(true);
    try {
      const res = await fetch(`/api/artworks/${artworkId}/redither`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ditherOptions }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Re-dither failed');
      await refreshAll();
      setCacheBust((n) => n + 1);
      notify(`Updated 6-color dither (${ditherOptions.algorithm}, CRC32 0x${(data.artwork.crc32 >>> 0).toString(16)})`);
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Re-dither failed');
    } finally {
      setBusy(false);
    }
  };

  const handlePushToDevice = async (deviceId: string, artworkId: string) => {
    const res = await fetch(`/api/devices/${deviceId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pinnedArtworkId: artworkId }),
    });
    if (res.ok) {
      await refreshAll();
      notify(`Pinned artwork to device ${deviceId} for next wakeup`);
    }
  };

  const handleDeleteArtwork = async (id: string) => {
    const res = await fetch(`/api/artworks/${id}`, { method: 'DELETE' });
    if (res.ok) {
      await refreshAll();
      notify('Artwork deleted');
    }
  };

  const handleSimulateWake = async (dev: DeviceRecord) => {
    await fetch(`/api/devices/${dev.id}/telemetry`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${dev.token}` },
      body: JSON.stringify({ batteryMv: 4065, batteryPct: 88, rssi: -54, wakeReason: 'rtc_timer', firmwareVersion: '1.0.0' }),
    });
    const nextRes = await fetch(`/api/devices/${dev.id}/next-frame`, {
      headers: { Authorization: `Bearer ${dev.token}` },
    });
    const meta = await nextRes.json();
    await refreshAll();
    notify(`Frame "${dev.name}" pulled "${meta.title}" (${meta.sizeBytes} bytes, sleep ${meta.sleepSeconds}s)`);
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-seal">墨</div>
          <div>
            <h1>VoiceCanvas Studio</h1>
            <p>7.3&quot; 6-Color Spectra E-Paper · Voice-to-Art Self-Hosted Gallery (#61 MIT)</p>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Main navigation">
          <button type="button" className={`nav-tab ${tab === 'studio' ? 'active' : ''}`} onClick={() => setTab('studio')}>
            Studio &amp; Dither Lab
          </button>
          <button type="button" className={`nav-tab ${tab === 'gallery' ? 'active' : ''}`} onClick={() => setTab('gallery')}>
            Gallery ({artworks.length})
          </button>
          <button type="button" className={`nav-tab ${tab === 'playlists' ? 'active' : ''}`} onClick={() => setTab('playlists')}>
            Playlists ({playlists.length})
          </button>
          <button type="button" className={`nav-tab ${tab === 'devices' ? 'active' : ''}`} onClick={() => setTab('devices')}>
            Frames &amp; API ({devices.length})
          </button>
        </nav>

        <div className="status-pill">800×480 Spectra 6 · Ready</div>
      </header>

      <main>
        {tab === 'studio' && (
          <div className="studio-grid">
            <FramePreview
              artwork={selectedArtwork}
              cacheBust={cacheBust}
              devices={devices}
              onPushToDevice={handlePushToDevice}
            />
            <CreateStudio
              config={config}
              selectedArtwork={selectedArtwork}
              busy={busy}
              onGenerate={handleGenerate}
              onUpload={handleUpload}
              onRedither={handleRedither}
            />
          </div>
        )}

        {tab === 'gallery' && (
          <GalleryGrid
            artworks={artworks}
            selectedId={selectedArtwork?.id ?? null}
            cacheBust={cacheBust}
            devices={devices}
            onSelect={(art) => {
              setSelectedId(art.id);
              setTab('studio');
            }}
            onPushToDevice={handlePushToDevice}
            onDelete={handleDeleteArtwork}
          />
        )}

        {tab === 'playlists' && (
          <PlaylistManager
            playlists={playlists}
            artworks={artworks}
            onCreate={async (payload) => {
              const res = await fetch('/api/playlists', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
              });
              if (res.ok) {
                await refreshAll();
                notify(`Created playlist "${payload.name}"`);
              }
            }}
            onUpdate={async (id, patch) => {
              const res = await fetch(`/api/playlists/${id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(patch),
              });
              if (res.ok) await refreshAll();
            }}
            onDelete={async (id) => {
              const res = await fetch(`/api/playlists/${id}`, { method: 'DELETE' });
              if (res.ok) {
                await refreshAll();
                notify('Playlist removed');
              }
            }}
          />
        )}

        {tab === 'devices' && (
          <DeviceManager
            devices={devices}
            playlists={playlists}
            artworks={artworks}
            onCreate={async (payload) => {
              const res = await fetch('/api/devices', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
              });
              if (res.ok) {
                await refreshAll();
                notify(`Registered frame "${payload.name}"`);
              }
            }}
            onUpdate={async (id, patch) => {
              const res = await fetch(`/api/devices/${id}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(patch),
              });
              if (res.ok) {
                await refreshAll();
                notify('Updated frame configuration');
              }
            }}
            onSimulateWake={handleSimulateWake}
            onDelete={async (id) => {
              const res = await fetch(`/api/devices/${id}`, { method: 'DELETE' });
              if (res.ok) {
                await refreshAll();
                notify('Frame removed');
              }
            }}
          />
        )}
      </main>

      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </div>
  );
}
