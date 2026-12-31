import { useMemo, useState } from "react";
import { formatMinuteOfDay } from "../utils/circadian";
import type { Lang, LastNightPayload, SleepStage, TimelineSample } from "../types";

interface NightActivityChartProps {
  data: LastNightPayload;
  lang: Lang;
}

const STAGE_LABELS: Record<SleepStage, { zh: string; en: string; colorVar: string }> = {
  absent: { zh: "离床", en: "Absent", colorVar: "var(--grid-line)" },
  out_of_bed: { zh: "起夜离床", en: "Night Exit", colorVar: "var(--series-4)" },
  awake: { zh: "在床清醒", en: "Awake in Bed", colorVar: "var(--series-1)" },
  falling_asleep: { zh: "渐入眠", en: "Falling Asleep", colorVar: "var(--series-1)" },
  light: { zh: "浅睡平稳", en: "Light Calm", colorVar: "var(--series-2)" },
  deep: { zh: "深睡静息", en: "Deep Calm", colorVar: "var(--series-2)" },
  restless: { zh: "翻身躁动", en: "Restless / Toss", colorVar: "var(--series-3)" }
};

export function NightActivityChart({ data, lang }: NightActivityChartProps) {
  const [view, setView] = useState<"chart" | "table">("chart");
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  // Downsample to 2-minute buckets for crisp 250-point SVG line while preserving every toss/nightlight event
  const points = useMemo(() => {
    const raw = data.timeline;
    const out: TimelineSample[] = [];
    for (let i = 0; i < raw.length; i += 2) {
      const a = raw[i];
      const b = raw[i + 1];
      if (!b) {
        out.push(a);
      } else {
        out.push({
          m: a.m,
          act: Math.round(Math.max(a.act, b.act) * 10) / 10,
          stage: a.stage === "out_of_bed" || b.stage === "out_of_bed" ? "out_of_bed" : b.stage,
          toss: a.toss || b.toss,
          nl: a.nl || b.nl,
          bpm: a.bpm ?? b.bpm
        });
      }
    }
    return out;
  }, [data.timeline]);

  const W = 760;
  const H = 268;
  const padL = 42;
  const padR = 16;
  const padT = 18;
  const padB = 52;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const xOf = (idx: number) => padL + (points.length > 1 ? (idx / (points.length - 1)) * plotW : 0);
  const yOf = (act: number) => padT + plotH - (Math.max(0, Math.min(100, act)) / 100) * plotH;

  const linePath = useMemo(() => {
    return points.map((p, idx) => `${idx === 0 ? "M" : "L"}${xOf(idx).toFixed(1)},${yOf(p.act).toFixed(1)}`).join(" ");
  }, [points]);

  const areaPath = useMemo(() => {
    if (points.length === 0) return "";
    return `${linePath} L${xOf(points.length - 1).toFixed(1)},${(padT + plotH).toFixed(1)} L${xOf(0).toFixed(1)},${(padT + plotH).toFixed(1)} Z`;
  }, [linePath, points.length]);

  // Identify contiguous nightlight/out-of-bed highlight spans
  const nlSpans = useMemo(() => {
    const spans: Array<{ start: number; end: number }> = [];
    let cur: { start: number; end: number } | null = null;
    points.forEach((p, idx) => {
      if (p.nl || p.stage === "out_of_bed") {
        if (!cur) cur = { start: idx, end: idx };
        else cur.end = idx;
      } else if (cur) {
        spans.push(cur);
        cur = null;
      }
    });
    if (cur) spans.push(cur);
    return spans;
  }, [points]);

  const tossPoints = useMemo(() => {
    return points
      .map((p, idx) => ({ p, idx }))
      .filter((item) => item.p.toss);
  }, [points]);

  const hovered = hoverIdx !== null ? points[hoverIdx] : null;
  const xTickIndices = [0, 0.166, 0.333, 0.5, 0.666, 0.833, 1].map((r) =>
    Math.min(points.length - 1, Math.round(r * (points.length - 1)))
  );

  // Table summary rows (every 15 min + all toss/nightlight events)
  const tableRows = useMemo(() => {
    return data.timeline.filter((s, idx) => idx % 15 === 0 || s.toss || s.nl);
  }, [data.timeline]);

  return (
    <section className="panel" aria-label={lang === "zh" ? "昨夜体动与在床节律曲线" : "Last Night Activity & Bed Presence Timeline"}>
      <div className="panel-head">
        <div>
          <h2 className="panel-title">
            {lang === "zh"
              ? `昨夜体动、翻身与起夜节律 (${data.summary.date})`
              : `Last Night Micro-Motion, Tosses & Bed Exits (${data.summary.date})`}
          </h2>
          <p className="panel-subtitle">
            {lang === "zh"
              ? `数据源：${data.radar_model} 毫米波本地解析（无呼吸率伪造 · 0 云端上传）`
              : `Source: ${data.radar_model} local edge parser (0 cloud uploads)`}
          </p>
        </div>
        <button
          type="button"
          className="chip-btn"
          data-testid="toggle-table-view"
          onClick={() => setView((v) => (v === "chart" ? "table" : "chart"))}
        >
          {view === "chart"
            ? lang === "zh"
              ? "切换数据表"
              : "Table View"
            : lang === "zh"
              ? "返回曲线图"
              : "Chart View"}
        </button>
      </div>

      <div className="legend-row">
        <span className="legend-item">
          <span className="legend-mark" style={{ background: "var(--series-1)" }} />
          <span>{lang === "zh" ? "体动微动指数 (0–100)" : "Micro-Motion Index (0–100)"}</span>
        </span>
        <span className="legend-item">
          <span className="legend-mark" style={{ background: "var(--series-2)" }} />
          <span>{lang === "zh" ? "安静 / 深睡在床段" : "Calm / Deep In-Bed"}</span>
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: "var(--series-3)" }} />
          <span>{lang === "zh" ? "翻身事件" : "Toss & Turn"}</span>
        </span>
        <span className="legend-item">
          <span className="legend-mark" style={{ background: "var(--series-4)" }} />
          <span>{lang === "zh" ? "起夜离床 · 自动脚底暖光" : "Night Exit · Auto Footlight"}</span>
        </span>
      </div>

      {view === "chart" ? (
        <div
          className="chart-wrap"
          onMouseLeave={() => setHoverIdx(null)}
        >
          <svg
            viewBox={`0 0 ${W} ${H}`}
            className="chart-svg"
            data-testid="night-activity-svg"
            role="img"
            aria-label={lang === "zh" ? "昨夜体动强度折线图" : "Overnight micro-motion timeline chart"}
            onMouseMove={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const relX = ((e.clientX - rect.left) / rect.width) * W;
              const ratio = Math.max(0, Math.min(1, (relX - padL) / plotW));
              setHoverIdx(Math.round(ratio * (points.length - 1)));
            }}
          >
            {/* Horizontal hairline gridlines */}
            {[0, 25, 50, 75, 100].map((v) => {
              const y = yOf(v);
              return (
                <g key={v}>
                  <line
                    x1={padL}
                    y1={y}
                    x2={W - padR}
                    y2={y}
                    stroke={v === 0 ? "var(--axis-line)" : "var(--grid-line)"}
                    strokeWidth={1}
                  />
                  <text x={padL - 8} y={y + 4} textAnchor="end" className="axis-text">
                    {v}
                  </text>
                </g>
              );
            })}

            {/* Nocturnal bed-exit & auto footlight vertical bands */}
            {nlSpans.map((sp, i) => {
              const x1 = xOf(sp.start);
              const x2 = Math.max(x1 + 8, xOf(sp.end));
              return (
                <g key={i}>
                  <rect
                    x={x1}
                    y={padT}
                    width={x2 - x1}
                    height={plotH}
                    fill="var(--series-4)"
                    fillOpacity={0.22}
                  />
                  <text x={(x1 + x2) / 2} y={padT + 12} textAnchor="middle" className="axis-text">
                    {lang === "zh" ? "起夜夜灯" : "Nightlight"}
                  </text>
                </g>
              );
            })}

            {/* Soft area under activity line */}
            <path d={areaPath} fill="var(--series-1)" fillOpacity={0.14} />

            {/* 2px primary activity line */}
            <path
              d={linePath}
              fill="none"
              stroke="var(--series-1)"
              strokeWidth={2}
              strokeLinejoin="round"
              strokeLinecap="round"
            />

            {/* Toss & turn markers (>=8px diameter with 2px surface halo ring) */}
            {tossPoints.map(({ p, idx }) => (
              <circle
                key={idx}
                cx={xOf(idx)}
                cy={yOf(p.act)}
                r={4.5}
                fill="var(--series-3)"
                stroke="var(--surface-1)"
                strokeWidth={2}
              />
            ))}

            {/* Bottom in-bed stage bar strip (with 2px vertical separation below baseline) */}
            {points.map((p, idx) => {
              const segW = Math.max(2, plotW / points.length);
              const fill = STAGE_LABELS[p.stage]?.colorVar ?? "var(--grid-line)";
              return (
                <rect
                  key={idx}
                  x={xOf(idx) - segW / 2}
                  y={padT + plotH + 8}
                  width={segW + 0.4}
                  height={9}
                  fill={fill}
                  opacity={p.stage === "deep" ? 1 : p.stage === "light" ? 0.65 : 0.9}
                />
              );
            })}

            {/* X-axis time ticks */}
            {xTickIndices.map((idx) => (
              <text key={idx} x={xOf(idx)} y={H - 12} textAnchor="middle" className="axis-text">
                {formatMinuteOfDay(points[idx].m)}
              </text>
            ))}

            {/* Hover crosshair & focus dot */}
            {hoverIdx !== null && hovered && (
              <g>
                <line
                  x1={xOf(hoverIdx)}
                  y1={padT}
                  x2={xOf(hoverIdx)}
                  y2={padT + plotH + 17}
                  stroke="var(--text-secondary)"
                  strokeWidth={1}
                  strokeDasharray="3,3"
                />
                <circle
                  cx={xOf(hoverIdx)}
                  cy={yOf(hovered.act)}
                  r={5.5}
                  fill="var(--series-1)"
                  stroke="var(--surface-1)"
                  strokeWidth={2}
                />
              </g>
            )}
          </svg>

          {hoverIdx !== null && hovered && (
            <div
              className="chart-tooltip"
              data-testid="night-chart-tooltip"
              style={{
                left: `${Math.min(72, Math.max(4, (hoverIdx / points.length) * 100))}%`,
                top: "12px"
              }}
            >
              <div className="tooltip-title">{formatMinuteOfDay(hovered.m)}</div>
              <div className="tooltip-row">
                <span>{lang === "zh" ? "体动指数" : "Activity"}</span>
                <strong>{hovered.act.toFixed(1)}</strong>
              </div>
              <div className="tooltip-row">
                <span>{lang === "zh" ? "睡眠状态" : "Stage"}</span>
                <strong>{lang === "zh" ? STAGE_LABELS[hovered.stage].zh : STAGE_LABELS[hovered.stage].en}</strong>
              </div>
              {hovered.toss && (
                <div className="tooltip-row">
                  <span>{lang === "zh" ? "事件" : "Event"}</span>
                  <strong>{lang === "zh" ? "检测到翻身" : "Toss & Turn"}</strong>
                </div>
              )}
              {hovered.nl && (
                <div className="tooltip-row">
                  <span>{lang === "zh" ? "脚底暖光" : "Footlight"}</span>
                  <strong>{lang === "zh" ? "极暗 1800K 已点亮" : "Ultra-dim 1800K ON"}</strong>
                </div>
              )}
            </div>
          )}
        </div>
      ) : (
        <div className="data-table-wrap" data-testid="night-data-table">
          <table className="data-table">
            <thead>
              <tr>
                <th>{lang === "zh" ? "时间" : "Time"}</th>
                <th>{lang === "zh" ? "体动指数" : "Activity"}</th>
                <th>{lang === "zh" ? "状态" : "Stage"}</th>
                <th>{lang === "zh" ? "翻身" : "Toss"}</th>
                <th>{lang === "zh" ? "起夜夜灯" : "Footlight"}</th>
              </tr>
            </thead>
            <tbody>
              {tableRows.map((row, i) => (
                <tr key={i}>
                  <td>{formatMinuteOfDay(row.m)}</td>
                  <td>{row.act.toFixed(1)}</td>
                  <td>{lang === "zh" ? STAGE_LABELS[row.stage].zh : STAGE_LABELS[row.stage].en}</td>
                  <td>{row.toss ? (lang === "zh" ? "是" : "Yes") : "—"}</td>
                  <td>{row.nl ? (lang === "zh" ? "点亮" : "ON") : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
