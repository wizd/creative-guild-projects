import { describe, expect, it } from 'vitest';
import {
  crc16CcittFalse,
  decodeTelemetryFrame,
  encodeTelemetryFrame,
  FLAG_CABLE_5A,
  FLAG_EMARKER_PRESENT,
  FLAG_EPR_ACTIVE,
  TelemetryStreamDecoder,
  type TelemetrySample,
} from '../src/protocol/binaryFrame';
import {
  decodeEMarkerVdos,
  decodeSourcePdo,
  evaluateCableImpedance,
} from '../src/protocol/pdDecoder';
import { buildTelemetryCsv } from '../src/protocol/csvExport';

describe('WattMeter PD binary telemetry & protocol parity with C++ firmware', () => {
  it('round-trips a 48-byte 140W EPR telemetry frame with CRC16 and stream resync', () => {
    const sample: TelemetrySample = {
      timestampMs: 123450,
      vbusV: 27.982,
      currentA: 4.985,
      powerW: 139.49,
      rippleMvpp: 42.5,
      dieTempC: 38.4,
      energyWh: 18.42,
      chargeMah: 658.2,
      cc1V: 1.65,
      cc2V: 5.02,
      dpV: 0.012,
      dnV: 0.011,
      pdContractIdx: 6,
      flags: FLAG_EPR_ACTIVE | FLAG_EMARKER_PRESENT | FLAG_CABLE_5A,
      cableMohm: 98,
      seq: 1024,
      direction: 'FWD',
    };

    const bytes = encodeTelemetryFrame(sample);
    expect(bytes.length).toBe(48);
    expect(bytes[0]).toBe(0x50);
    expect(bytes[1]).toBe(0x57);

    const decoded = decodeTelemetryFrame(bytes);
    expect(decoded).not.toBeNull();
    expect(decoded!.vbusV).toBeCloseTo(27.982, 3);
    expect(decoded!.currentA).toBeCloseTo(4.985, 3);
    expect(decoded!.powerW).toBeCloseTo(139.49, 2);
    expect(decoded!.cableMohm).toBe(98);
    expect(decoded!.direction).toBe('FWD');

    // Corrupt a byte -> CRC must reject
    const bad = new Uint8Array(bytes);
    bad[14] ^= 0xff;
    expect(decodeTelemetryFrame(bad)).toBeNull();

    // Stream decoder recovers after arbitrary noise & false magic prefix
    const noise = new Uint8Array([0xaa, 0x50, 0x99, 0x50, 0x57, 0x01, 0x00]);
    const combined = new Uint8Array(noise.length + bytes.length);
    combined.set(noise, 0);
    combined.set(bytes, noise.length);

    const parser = new TelemetryStreamDecoder();
    const out = parser.pushChunk(combined);
    expect(out.length).toBe(1);
    expect(out[0].seq).toBe(1024);
  });

  it('computes standard CRC16-CCITT-FALSE check value 0x29B1 for "123456789"', () => {
    const ascii = new TextEncoder().encode('123456789');
    expect(crc16CcittFalse(ascii)).toBe(0x29b1);
  });

  it('decodes PD 3.1 EPR 28V/5A Fixed PDO, SPR PPS APDO, and EPR AVS 140W APDO', () => {
    const pdo28v5a = decodeSourcePdo((560 << 10) | 500, 6);
    expect(pdo28v5a.kind).toBe('FIXED');
    expect(pdo28v5a.epr).toBe(true);
    expect(pdo28v5a.maxVoltageV).toBe(28);
    expect(pdo28v5a.maxCurrentA).toBe(5);
    expect(pdo28v5a.maxPowerW).toBe(140);

    const pps = decodeSourcePdo((3 << 30) | (0 << 28) | (210 << 17) | (33 << 8) | 100, 5);
    expect(pps.kind).toBe('PPS');
    expect(pps.minVoltageV).toBeCloseTo(3.3, 1);
    expect(pps.maxVoltageV).toBe(21);
    expect(pps.maxCurrentA).toBe(5);

    const eprAvs = decodeSourcePdo((3 << 30) | (1 << 28) | (280 << 17) | (150 << 8) | 140, 7);
    expect(eprAvs.kind).toBe('EPR_AVS');
    expect(eprAvs.epr).toBe(true);
    expect(eprAvs.minVoltageV).toBe(15);
    expect(eprAvs.maxVoltageV).toBe(28);
    expect(eprAvs.maxPowerW).toBe(140);
  });

  it('decodes 240W EPR 5A USB4 E-Marker VDOs and evaluates cable impedance', () => {
    const vdos = [
      (0xff00 << 16) | (1 << 15) | (1 << 6) | 1,
      (3 << 27) | 0x2e8a,
      0x00001234,
      (0xc240 << 16) | 0x0100,
      (2 << 13) | (1 << 11) | (3 << 9) | (2 << 5) | 3,
    ];
    const em = decodeEMarkerVdos(vdos);
    expect(em.present).toBe(true);
    expect(em.eprCapable).toBe(true);
    expect(em.maxCurrentA).toBe(5);
    expect(em.maxVoltageV).toBe(48);
    expect(em.maxPowerW).toBe(240);

    const pass = evaluateCableImpedance(96, em);
    expect(pass.grade).toBe('PASS');
    expect(pass.dropAt5AV).toBeCloseTo(0.48, 2);

    const fail = evaluateCableImpedance(285, decodeEMarkerVdos([]));
    expect(fail.grade).toBe('FAIL');
    expect(fail.copperLossAt5AW).toBeCloseTo(7.125, 2);
  });

  it('exports valid CSV telemetry with header metadata and rows', () => {
    const csv = buildTelemetryCsv(
      [
        {
          timestampMs: 1000,
          vbusV: 28.0,
          currentA: 5.0,
          powerW: 140.0,
          rippleMvpp: 38.2,
          dieTempC: 39.5,
          energyWh: 0.5,
          chargeMah: 17.8,
          cc1V: 1.65,
          cc2V: 5.0,
          dpV: 0.01,
          dnV: 0.01,
          pdContractIdx: 6,
          flags: FLAG_EPR_ACTIVE,
          cableMohm: 96,
          seq: 1,
          direction: 'FWD',
        },
      ],
      'EPR 140W Bench'
    );
    const lines = csv.trim().split('\n');
    expect(lines.length).toBe(3);
    expect(lines[0]).toContain('WattMeter PD');
    expect(lines[1]).toContain('timestamp_ms,vbus_v,current_a,power_w');
    expect(lines[2]).toContain('1000,28.0000,5.0000,140.000,FWD');
  });
});
