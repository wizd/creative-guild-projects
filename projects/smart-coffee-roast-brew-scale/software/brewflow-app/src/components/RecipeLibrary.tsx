import React, { useState } from 'react';
import type { Recipe, RecipeStage } from '../../shared/types';
import { api } from '../api';

interface RecipeLibraryProps {
  recipes: Recipe[];
  onLoadIntoLive: (recipe: Recipe) => void;
  onChanged: () => Promise<void>;
}

export const RecipeLibrary: React.FC<RecipeLibraryProps> = ({ recipes, onLoadIntoLive, onChanged }) => {
  const [name, setName] = useState('');
  const [author, setAuthor] = useState('');
  const [method, setMethod] = useState('V60 02');
  const [doseG, setDoseG] = useState(16);
  const [targetWaterG, setTargetWaterG] = useState(256);
  const [waterTempC, setWaterTempC] = useState(93);
  const [grindSetting, setGrindSetting] = useState('23 clicks C40');
  const [description, setDescription] = useState('');
  const [bloomWeight, setBloomWeight] = useState(48);
  const [submitting, setSubmitting] = useState(false);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    try {
      const midWeight = Math.round(bloomWeight + (targetWaterG - bloomWeight) * 0.55);
      const stages: RecipeStage[] = [
        { label: 'Bloom', startSec: 0, endSec: 45, targetWeightG: bloomWeight, targetFlowGps: 4.5, kind: 'bloom' },
        { label: 'Main Pour 1', startSec: 45, endSec: 105, targetWeightG: midWeight, targetFlowGps: 4.2, kind: 'pour' },
        { label: 'Final Pour & Drawdown', startSec: 105, endSec: 180, targetWeightG: targetWaterG, targetFlowGps: 3.8, kind: 'pour' },
      ];
      await api.createRecipe({
        name,
        author: author || 'Custom Barista',
        method,
        doseG,
        targetWaterG,
        waterTempC,
        grindSetting,
        description,
        stages,
      });
      setName('');
      setAuthor('');
      setDescription('');
      await onChanged();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <div className="grid-3" data-testid="recipe-library-grid">
        {recipes.map((r) => (
          <div key={r.id} className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                <div>
                  <h3 className="card-title">{r.name}</h3>
                  <div className="card-subtitle">{r.author} · {r.method}</div>
                </div>
                <span className="pill">{r.isBuiltin ? 'Built-in' : 'Custom'}</span>
              </div>

              <div className="tabular" style={{ marginTop: 10, fontSize: 13, fontWeight: 600 }}>
                {r.doseG}g coffee → {r.targetWaterG}g water (1:{(r.targetWaterG / r.doseG).toFixed(1)}) · {r.waterTempC}°C
              </div>
              <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>
                Grind: {r.grindSetting}
              </div>
              {r.description && (
                <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', marginTop: 8 }}>{r.description}</p>
              )}

              <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 4 }}>
                {r.stages.map((st, idx) => (
                  <div
                    key={idx}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: 12,
                      padding: '4px 8px',
                      borderRadius: 6,
                      background: 'var(--surface-2)',
                    }}
                  >
                    <span>{idx + 1}. {st.label}</span>
                    <span className="tabular" style={{ color: 'var(--text-secondary)' }}>
                      {st.startSec}s–{st.endSec}s → {st.targetWeightG}g
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="controls-row" style={{ marginTop: 14, justifyContent: 'space-between' }}>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => onLoadIntoLive(r)}
                data-testid={`load-recipe-${r.slug}`}
              >
                Load into Live Brew
              </button>
              {!r.isBuiltin && (
                <button
                  type="button"
                  className="btn btn-sm btn-danger"
                  onClick={async () => {
                    await api.deleteRecipe(r.id);
                    await onChanged();
                  }}
                >
                  Delete
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      <form className="card" onSubmit={handleCreate} data-testid="add-recipe-form">
        <div className="card-header">
          <div>
            <h2 className="card-title">Create Custom Pour-Over Recipe</h2>
            <p className="card-subtitle">Generates bloom & multi-stage weight guide curves usable in Live Brew and Simulator.</p>
          </div>
          <button type="submit" className="btn btn-primary" disabled={submitting} data-testid="add-recipe-submit">
            {submitting ? 'Saving…' : 'Save Recipe'}
          </button>
        </div>

        <div className="grid-3">
          <div className="field-group">
            <label className="field-label" htmlFor="rec-name">Recipe Name *</label>
            <input
              id="rec-name"
              className="input"
              required
              placeholder="e.g. Sweet Iced Flash Brew"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-author">Author</label>
            <input
              id="rec-author"
              className="input"
              placeholder="e.g. Guild Barista"
              value={author}
              onChange={(e) => setAuthor(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-method">Dripper / Method</label>
            <input id="rec-method" className="input" value={method} onChange={(e) => setMethod(e.target.value)} />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-dose">Dose (g)</label>
            <input
              id="rec-dose"
              type="number"
              className="input tabular"
              value={doseG}
              onChange={(e) => setDoseG(Number(e.target.value) || 16)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-water">Target Water (g)</label>
            <input
              id="rec-water"
              type="number"
              className="input tabular"
              value={targetWaterG}
              onChange={(e) => setTargetWaterG(Number(e.target.value) || 256)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-bloom">Bloom Target (g)</label>
            <input
              id="rec-bloom"
              type="number"
              className="input tabular"
              value={bloomWeight}
              onChange={(e) => setBloomWeight(Number(e.target.value) || 48)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-temp">Water Temp (°C)</label>
            <input
              id="rec-temp"
              type="number"
              className="input tabular"
              value={waterTempC}
              onChange={(e) => setWaterTempC(Number(e.target.value) || 93)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-grind">Grind Setting</label>
            <input
              id="rec-grind"
              className="input"
              value={grindSetting}
              onChange={(e) => setGrindSetting(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="rec-desc">Notes</label>
            <input
              id="rec-desc"
              className="input"
              placeholder="Pour height & agitation notes"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
        </div>
      </form>
    </div>
  );
};
