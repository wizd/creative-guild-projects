import React, { useState } from 'react';
import type { AxisMappingConfig, PacketLogEntry } from '../engine/types';

interface Props {
  logs: PacketLogEntry[];
  mappings: AxisMappingConfig[];
  onImportMappings: (next: AxisMappingConfig[]) => void;
  onClearLogs: () => void;
  hwStatus: string;
  onConnectWebMidi: () => void;
  onConnectBle: () => void;
  lang: 'zh' | 'en';
}

export const PacketMonitor: React.FC<Props> = ({
  logs,
  mappings,
  onImportMappings,
  onClearLogs,
  hwStatus,
  onConnectWebMidi,
  onConnectBle,
  lang,
}) => {
  const [filter, setFilter] = useState<'ALL' | 'BLE-MIDI' | 'USB-MIDI' | 'WiFi-OSC'>('ALL');
  const [exportJson, setExportJson] = useState<string>('');

  const filtered = filter === 'ALL' ? logs : logs.filter((l) => l.protocol === filter);

  const handleExport = () => {
    setExportJson(JSON.stringify({ schema: 'pipocube-mapping-v2', mappings }, null, 2));
  };

  const handleImport = () => {
    try {
      const parsed = JSON.parse(exportJson) as { mappings?: AxisMappingConfig[] };
      if (Array.isArray(parsed.mappings) && parsed.mappings.length >= 5) {
        onImportMappings(parsed.mappings);
      }
    } catch {
      // ignore invalid manual edits
    }
  };

  return (
    <section className="panel monitor-panel" aria-label="Protocol Packet Monitor">
      <div className="panel-header">
        <div>
          <h2>{lang === 'zh' ? '实时 BLE-MIDI / USB-MIDI / OSC 报文监控' : 'Live BLE-MIDI / USB-MIDI / OSC Monitor'}</h2>
          <p className="subtitle" data-testid="hw-status">{hwStatus}</p>
        </div>
        <div className="btn-row">
          <button type="button" className="btn btn-ghost" onClick={onConnectBle}>
            BLE-MIDI
          </button>
          <button type="button" className="btn btn-ghost" onClick={onConnectWebMidi}>
            WebMIDI
          </button>
          <button type="button" className="btn btn-ghost" onClick={handleExport} data-testid="btn-export-json">
            {lang === 'zh' ? '导出预设 JSON' : 'Export JSON'}
          </button>
        </div>
      </div>

      <div className="filter-bar">
        {(['ALL', 'BLE-MIDI', 'USB-MIDI', 'WiFi-OSC'] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            className={`pill ${filter === tab ? 'pill-active' : ''}`}
            onClick={() => setFilter(tab)}
          >
            {tab}
          </button>
        ))}
        <button type="button" className="pill" onClick={onClearLogs}>
          {lang === 'zh' ? '清空' : 'Clear'}
        </button>
      </div>

      <div className="packet-list mono" data-testid="packet-log-list">
        {filtered.length === 0 ? (
          <div className="muted">
            {lang === 'zh' ? '拖动 3D 魔方或滑块以生成实时 MIDI / OSC 报文...' : 'Move the 3D cube or sliders to stream MIDI / OSC packets...'}
          </div>
        ) : (
          filtered.slice(0, 14).map((entry) => (
            <div key={entry.id} className="packet-row">
              <span className={`proto-badge proto-${entry.protocol.toLowerCase()}`}>{entry.protocol}</span>
              <span className="packet-summary">{entry.summary}</span>
              <span className="packet-hex">{entry.hex}</span>
            </div>
          ))
        )}
      </div>

      {exportJson && (
        <div className="json-drawer" data-testid="json-export-drawer">
          <textarea
            value={exportJson}
            onChange={(e) => setExportJson(e.target.value)}
            rows={5}
            className="mono"
          />
          <div className="btn-row">
            <button type="button" className="btn btn-primary" onClick={handleImport}>
              {lang === 'zh' ? '应用 JSON 到映射器' : 'Apply JSON'}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => setExportJson('')}>
              {lang === 'zh' ? '关闭' : 'Close'}
            </button>
          </div>
        </div>
      )}
    </section>
  );
};
