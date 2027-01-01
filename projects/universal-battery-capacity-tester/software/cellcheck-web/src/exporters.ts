import type { ChannelTelemetry } from './types';

export function buildSessionJson(channels: ChannelTelemetry[], mode: 'demo' | 'serial'): string {
  const payload = {
    tool: 'CellCheck Pro',
    version: '1.0.0',
    exported_at: new Date().toISOString(),
    source_mode: mode,
    summary: channels.map((c) => ({
      channel: c.ch,
      label: c.label,
      cell_spec: c.cellFormFactor,
      chemistry: c.chem,
      state: c.state,
      grade: c.grade,
      measured_mah: c.capacityMah,
      nominal_mah: c.nominalMah,
      retention_pct: Number(((c.capacityMah / Math.max(1, c.nominalMah)) * 100).toFixed(1)),
      energy_wh: c.energyWh,
      dc_ir_mohm: c.irMohm,
      cutoff_v: c.cutoffV,
      final_voltage_v: c.voltageV,
      peak_temp_c: Math.max(...c.curve.map((p) => p.tempC), c.tempC),
      duration_min: Number((c.elapsedSec / 60).toFixed(1)),
      sample_count: c.curve.length,
    })),
    curves: channels.map((c) => ({
      channel: c.ch,
      chemistry: c.chem,
      points: c.curve,
    })),
  };
  return JSON.stringify(payload, null, 2);
}

export function buildCurvesCsv(channels: ChannelTelemetry[]): string {
  const rows = ['channel,chemistry,grade,time_min,voltage_v,current_a,capacity_mah,energy_wh,dc_ir_mohm,temp_c'];
  for (const c of channels) {
    for (const p of c.curve) {
      rows.push(
        [
          c.ch,
          c.chem,
          c.grade,
          p.tMin.toFixed(2),
          p.voltageV.toFixed(3),
          p.currentA.toFixed(2),
          p.capacityMah.toFixed(1),
          p.energyWh.toFixed(3),
          c.irMohm.toFixed(1),
          p.tempC.toFixed(1),
        ].join(','),
      );
    }
  }
  return rows.join('\n') + '\n';
}

export function triggerFileDownload(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
