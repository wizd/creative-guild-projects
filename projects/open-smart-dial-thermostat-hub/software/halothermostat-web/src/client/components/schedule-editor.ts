import type { ScheduleBlock } from '../../shared/types.js';

const DAYS_ZH = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
const DAYS_EN = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

function minToTime(mins: number): string {
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

function timeToMin(val: string): number {
  const [hStr, mStr] = val.split(':');
  const h = Number(hStr ?? 0);
  const m = Number(mStr ?? 0);
  return Math.max(0, Math.min(1439, h * 60 + m));
}

export interface ScheduleCallbacks {
  onSelectDay: (day: number) => void;
  onSaveDay: (day: number, blocks: ScheduleBlock[]) => Promise<void>;
}

export function renderScheduleEditor(
  mount: HTMLElement,
  allBlocks: ScheduleBlock[],
  selectedDay: number,
  lang: 'zh' | 'en',
  cb: ScheduleCallbacks,
): void {
  const dayNames = lang === 'zh' ? DAYS_ZH : DAYS_EN;
  const dayBlocks = allBlocks
    .filter((b) => b.day_of_week === selectedDay)
    .sort((a, b) => a.start_minute - b.start_minute)
    .map((b) => ({ ...b }));

  // Build proportional 24h visual timeline segments (00:00..24:00)
  const segs: Array<{ label: string; shortLabel: string; pct: number; color: string }> = [];
  if (dayBlocks.length > 0 && dayBlocks[0].start_minute > 0) {
    const overnight = dayBlocks[dayBlocks.length - 1];
    const pct = (dayBlocks[0].start_minute / 1440) * 100;
    segs.push({
      label: `00:00 ${overnight.label} ${overnight.heat_c.toFixed(1)}°`,
      shortLabel: `${overnight.heat_c.toFixed(0)}°`,
      pct,
      color: overnight.eco ? 'var(--series-3)' : 'var(--series-1)',
    });
  }
  dayBlocks.forEach((b, i) => {
    const endMin = i + 1 < dayBlocks.length ? dayBlocks[i + 1].start_minute : 1440;
    const span = Math.max(45, endMin - b.start_minute);
    const pct = (span / 1440) * 100;
    const color = b.eco ? 'var(--series-3)' : b.heat_c >= 22 ? 'var(--series-2)' : 'var(--series-1)';
    segs.push({
      label: `${b.label} ${b.heat_c.toFixed(1)}°`,
      shortLabel: pct >= 18 ? `${b.label} ${b.heat_c.toFixed(1)}°` : `${b.heat_c.toFixed(0)}°`,
      pct,
      color,
    });
  });

  mount.innerHTML = `
    <div class="day-tabs" role="tablist">
      ${dayNames
        .map(
          (name, idx) => `
        <button type="button" role="tab" class="day-tab ${idx === selectedDay ? 'active' : ''}" data-day="${idx}" aria-selected="${idx === selectedDay}">
          ${name}
        </button>`,
        )
        .join('')}
    </div>

    <div class="timeline-bar" aria-label="24-hour visual schedule">
      ${segs
        .map(
          (s) =>
            `<div class="timeline-seg" style="width:${s.pct.toFixed(1)}%; background:${s.color};" title="${s.label}">${s.shortLabel}</div>`,
        )
        .join('')}
    </div>

    <div class="sched-rows" id="sched-rows">
      ${dayBlocks
        .map(
          (b, idx) => `
        <div class="sched-row" data-idx="${idx}">
          <input type="text" class="sc-label" value="${b.label}" aria-label="Block name" />
          <input type="time" class="sc-time" value="${minToTime(b.start_minute)}" aria-label="Start time" />
          <input type="number" class="sc-heat" step="0.5" min="10" max="30" value="${b.heat_c.toFixed(1)}" aria-label="Heat setpoint" title="${lang === 'zh' ? '制热 °C' : 'Heat °C'}" />
          <input type="number" class="sc-cool" step="0.5" min="12" max="34" value="${b.cool_c.toFixed(1)}" aria-label="Cool setpoint" title="${lang === 'zh' ? '制冷 °C' : 'Cool °C'}" />
          <label style="font-size:0.74rem;display:inline-flex;align-items:center;gap:4px;">
            <input type="checkbox" class="sc-eco" ${b.eco ? 'checked' : ''} /> Eco
          </label>
        </div>`,
        )
        .join('')}
    </div>

    <div class="sched-actions">
      <button type="button" class="btn-secondary" id="btn-add-block">${lang === 'zh' ? '+ 添加时段' : '+ Add Period'}</button>
      <button type="button" class="btn-primary" id="btn-save-schedule">${lang === 'zh' ? '保存当日日程' : 'Save Day Schedule'}</button>
    </div>
  `;

  mount.querySelectorAll<HTMLButtonElement>('.day-tab').forEach((btn) => {
    btn.addEventListener('click', () => cb.onSelectDay(Number(btn.dataset.day ?? 0)));
  });

  const collectFormBlocks = (): ScheduleBlock[] => {
    const rows = Array.from(mount.querySelectorAll<HTMLElement>('.sched-row'));
    return rows.map((row) => ({
      day_of_week: selectedDay,
      label: (row.querySelector<HTMLInputElement>('.sc-label')?.value || 'Period').trim(),
      start_minute: timeToMin(row.querySelector<HTMLInputElement>('.sc-time')?.value || '08:00'),
      heat_c: Number(row.querySelector<HTMLInputElement>('.sc-heat')?.value || 21.0),
      cool_c: Number(row.querySelector<HTMLInputElement>('.sc-cool')?.value || 24.5),
      eco: Boolean(row.querySelector<HTMLInputElement>('.sc-eco')?.checked),
    }));
  };

  mount.querySelector('#btn-add-block')?.addEventListener('click', () => {
    const current = collectFormBlocks();
    if (current.length >= 6) return;
    current.push({
      day_of_week: selectedDay,
      start_minute: 840,
      label: lang === 'zh' ? '午后' : 'Afternoon',
      heat_c: 20.5,
      cool_c: 24.5,
      eco: false,
    });
    void cb.onSaveDay(selectedDay, current);
  });

  mount.querySelector('#btn-save-schedule')?.addEventListener('click', () => {
    const blocks = collectFormBlocks();
    void cb.onSaveDay(selectedDay, blocks);
  });
}
