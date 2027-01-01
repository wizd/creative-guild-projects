import React, { useMemo, useRef, useState } from 'react';
import { FACE_METAS } from '../core/cubeEngine';
import { FocusSession, HeatmapDay, buildHeatmap } from '../core/heatmap';
import {
  FLASH_CAPACITY,
  exportSessionsToCsv,
  exportSessionsToJson,
  parseImportedHistory,
} from '../core/storage';

interface FocusHeatmapProps {
  lang: 'zh' | 'en';
  sessions: FocusSession[];
  faceMinutes: readonly number[];
  referenceDateIso: string;
  onImportSessions: (sessions: FocusSession[]) => void;
  onLoadDemo: () => void;
}

export const FocusHeatmap: React.FC<FocusHeatmapProps> = ({
  lang,
  sessions,
  faceMinutes,
  referenceDateIso,
  onImportSessions,
  onLoadDemo,
}) => {
  const [hovered, setHovered] = useState<HeatmapDay | null>(null);
  const [feedback, setFeedback] = useState<{ ok: boolean; msg: string } | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const summary = useMemo(
    () => buildHeatmap(sessions, referenceDateIso, 52),
    [sessions, referenceDateIso],
  );

  const maxFaceMins = Math.max(1, ...summary.byFaceMinutes);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const imported = parseImportedHistory(text);
      onImportSessions(imported);
      setFeedback({
        ok: true,
        msg:
          lang === 'zh'
            ? `成功导入 ${imported.length} 条专注记录，已刷新每日热力图。`
            : `Imported ${imported.length} focus sessions and updated heatmap.`,
      });
    } catch (err) {
      setFeedback({
        ok: false,
        msg: err instanceof Error ? err.message : 'Failed to parse history file',
      });
    } finally {
      e.target.value = '';
    }
  };

  const downloadBlob = (content: string, filename: string, mime: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <section className="card" data-testid="focus-heatmap-section">
      <div className="card-head">
        <div>
          <h2 className="card-title">
            {lang === 'zh' ? '每日专注热力图 & Flash 历史记录' : 'Daily Focus Heatmap & Flash Session Log'}
          </h2>
          <p className="card-sub">
            {lang === 'zh'
              ? '同步 W25Q16 内置最近 200 次专注记录 · 支持 JSON / CSV 导入与导出'
              : 'Synced with W25Q16 200-session Flash ring buffer · Import/Export JSON & CSV'}
          </p>
        </div>

        <div className="sim-controls">
          <input
            ref={fileInputRef}
            type="file"
            accept=".json,.csv,application/json,text/csv"
            style={{ display: 'none' }}
            onChange={handleFileChange}
            data-testid="history-file-input"
          />
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => fileInputRef.current?.click()}
            data-testid="btn-import-history"
          >
            {lang === 'zh' ? '导入记录 (JSON/CSV)' : 'Import JSON / CSV'}
          </button>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() =>
              downloadBlob(exportSessionsToJson(sessions), 'studyfocus-sessions.json', 'application/json')
            }
          >
            {lang === 'zh' ? '导出 JSON' : 'Export JSON'}
          </button>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() =>
              downloadBlob(exportSessionsToCsv(sessions), 'studyfocus-sessions.csv', 'text/csv')
            }
          >
            {lang === 'zh' ? '导出 CSV' : 'Export CSV'}
          </button>
          <button type="button" className="btn btn-sm" onClick={onLoadDemo}>
            {lang === 'zh' ? '载入示例数据' : 'Load Demo'}
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="kpi-strip">
        <div className="kpi-tile">
          <div className="kpi-label">{lang === 'zh' ? '累计专注时长' : 'Total Focus Time'}</div>
          <div className="kpi-value" data-testid="kpi-total-minutes">
            {(summary.totalMinutes / 60).toFixed(1)}h
          </div>
        </div>
        <div className="kpi-tile">
          <div className="kpi-label">{lang === 'zh' ? '已记录 / Flash 容量' : 'Flash Ring Slots'}</div>
          <div className="kpi-value" data-testid="kpi-session-count">
            {summary.totalSessions} / {FLASH_CAPACITY}
          </div>
        </div>
        <div className="kpi-tile">
          <div className="kpi-label">{lang === 'zh' ? '当前连续专注' : 'Current Streak'}</div>
          <div className="kpi-value" data-testid="kpi-streak">
            {summary.currentStreakDays} {lang === 'zh' ? '天' : 'days'}
          </div>
        </div>
        <div className="kpi-tile">
          <div className="kpi-label">{lang === 'zh' ? '单日最高专注' : 'Best Day'}</div>
          <div className="kpi-value">{summary.bestDayMinutes}m</div>
        </div>
      </div>

      {/* GitHub-Style Heatmap Grid */}
      <div className="heatmap-scroller">
        <div className="heatmap-grid" role="grid" aria-label="Daily focus heatmap" data-testid="heatmap-grid">
          {summary.weeks.map((week, wIdx) => (
            <div key={wIdx} className="heatmap-week" role="row">
              {week.map((day) => (
                <div
                  key={day.date}
                  role="gridcell"
                  className={`heatmap-cell level-${day.level}`}
                  title={`${day.date}: ${day.totalMinutes} min (${day.sessionCount} sessions)`}
                  data-date={day.date}
                  data-minutes={day.totalMinutes}
                  onMouseEnter={() => setHovered(day)}
                  onFocus={() => setHovered(day)}
                  tabIndex={0}
                />
              ))}
            </div>
          ))}
        </div>
      </div>

      <div className="heatmap-footer">
        <div data-testid="heatmap-hover-info">
          {hovered
            ? lang === 'zh'
              ? `${hovered.date} · 专注 ${hovered.totalMinutes} 分钟 · ${hovered.sessionCount} 次时段`
              : `${hovered.date} · ${hovered.totalMinutes} min · ${hovered.sessionCount} sessions`
            : lang === 'zh'
              ? `过去 52 周共完成 ${summary.completedSessions} 次完整专注（悬停方块查看单日详情）`
              : `${summary.completedSessions} completed sessions over 52 weeks (hover any cell)`}
        </div>
        <div className="legend-swatches">
          <span>{lang === 'zh' ? '少' : 'Less'}</span>
          <span className="swatch level-0" />
          <span className="swatch level-1" />
          <span className="swatch level-2" />
          <span className="swatch level-3" />
          <span className="swatch level-4" />
          <span>{lang === 'zh' ? '多' : 'More'}</span>
        </div>
      </div>

      {/* 6-Face Distribution Breakdown */}
      <div className="face-bars">
        {FACE_METAS.map((f) => {
          const mins = summary.byFaceMinutes[f.index];
          const pct = Math.round((mins / maxFaceMins) * 100);
          return (
            <div key={f.axis} className="face-bar-col">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11.5, fontWeight: 600 }}>
                <span>
                  {f.axis} ({faceMinutes[f.index]}m)
                </span>
                <span>{mins}m</span>
              </div>
              <div className="face-bar-track">
                <div className="face-bar-fill" style={{ width: `${pct}%` }} />
              </div>
            </div>
          );
        })}
      </div>

      {feedback && (
        <div className={`import-banner ${feedback.ok ? '' : 'error'}`} data-testid="import-feedback">
          {feedback.msg}
        </div>
      )}
    </section>
  );
};
