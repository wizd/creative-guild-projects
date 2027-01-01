import type { TelemetrySample } from './binaryFrame';

export function buildTelemetryCsv(samples: readonly TelemetrySample[], sessionLabel: string): string {
  const safeLabel = sessionLabel.replace(/[\r\n",]/g, ' ');
  const lines: string[] = [
    `# WattMeter PD v1.0 Telemetry Export (${safeLabel})`,
    'timestamp_ms,vbus_v,current_a,power_w,direction,ripple_mvpp,die_temp_c,energy_wh,charge_mah,pd_pdo_idx,cable_mohm,cc1_v,cc2_v',
  ];

  for (const s of samples) {
    lines.push(
      [
        s.timestampMs,
        s.vbusV.toFixed(4),
        s.currentA.toFixed(4),
        s.powerW.toFixed(3),
        s.direction,
        s.rippleMvpp.toFixed(1),
        s.dieTempC.toFixed(1),
        s.energyWh.toFixed(4),
        s.chargeMah.toFixed(2),
        s.pdContractIdx,
        s.cableMohm,
        s.cc1V.toFixed(3),
        s.cc2V.toFixed(3),
      ].join(',')
    );
  }
  return lines.join('\n') + '\n';
}

export function triggerCsvDownload(csvContent: string, filename: string): void {
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
