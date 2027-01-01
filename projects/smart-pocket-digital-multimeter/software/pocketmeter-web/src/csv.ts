import type { LoggedSample } from './types';

function escapeCsvCell(val: string | number | boolean): string {
  const s = String(val);
  if (s.includes(',') || s.includes('"') || s.includes('\n')) {
    return '"' + s.replaceAll('"', '""') + '"';
  }
  return s;
}

export function buildCsvContent(samples: LoggedSample[]): string {
  const header = [
    '# PocketMeter DMM Telemetry Export (MIT Open Source - SELV MAX 36V DC / 2A)',
    'timestamp_iso,ts_ms,mode,range,value,raw,unit,rms,min,max,freq_hz,duty_pct,hold,rel,continuity,overload,selv_warn,alarm_state',
  ];
  const rows = samples.map((s) =>
    [
      new Date(s.received_at).toISOString(),
      s.ts_ms,
      s.mode,
      s.range,
      s.value.toFixed(4),
      s.raw.toFixed(4),
      s.unit,
      s.rms.toFixed(4),
      s.min.toFixed(4),
      s.max.toFixed(4),
      s.freq_hz.toFixed(2),
      s.duty_pct.toFixed(2),
      s.hold,
      s.rel,
      s.continuity,
      s.overload,
      s.selv_warn,
      s.alarm_state,
    ]
      .map(escapeCsvCell)
      .join(','),
  );
  return [...header, ...rows].join('\n') + '\n';
}

export function triggerCsvDownload(samples: LoggedSample[]): string {
  const csv = buildCsvContent(samples);
  const stamp = new Date().toISOString().replaceAll(/[:.]/g, '-').slice(0, 19);
  const filename = `pocketmeter-dmm-${stamp}.csv`;
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return filename;
}
