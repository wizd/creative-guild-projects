import {
  FLAG_AUX_POWERED,
  FLAG_CABLE_5A,
  FLAG_EMARKER_PRESENT,
  FLAG_EPR_ACTIVE,
  FLAG_REVERSE_FLOW,
  type TelemetrySample,
} from '../protocol/binaryFrame';
import {
  decodeEMarkerVdos,
  decodeSourcePdo,
  type CableEMarker,
  type DecodedPdo,
} from '../protocol/pdDecoder';

export interface PdPacketLogEntry {
  id: number;
  timeSec: number;
  sop: 'SOP' | "SOP'";
  direction: 'SRC→SNK' | 'SNK→SRC' | 'MTR→CBL' | 'CBL→MTR';
  message: string;
  summary: string;
  rawHex: string;
}

export interface DemoScenario {
  id: string;
  name: string;
  shortName: string;
  chargerLabel: string;
  cableLabel: string;
  pdos: DecodedPdo[];
  activePdoIndex: number;
  emarker: CableEMarker;
  cableMohm: number;
  packetLog: PdPacketLogEntry[];
  sampleAt: (tSec: number, seq: number, prevEnergyWh: number, prevChargeMah: number, dtSec: number) => TelemetrySample;
}

// Raw USB-PD 3.1 EPR 140W Charger PDOs (5V/3A, 9V/3A, 15V/3A, 20V/5A, PPS 3.3-21V/5A, EPR 28V/5A, EPR AVS 15-28V 140W)
const EPR_140W_RAW_PDOS = [
  (1 << 23) | (100 << 10) | 300, // #1 Fixed 5V 3A (EPR Capable)
  (180 << 10) | 300, // #2 Fixed 9V 3A
  (300 << 10) | 300, // #3 Fixed 15V 3A
  (400 << 10) | 500, // #4 Fixed 20V 5A
  (3 << 30) | (0 << 28) | (210 << 17) | (33 << 8) | 100, // #5 SPR PPS 3.3-21V 5A
  (560 << 10) | 500, // #6 EPR Fixed 28V 5A (140W)
  (3 << 30) | (1 << 28) | (280 << 17) | (150 << 8) | 140, // #7 EPR AVS 15-28V 140W
];

const SPR_65W_RAW_PDOS = [
  (100 << 10) | 300, // #1 Fixed 5V 3A
  (180 << 10) | 300, // #2 Fixed 9V 3A
  (300 << 10) | 300, // #3 Fixed 15V 3A
  (400 << 10) | 325, // #4 Fixed 20V 3.25A (65W)
  (3 << 30) | (0 << 28) | (110 << 17) | (33 << 8) | 100, // #5 PPS 3.3-11V 5A
];

// SOP' E-Marker VDOs: 240W EPR 5A USB4 Gen3 passive cable
const EMARKER_240W_VDOS = [
  (0xff00 << 16) | (1 << 15) | (1 << 6) | 1,
  (3 << 27) | 0x2e8a,
  0x00001234,
  (0xc240 << 16) | 0x0100,
  (2 << 13) | (1 << 11) | (3 << 9) | (2 << 5) | 3,
];

// SOP' E-Marker VDOs: 100W SPR 5A USB 2.0 passive cable
const EMARKER_100W_VDOS = [
  (0xff00 << 16) | (1 << 15) | (1 << 6) | 1,
  (3 << 27) | 0x1d6b,
  0x00000901,
  (0x0100 << 16) | 0x0100,
  (1 << 13) | (0 << 11) | (0 << 9) | (2 << 5) | 0,
];

export const DEMO_SCENARIOS: DemoScenario[] = [
  {
    id: 'epr-140w',
    name: 'PD 3.1 EPR 140W Laptop Charge (28V / 5A)',
    shortName: 'PD 3.1 140W EPR',
    chargerLabel: '140W GaN PD 3.1 EPR Charger (Ref Bench)',
    cableLabel: '240W EPR 5A USB4 Passive Cable (1.5m)',
    pdos: EPR_140W_RAW_PDOS.map((raw, i) => decodeSourcePdo(raw, i + 1)),
    activePdoIndex: 6,
    emarker: decodeEMarkerVdos(EMARKER_240W_VDOS),
    cableMohm: 96,
    packetLog: [
      { id: 1, timeSec: 0.12, sop: "SOP'", direction: 'MTR→CBL', message: 'Discover_Identity REQ', summary: 'VCONN enabled on CC2, querying E-Marker', rawHex: 'FF008001' },
      { id: 2, timeSec: 0.15, sop: "SOP'", direction: 'CBL→MTR', message: 'Discover_Identity ACK', summary: 'Passive 5A / 48V EPR (240W) USB4 Gen3', rawHex: '00004E43' },
      { id: 3, timeSec: 0.45, sop: 'SOP', direction: 'SRC→SNK', message: 'Source_Capabilities', summary: '5 SPR PDOs advertised (EPR Capable=1)', rawHex: '0081912C' },
      { id: 4, timeSec: 1.80, sop: 'SOP', direction: 'SNK→SRC', message: 'EPR_Mode (Enter)', summary: 'Laptop requests transition to PD 3.1 EPR', rawHex: '01000000' },
      { id: 5, timeSec: 2.35, sop: 'SOP', direction: 'SRC→SNK', message: 'EPR_Source_Cap', summary: 'PDO #6 Fixed 28V/5A + #7 AVS 15–28V 140W', rawHex: '0008C1F4' },
      { id: 6, timeSec: 2.42, sop: 'SOP', direction: 'SNK→SRC', message: 'EPR_Request (#6)', summary: 'Contract locked: 28.00 V @ 5.00 A (140 W)', rawHex: '6107D1F4' },
      { id: 7, timeSec: 2.68, sop: 'SOP', direction: 'SRC→SNK', message: 'PS_RDY', summary: '28V EPR rail settled, charging active', rawHex: '0366' },
    ],
    sampleAt(tSec, seq, prevE, prevC, dt) {
      const cycle = tSec % 24;
      let targetV = 5.04;
      let targetI = 0.42;
      let pdoIdx = 1;
      let epr = false;

      if (cycle < 2.0) {
        targetV = 5.05;
        targetI = 0.45 + 0.15 * Math.sin(cycle * 3);
        pdoIdx = 1;
      } else if (cycle < 4.5) {
        targetV = 9.02;
        targetI = 2.15 + 0.25 * Math.sin(cycle * 2);
        pdoIdx = 2;
      } else if (cycle < 7.5) {
        targetV = 20.04;
        targetI = 4.35 + 0.35 * Math.sin(cycle * 1.8);
        pdoIdx = 4;
      } else {
        targetV = 27.98 - 0.04 * Math.sin(cycle * 0.7);
        const ramp = Math.min(1, (cycle - 7.5) / 2.2);
        targetI = 2.2 + 2.76 * ramp + 0.06 * Math.sin(cycle * 2.5);
        pdoIdx = 6;
        epr = true;
      }

      const vbusV = targetV + 0.014 * Math.sin(tSec * 19) + 0.006 * Math.cos(tSec * 43);
      const currentA = Math.max(0.05, targetI + 0.025 * Math.sin(tSec * 13));
      const powerW = vbusV * currentA;
      const rippleMvpp = epr ? 38.4 + 4.8 * Math.sin(tSec * 3.1) : 22.1 + 3.0 * Math.sin(tSec * 2.4);
      const energyWh = prevE + (powerW * dt) / 3600;
      const chargeMah = prevC + (currentA * 1000 * dt) / 3600;

      return {
        timestampMs: Math.round(tSec * 1000),
        vbusV,
        currentA,
        powerW,
        rippleMvpp,
        dieTempC: 36.2 + (powerW / 140) * 6.4,
        energyWh,
        chargeMah,
        cc1V: 1.68,
        cc2V: 5.01,
        dpV: 0.012,
        dnV: 0.011,
        pdContractIdx: pdoIdx,
        flags:
          (epr ? FLAG_EPR_ACTIVE : 0) |
          FLAG_EMARKER_PRESENT |
          FLAG_CABLE_5A |
          FLAG_AUX_POWERED,
        cableMohm: 96,
        seq,
        direction: 'FWD',
      };
    },
  },
  {
    id: 'pps-65w',
    name: 'PD 3.0 PPS 65W Phone Thermal Step-Down',
    shortName: 'PD 3.0 PPS 65W',
    chargerLabel: '65W Compact GaN PPS Adapter',
    cableLabel: '100W 5A E-Marker USB-C Cable (1.0m)',
    pdos: SPR_65W_RAW_PDOS.map((raw, i) => decodeSourcePdo(raw, i + 1)),
    activePdoIndex: 5,
    emarker: decodeEMarkerVdos(EMARKER_100W_VDOS),
    cableMohm: 112,
    packetLog: [
      { id: 1, timeSec: 0.10, sop: "SOP'", direction: 'CBL→MTR', message: 'Discover_Identity ACK', summary: 'Passive 5A / 20V SPR (100W) USB 2.0', rawHex: '00002040' },
      { id: 2, timeSec: 0.40, sop: 'SOP', direction: 'SRC→SNK', message: 'Source_Capabilities', summary: '4 Fixed + 1 PPS APDO (3.3–11V @ 5A)', rawHex: 'C0DC2164' },
      { id: 3, timeSec: 1.15, sop: 'SOP', direction: 'SNK→SRC', message: 'Request PPS (#5)', summary: 'Direct charge 9.40 V @ 4.80 A (45.1 W)', rawHex: '5103B060' },
      { id: 4, timeSec: 6.20, sop: 'SOP', direction: 'SNK→SRC', message: 'Request PPS (#5)', summary: 'Thermal step-down 8.80 V @ 3.60 A', rawHex: '51037048' },
    ],
    sampleAt(tSec, seq, prevE, prevC, dt) {
      const cycle = tSec % 20;
      const thermalFactor = cycle < 8 ? 1.0 : Math.max(0.58, 1.0 - (cycle - 8) * 0.038);
      const vbusV = 8.4 + 1.1 * thermalFactor + 0.012 * Math.sin(tSec * 17);
      const currentA = 4.85 * thermalFactor + 0.04 * Math.sin(tSec * 9);
      const powerW = vbusV * currentA;
      return {
        timestampMs: Math.round(tSec * 1000),
        vbusV,
        currentA,
        powerW,
        rippleMvpp: 29.5 + 3.2 * Math.cos(tSec * 4.2),
        dieTempC: 33.4 + (powerW / 65) * 4.2,
        energyWh: prevE + (powerW * dt) / 3600,
        chargeMah: prevC + (currentA * 1000 * dt) / 3600,
        cc1V: 1.64,
        cc2V: 4.98,
        dpV: 0.02,
        dnV: 0.02,
        pdContractIdx: 5,
        flags: FLAG_EMARKER_PRESENT | FLAG_CABLE_5A | FLAG_AUX_POWERED,
        cableMohm: 112,
        seq,
        direction: 'FWD',
      };
    },
  },
  {
    id: 'bad-cable',
    name: 'Faulty 3A Non-E-Marker Cable (High-R 285 mΩ)',
    shortName: 'Faulty High-R Cable',
    chargerLabel: '140W GaN PD 3.1 EPR Charger (Capped 60W)',
    cableLabel: 'Unmarked 2m Budget Cable (No E-Marker, 285 mΩ)',
    pdos: EPR_140W_RAW_PDOS.slice(0, 4).map((raw, i) => decodeSourcePdo(raw, i + 1)),
    activePdoIndex: 4,
    emarker: decodeEMarkerVdos([]),
    cableMohm: 285,
    packetLog: [
      { id: 1, timeSec: 0.14, sop: "SOP'", direction: 'MTR→CBL', message: 'Discover_Identity REQ', summary: 'Timeout — No E-Marker IC detected on SOP\'', rawHex: 'TIMEOUT' },
      { id: 2, timeSec: 0.55, sop: 'SOP', direction: 'SRC→SNK', message: 'Source_Capabilities', summary: 'Charger caps output to 20V / 3.0A (60W)', rawHex: '0006412C' },
      { id: 3, timeSec: 2.10, sop: 'SOP', direction: 'SNK→SRC', message: 'Request (#4)', summary: '20.0V / 2.95A — Severe 0.84V IR drop detected', rawHex: '4104B127' },
    ],
    sampleAt(tSec, seq, prevE, prevC, dt) {
      const loadWave = 2.6 + 0.35 * Math.sin(tSec * 1.4);
      const irDrop = loadWave * 0.285;
      const vbusV = 20.02 - irDrop + 0.045 * Math.sin(tSec * 23);
      const currentA = loadWave;
      const powerW = vbusV * currentA;
      return {
        timestampMs: Math.round(tSec * 1000),
        vbusV,
        currentA,
        powerW,
        rippleMvpp: 94.0 + 18.5 * Math.abs(Math.sin(tSec * 2.8)),
        dieTempC: 39.8 + 1.5 * Math.sin(tSec * 0.6),
        energyWh: prevE + (powerW * dt) / 3600,
        chargeMah: prevC + (currentA * 1000 * dt) / 3600,
        cc1V: 1.52,
        cc2V: 0.01,
        dpV: 0.01,
        dnV: 0.01,
        pdContractIdx: 4,
        flags: FLAG_AUX_POWERED,
        cableMohm: 285,
        seq,
        direction: 'FWD',
      };
    },
  },
  {
    id: 'reverse-flow',
    name: 'Bidirectional Reverse Power Bank Discharge (-64W)',
    shortName: 'Reverse Discharge',
    chargerLabel: 'DRP Power Bank (Source on J2 Receptacle)',
    cableLabel: '240W EPR 5A USB4 Passive Cable (1.5m)',
    pdos: SPR_65W_RAW_PDOS.map((raw, i) => decodeSourcePdo(raw, i + 1)),
    activePdoIndex: 4,
    emarker: decodeEMarkerVdos(EMARKER_240W_VDOS),
    cableMohm: 102,
    packetLog: [
      { id: 1, timeSec: 0.20, sop: 'SOP', direction: 'SRC→SNK', message: 'PR_Swap (DRP)', summary: 'Power role swapped: J2→J1 reverse current flow', rawHex: '0186' },
      { id: 2, timeSec: 0.58, sop: 'SOP', direction: 'SRC→SNK', message: 'Source_Capabilities', summary: 'Power bank advertises 20V / 3.25A (65W)', rawHex: '00064145' },
      { id: 3, timeSec: 0.74, sop: 'SOP', direction: 'SNK→SRC', message: 'Request (#4)', summary: 'Discharging 20.0V at -3.20A (INA228 reverse)', rawHex: '41050140' },
    ],
    sampleAt(tSec, seq, prevE, prevC, dt) {
      const vbusV = 19.96 + 0.018 * Math.sin(tSec * 14);
      const currentA = -(3.15 + 0.22 * Math.sin(tSec * 0.9));
      const powerW = Math.abs(vbusV * currentA);
      return {
        timestampMs: Math.round(tSec * 1000),
        vbusV,
        currentA,
        powerW,
        rippleMvpp: 41.2 + 5.1 * Math.sin(tSec * 3.7),
        dieTempC: 35.8 + 0.8 * Math.sin(tSec * 0.5),
        energyWh: prevE + (powerW * dt) / 3600,
        chargeMah: prevC + (Math.abs(currentA) * 1000 * dt) / 3600,
        cc1V: 0.42,
        cc2V: 5.0,
        dpV: 0.01,
        dnV: 0.01,
        pdContractIdx: 4,
        flags: FLAG_REVERSE_FLOW | FLAG_EMARKER_PRESENT | FLAG_CABLE_5A | FLAG_AUX_POWERED,
        cableMohm: 102,
        seq,
        direction: 'REV',
      };
    },
  },
];
