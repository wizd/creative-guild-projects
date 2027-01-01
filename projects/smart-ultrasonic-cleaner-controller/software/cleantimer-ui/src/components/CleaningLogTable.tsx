import React, { useState } from 'react';
import { CleaningLogEntry, logsToCsv } from '../domain/storage';

interface Props {
  logs: CleaningLogEntry[];
}

export const CleaningLogTable: React.FC<Props> = ({ logs }) => {
  const [filter, setFilter] = useState<'ALL' | 'COMPLETED' | 'FAULT'>('ALL');

  const filtered = logs.filter((l) => {
    if (filter === 'ALL') return true;
    return l.status === filter;
  });

  const handleDownloadCsv = () => {
    const csv = logsToCsv(logs);
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'cleantimer-tank-logs.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="card" data-testid="log-table-card">
      <div className="card-header">
        <div>
          <h3>槽体清洗记录台账 · Tank Cleaning Logbook</h3>
          <p className="card-sub">自动记录每次清洗工艺、峰值水温、除气脉冲模式与安全互锁触发事件</p>
        </div>
        <div className="btn-row">
          <select
            aria-label="过滤记录状态"
            value={filter}
            onChange={(e) => setFilter(e.target.value as 'ALL' | 'COMPLETED' | 'FAULT')}
          >
            <option value="ALL">全部记录 ({logs.length})</option>
            <option value="COMPLETED">正常完成</option>
            <option value="FAULT">安全告警拦截</option>
          </select>
          <button type="button" className="btn btn-secondary" onClick={handleDownloadCsv}>
            导出 CSV
          </button>
        </div>
      </div>

      <div className="table-wrap">
        <table className="log-table">
          <thead>
            <tr>
              <th>时间</th>
              <th>清洗工艺</th>
              <th>除气模式</th>
              <th>时长</th>
              <th>峰值水温</th>
              <th>状态</th>
              <th>清洗液 / 备注</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((entry) => (
              <tr key={entry.id}>
                <td className="mono">{entry.timestamp}</td>
                <td><strong>{entry.recipeName}</strong></td>
                <td className="mono">{entry.degasSummary}</td>
                <td className="mono">{Math.round(entry.durationSec / 60)} min</td>
                <td className="mono">{entry.peakTempC.toFixed(1)}°C</td>
                <td>
                  <span className={`tag tag-${entry.status.toLowerCase()}`}>
                    {entry.status === 'FAULT' ? `FAULT (${entry.faultCode})` : entry.status}
                  </span>
                </td>
                <td className="muted">{entry.fluidNote}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
