import { useState } from "react";
import { formatDurationMinutes } from "../utils/circadian";
import type { HistoryNightItem, Lang } from "../types";

interface WeeklyTrendChartProps {
  history: HistoryNightItem[];
  lang: Lang;
}

export function WeeklyTrendChart({ history, lang }: WeeklyTrendChartProps) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [selectedIdx, setSelectedIdx] = useState<number>(history.length - 1);

  const W = 760;
  const H = 220;
  const padL = 42;
  const padR = 16;
  const padT = 18;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const maxHours = 10;

  const yOf = (hours: number) => padT + plotH - (Math.min(maxHours, hours) / maxHours) * plotH;
  const groupW = plotW / Math.max(1, history.length);
  const barW = Math.min(22, groupW * 0.28);
  const barGap = 4; // >= 2px surface gap between adjacent bars per dataviz spec

  const activeItem = history[hoveredIdx ?? selectedIdx] ?? history[history.length - 1];

  return (
    <section className="panel" aria-label={lang === "zh" ? "近7晚在床与安静睡眠趋势" : "7-Night In-Bed & Calm Sleep Trend"}>
      <div className="panel-head">
        <div>
          <h2 className="panel-title">
            {lang === "zh" ? "近 7 晚在床时长与安静睡眠趋势" : "7-Night In-Bed vs. Calm Sleep Duration"}
          </h2>
          <p className="panel-subtitle">
            {activeItem
              ? lang === "zh"
                ? `选中 ${activeItem.date}：在床 ${formatDurationMinutes(activeItem.in_bed_minutes, "zh")} · 安静 ${formatDurationMinutes(activeItem.calm_sleep_minutes, "zh")} · 翻身 ${activeItem.toss_count} 次 · 起夜 ${activeItem.night_exit_count} 次`
                : `${activeItem.date}: In-Bed ${formatDurationMinutes(activeItem.in_bed_minutes, "en")} · Calm ${formatDurationMinutes(activeItem.calm_sleep_minutes, "en")} · ${activeItem.toss_count} tosses`
              : ""}
          </p>
        </div>
      </div>

      <div className="legend-row">
        <span className="legend-item">
          <span className="legend-mark" style={{ background: "var(--series-1)" }} />
          <span>{lang === "zh" ? "在床总时长 (小时)" : "In-Bed Duration (h)"}</span>
        </span>
        <span className="legend-item">
          <span className="legend-mark" style={{ background: "var(--series-2)" }} />
          <span>{lang === "zh" ? "安静睡眠时长 (小时)" : "Calm Sleep (h)"}</span>
        </span>
      </div>

      <div className="chart-wrap" onMouseLeave={() => setHoveredIdx(null)}>
        <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" data-testid="weekly-trend-svg">
          {[0, 2, 4, 6, 8, 10].map((hr) => {
            const y = yOf(hr);
            return (
              <g key={hr}>
                <line
                  x1={padL}
                  y1={y}
                  x2={W - padR}
                  y2={y}
                  stroke={hr === 0 ? "var(--axis-line)" : "var(--grid-line)"}
                  strokeWidth={1}
                />
                <text x={padL - 8} y={y + 4} textAnchor="end" className="axis-text">
                  {hr}h
                </text>
              </g>
            );
          })}

          {history.map((item, idx) => {
            const cx = padL + groupW * idx + groupW / 2;
            const inBedH = item.in_bed_minutes / 60;
            const calmH = item.calm_sleep_minutes / 60;
            const yIn = yOf(inBedH);
            const yCalm = yOf(calmH);
            const hIn = padT + plotH - yIn;
            const hCalm = padT + plotH - yCalm;
            const isSel = idx === selectedIdx || idx === hoveredIdx;

            return (
              <g
                key={item.date}
                style={{ cursor: "pointer" }}
                onMouseEnter={() => setHoveredIdx(idx)}
                onClick={() => setSelectedIdx(idx)}
              >
                {/* Invisible generous hit target */}
                <rect x={cx - groupW * 0.44} y={padT} width={groupW * 0.88} height={plotH} fill="transparent" />

                {/* In-bed bar with rounded top corners (4px) anchored flat on baseline */}
                <path
                  d={`M${cx - barW - barGap / 2},${padT + plotH} V${yIn + 4} Q${cx - barW - barGap / 2},${yIn} ${cx - barW - barGap / 2 + 4},${yIn} H${cx - barGap / 2 - 4} Q${cx - barGap / 2},${yIn} ${cx - barGap / 2},${yIn + 4} V${padT + plotH} Z`}
                  fill="var(--series-1)"
                  opacity={isSel ? 1 : 0.78}
                />

                {/* Calm sleep bar */}
                <path
                  d={`M${cx + barGap / 2},${padT + plotH} V${yCalm + 4} Q${cx + barGap / 2},${yCalm} ${cx + barGap / 2 + 4},${yCalm} H${cx + barGap / 2 + barW - 4} Q${cx + barGap / 2 + barW},${yCalm} ${cx + barGap / 2 + barW},${yCalm + 4} V${padT + plotH} Z`}
                  fill="var(--series-2)"
                  opacity={isSel ? 1 : 0.82}
                />

                {/* Selective direct value label for active/last night */}
                {isSel && hIn > 16 && (
                  <text x={cx - barW / 2 - barGap / 2} y={yIn - 5} textAnchor="middle" className="axis-text">
                    {inBedH.toFixed(1)}
                  </text>
                )}
                {isSel && hCalm > 16 && (
                  <text x={cx + barW / 2 + barGap / 2} y={yCalm - 5} textAnchor="middle" className="axis-text">
                    {calmH.toFixed(1)}
                  </text>
                )}

                <text x={cx} y={H - 12} textAnchor="middle" className="axis-text">
                  {item.label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </section>
  );
}
