import React, { useState } from 'react';
import type { ArtworkRecord, PlaylistRecord } from '../../shared/types';

interface Props {
  playlists: PlaylistRecord[];
  artworks: ArtworkRecord[];
  onCreate: (payload: { name: string; description: string; rotationMinutes: number; artworkIds: string[] }) => Promise<void>;
  onUpdate: (id: string, payload: { rotationMinutes?: number; artworkIds?: string[] }) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export const PlaylistManager: React.FC<Props> = ({ playlists, artworks, onCreate, onUpdate, onDelete }) => {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [rotationMinutes, setRotationMinutes] = useState(120);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await onCreate({
      name: name.trim(),
      description: description.trim(),
      rotationMinutes,
      artworkIds: artworks.slice(0, 3).map((a) => a.id),
    });
    setName('');
    setDescription('');
  };

  const toggleItem = (pl: PlaylistRecord, artId: string) => {
    const exists = pl.artworkIds.includes(artId);
    const next = exists ? pl.artworkIds.filter((id) => id !== artId) : [...pl.artworkIds, artId];
    void onUpdate(pl.id, { artworkIds: next });
  };

  return (
    <div className="two-col">
      <form className="card" onSubmit={handleCreate}>
        <div className="card-title">
          <span>New Rotation Playlist · 新建定时换画列表</span>
        </div>
        <div className="field">
          <label htmlFor="pl-name">Playlist Name</label>
          <input
            id="pl-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Morning Zen Rotation"
            required
          />
        </div>
        <div className="field">
          <label htmlFor="pl-desc">Description</label>
          <input
            id="pl-desc"
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Rotates curated 6-color ink pieces"
          />
        </div>
        <div className="field">
          <label htmlFor="pl-rot">Rotation Interval (minutes)</label>
          <input
            id="pl-rot"
            type="number"
            min={5}
            max={1440}
            value={rotationMinutes}
            onChange={(e) => setRotationMinutes(Number(e.target.value))}
          />
        </div>
        <button type="submit" className="btn btn-primary">
          Create Playlist · 创建播放列表
        </button>
      </form>

      <div className="list-stack">
        {playlists.map((pl) => (
          <div key={pl.id} className="playlist-card">
            <div className="card-title">
              <span>{pl.name}</span>
              <span className="chip">Every {pl.rotationMinutes} min · {pl.artworkIds.length} artworks</span>
            </div>
            {pl.description && <p className="art-prompt" style={{ marginBottom: 10 }}>{pl.description}</p>}
            <div className="btn-row" style={{ marginBottom: 10 }}>
              {artworks.map((a) => {
                const active = pl.artworkIds.includes(a.id);
                return (
                  <button
                    key={a.id}
                    type="button"
                    className={`btn btn-sm ${active ? 'btn-primary' : ''}`}
                    onClick={() => toggleItem(pl, a.id)}
                  >
                    {active ? '✓ ' : '+ '}
                    {a.title}
                  </button>
                );
              })}
            </div>
            <div className="btn-row">
              <button type="button" className="btn btn-sm" onClick={() => onDelete(pl.id)}>
                Delete Playlist
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
