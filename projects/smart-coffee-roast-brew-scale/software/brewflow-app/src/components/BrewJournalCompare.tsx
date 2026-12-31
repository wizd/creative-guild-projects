import React, { useMemo, useState } from 'react';
import type { BrewRecord, FlavorScores } from '../../shared/types';
import { api } from '../api';
import { FlavorRadarChart } from './FlavorRadarChart';
import { WeightFlowCharts } from './WeightFlowCharts';

interface BrewJournalCompareProps {
  brews: BrewRecord[];
  onChanged: () => Promise<void>;
}

const SLOTS = ['var(--series-1)', 'var(--series-2)', 'var(--series-3)'] as const;

// Color follows the entity ID, never current filter rank (dataviz anti-recolor rule)
function colorForBrewId(id: number): string {
  return SLOTS[Math.abs(id - 1) % SLOTS.length];
}

function fmtDur(ms: number): string {
  const s = Math.max(0, Math.round(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

export const BrewJournalCompare: React.FC<BrewJournalCompareProps> = ({ brews, onChanged }) => {
  // Default compare up to first 2 brews
  const [selectedIds, setSelectedIds] = useState<number[]>(() => brews.slice(0, 2).map((b) => b.id));
  const [editingBrew, setEditingBrew] = useState<BrewRecord | null>(null);
  const [editScores, setEditScores] = useState<FlavorScores>({
    acidity: 8, sweetness: 8, body: 8, clarity: 8, aftertaste: 8, balance: 8,
  });
  const [editNotes, setEditNotes] = useState('');

  React.useEffect(() => {
    setSelectedIds((prev) => {
      const valid = prev.filter((id) => brews.some((b) => b.id === id));
      if (valid.length === 0 && brews.length > 0) {
        return brews.slice(0, Math.min(2, brews.length)).map((b) => b.id);
      }
      return valid;
    });
  }, [brews]);

  const toggleSelect = (id: number) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) {
        return prev.length > 1 ? prev.filter((x) => x !== id) : prev;
      }
      // Validated 3-slot all-pairs cap (never cycle past 3 overlapping series)
      if (prev.length >= 3) {
        return [...prev.slice(1), id];
      }
      return [...prev, id];
    });
  };

  const comparedBrews = useMemo(
    () => brews.filter((b) => selectedIds.includes(b.id)),
    [brews, selectedIds],
  );

  const openScoreEditor = (brew: BrewRecord) => {
    setEditingBrew(brew);
    setEditScores({ ...brew.scores });
    setEditNotes(brew.tastingNotes);
  };

  const saveScoreEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingBrew) return;
    await api.updateBrew(editingBrew.id, { scores: editScores, tastingNotes: editNotes });
    setEditingBrew(null);
    await onChanged();
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Comparison Visuals: Flavor Radar + Overlaid Weight/Flow Curves */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Sensory Flavor Radar Comparison</h2>
              <p className="card-subtitle">Select up to 3 historical brews below to compare sensory profiles.</p>
            </div>
          </div>
          <FlavorRadarChart
            series={comparedBrews.map((b) => ({
              id: String(b.id),
              label: `${b.title} (${b.overallScore})`,
              colorVar: colorForBrewId(b.id),
              scores: b.scores,
            }))}
          />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Side-by-Side Brew Telemetry</h2>
              <p className="card-subtitle">Key extraction parameters & peak flow rate across selected brews.</p>
            </div>
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Brew</th>
                  <th>Ratio</th>
                  <th>Yield</th>
                  <th>Time</th>
                  <th>Avg / Peak Flow</th>
                  <th>Score</th>
                </tr>
              </thead>
              <tbody>
                {comparedBrews.map((b) => (
                  <tr key={b.id}>
                    <td>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                        <span className="legend-swatch" style={{ background: colorForBrewId(b.id) }} />
                        <strong>{b.title}</strong>
                      </span>
                      <div style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
                        {b.beanName || 'Unassigned bean'} · {b.waterTempC}°C
                      </div>
                    </td>
                    <td className="tabular">1:{b.ratio.toFixed(1)}</td>
                    <td className="tabular">{b.finalWeightG.toFixed(1)}g</td>
                    <td className="tabular">{fmtDur(b.durationMs)}</td>
                    <td className="tabular">
                      {b.avgFlowGps.toFixed(1)} / {b.peakFlowGps.toFixed(1)} g/s
                    </td>
                    <td className="tabular" style={{ fontWeight: 650 }}>{b.overallScore.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Overlaid Weight & Flow Curves */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Historical Curve Overlay (Weight & Flow Rate)</h2>
            <p className="card-subtitle">Color stays locked to each brew ID when toggling comparisons.</p>
          </div>
        </div>
        <WeightFlowCharts
          titlePrefix="Compare · "
          series={comparedBrews.map((b) => ({
            id: String(b.id),
            label: b.title,
            colorVar: colorForBrewId(b.id),
            points: b.curve,
          }))}
        />
      </div>

      {/* Historical Brew Log Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Brew History Log ({brews.length})</h2>
            <p className="card-subtitle">Check up to 3 brews to compare, or edit any brew’s sensory radar scores.</p>
          </div>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table className="data-table" data-testid="brew-history-table">
            <thead>
              <tr>
                <th>Compare</th>
                <th>Brew Title & Notes</th>
                <th>Bean / Recipe</th>
                <th>Dose → Yield</th>
                <th>Time</th>
                <th>Score</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {brews.map((b) => {
                const checked = selectedIds.includes(b.id);
                return (
                  <tr key={b.id} data-testid={`brew-row-${b.id}`}>
                    <td>
                      <input
                        type="checkbox"
                        checked={checked}
                        aria-label={`Compare ${b.title}`}
                        onChange={() => toggleSelect(b.id)}
                      />
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{b.title}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{b.tastingNotes}</div>
                    </td>
                    <td>
                      <div>{b.beanName || '—'}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>{b.recipeName || 'Custom'}</div>
                    </td>
                    <td className="tabular">
                      {b.doseG}g → {b.finalWeightG.toFixed(1)}g (1:{b.ratio.toFixed(1)})
                    </td>
                    <td className="tabular">{fmtDur(b.durationMs)}</td>
                    <td className="tabular" style={{ fontWeight: 650 }}>{b.overallScore.toFixed(1)}</td>
                    <td>
                      <div className="controls-row">
                        <button
                          type="button"
                          className="btn btn-sm"
                          onClick={() => openScoreEditor(b)}
                          data-testid={`edit-score-${b.id}`}
                        >
                          Rate Flavor
                        </button>
                        <button
                          type="button"
                          className="btn btn-sm btn-danger"
                          onClick={async () => {
                            await api.deleteBrew(b.id);
                            await onChanged();
                          }}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Flavor Score Editor Modal */}
      {editingBrew && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Edit Flavor Radar Scores">
          <form className="modal-card" onSubmit={saveScoreEdit} data-testid="score-editor-modal">
            <div className="card-header">
              <div>
                <h2 className="card-title">Edit Flavor Radar — {editingBrew.title}</h2>
                <p className="card-subtitle">Adjust 1–10 sensory attributes to recalculate SCA-style overall score.</p>
              </div>
            </div>

            <div className="grid-2" style={{ marginBottom: 14 }}>
              {(['acidity', 'sweetness', 'body', 'clarity', 'aftertaste', 'balance'] as const).map((axis) => (
                <div key={axis} className="field-group">
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5 }}>
                    <span style={{ textTransform: 'capitalize' }}>{axis}</span>
                    <strong className="tabular">{editScores[axis].toFixed(1)}</strong>
                  </div>
                  <input
                    type="range"
                    min={1}
                    max={10}
                    step={0.5}
                    value={editScores[axis]}
                    data-testid={`slider-${axis}`}
                    onChange={(e) => setEditScores((s) => ({ ...s, [axis]: Number(e.target.value) }))}
                  />
                </div>
              ))}
            </div>

            <div className="field-group" style={{ marginBottom: 16 }}>
              <label className="field-label" htmlFor="edit-tasting-notes">Tasting Notes</label>
              <textarea
                id="edit-tasting-notes"
                className="textarea"
                rows={3}
                value={editNotes}
                onChange={(e) => setEditNotes(e.target.value)}
              />
            </div>

            <div className="controls-row" style={{ justifyContent: 'flex-end' }}>
              <button type="button" className="btn" onClick={() => setEditingBrew(null)}>
                Cancel
              </button>
              <button type="submit" className="btn btn-primary" data-testid="save-score-submit">
                Save Scores
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
