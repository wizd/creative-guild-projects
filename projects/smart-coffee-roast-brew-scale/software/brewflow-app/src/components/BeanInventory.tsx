import React, { useState } from 'react';
import type { Bean } from '../../shared/types';
import { api } from '../api';

interface BeanInventoryProps {
  beans: Bean[];
  onChanged: () => Promise<void>;
}

export const BeanInventory: React.FC<BeanInventoryProps> = ({ beans, onChanged }) => {
  const [name, setName] = useState('');
  const [roaster, setRoaster] = useState('');
  const [origin, setOrigin] = useState('');
  const [process, setProcess] = useState('Washed');
  const [roastLevel, setRoastLevel] = useState('Light');
  const [roastDate, setRoastDate] = useState('2026-12-30');
  const [initialWeightG, setInitialWeightG] = useState(250);
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !roaster.trim()) return;
    setSubmitting(true);
    try {
      await api.createBean({
        name,
        roaster,
        origin: origin || 'Single Origin',
        process,
        roastLevel,
        roastDate,
        initialWeightG,
        remainingWeightG: initialWeightG,
        notes,
      });
      setName('');
      setRoaster('');
      setOrigin('');
      setNotes('');
      await onChanged();
    } finally {
      setSubmitting(false);
    }
  };

  const adjustStock = async (bean: Bean, delta: number) => {
    await api.updateBean(bean.id, { remainingWeightG: Math.max(0, bean.remainingWeightG + delta) });
    await onChanged();
  };

  const handleDelete = async (id: number) => {
    await api.deleteBean(id);
    await onChanged();
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <form className="card" onSubmit={handleAdd} data-testid="add-bean-form">
        <div className="card-header">
          <div>
            <h2 className="card-title">Add Specialty Coffee Bean</h2>
            <p className="card-subtitle">Track roast freshness, origin, processing method, and remaining grams.</p>
          </div>
          <button type="submit" className="btn btn-primary" disabled={submitting} data-testid="add-bean-submit">
            {submitting ? 'Adding…' : 'Add Bean Bag'}
          </button>
        </div>

        <div className="grid-3">
          <div className="field-group">
            <label className="field-label" htmlFor="bean-name">Bean Name *</label>
            <input
              id="bean-name"
              className="input"
              required
              placeholder="e.g. Kenya Nyeri SL28"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="bean-roaster">Roaster *</label>
            <input
              id="bean-roaster"
              className="input"
              required
              placeholder="e.g. Nordic Light Lab"
              value={roaster}
              onChange={(e) => setRoaster(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="bean-origin">Origin / Altitude</label>
            <input
              id="bean-origin"
              className="input"
              placeholder="e.g. Kenya · Nyeri 1850m"
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="bean-process">Process</label>
            <select id="bean-process" className="select" value={process} onChange={(e) => setProcess(e.target.value)}>
              <option>Washed</option>
              <option>Natural</option>
              <option>Honey</option>
              <option>Anaerobic Washed</option>
              <option>Anaerobic Natural</option>
            </select>
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="bean-roast">Roast Level</label>
            <select id="bean-roast" className="select" value={roastLevel} onChange={(e) => setRoastLevel(e.target.value)}>
              <option>Light</option>
              <option>Light-Medium</option>
              <option>Medium</option>
              <option>Medium-Dark</option>
            </select>
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="bean-weight">Bag Weight (g)</label>
            <input
              id="bean-weight"
              type="number"
              className="input tabular"
              min={20}
              max={5000}
              value={initialWeightG}
              onChange={(e) => setInitialWeightG(Number(e.target.value) || 250)}
            />
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="bean-date">Roast Date</label>
            <input
              id="bean-date"
              type="date"
              className="input"
              value={roastDate}
              onChange={(e) => setRoastDate(e.target.value)}
            />
          </div>
          <div className="field-group" style={{ gridColumn: 'span 2' }}>
            <label className="field-label" htmlFor="bean-notes">Flavor Notes</label>
            <input
              id="bean-notes"
              className="input"
              placeholder="e.g. Blackcurrant, hibiscus, cane sugar"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>
        </div>
      </form>

      <div className="grid-3" data-testid="bean-inventory-grid">
        {beans.map((b) => {
          const pct = b.initialWeightG > 0 ? Math.min(100, (b.remainingWeightG / b.initialWeightG) * 100) : 0;
          const isLow = b.remainingWeightG <= 40;
          return (
            <div key={b.id} className="card" data-testid={`bean-card-${b.id}`}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
                <div>
                  <h3 className="card-title">{b.name}</h3>
                  <div className="card-subtitle">{b.roaster} · {b.origin}</div>
                </div>
                <span className="pill">
                  <span
                    className="status-dot"
                    style={{ background: isLow ? 'var(--status-warning)' : 'var(--status-good)' }}
                  />
                  {b.process}
                </span>
              </div>

              <div style={{ marginTop: 12, fontSize: 12.5, color: 'var(--text-secondary)' }}>
                Roast: <strong>{b.roastLevel}</strong> · Roasted <span className="tabular">{b.roastDate}</span>
              </div>
              {b.notes && (
                <div style={{ marginTop: 6, fontSize: 12.5, color: 'var(--text-primary)' }}>
                  “{b.notes}”
                </div>
              )}

              <div style={{ marginTop: 12 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Remaining Stock</span>
                  <span className="tabular" style={{ fontWeight: 600 }}>
                    {b.remainingWeightG.toFixed(0)}g / {b.initialWeightG.toFixed(0)}g
                  </span>
                </div>
                <div className="stock-bar-track">
                  <div
                    className="stock-bar-fill"
                    style={{
                      width: `${pct}%`,
                      background: isLow ? 'var(--status-warning)' : 'var(--series-1)',
                    }}
                  />
                </div>
              </div>

              <div className="controls-row" style={{ marginTop: 14, justifyContent: 'space-between' }}>
                <div className="controls-row">
                  <button type="button" className="btn btn-sm" onClick={() => adjustStock(b, -15)}>
                    -15g Dose
                  </button>
                  <button type="button" className="btn btn-sm" onClick={() => adjustStock(b, 50)}>
                    +50g
                  </button>
                </div>
                <button type="button" className="btn btn-sm btn-danger" onClick={() => handleDelete(b.id)}>
                  Delete
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
