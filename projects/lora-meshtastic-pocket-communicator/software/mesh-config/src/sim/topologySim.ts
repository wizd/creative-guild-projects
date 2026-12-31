import { estimateRxSensitivityDbm } from '../protocol/meshCrypto.js';

export type ScenarioId = 'ridge' | 'urban' | 'alpine';

export interface SimNode {
  id: number;
  callsign: string;
  xKm: number; // 0..12 km offline coordinate grid
  yKm: number; // 0..8 km
  altM: number;
  batteryPct: number;
  online: boolean;
  sameKey: boolean;
}

export interface RadioLink {
  a: number;
  b: number;
  distanceKm: number;
  rssiDbm: number;
  snrDb: number;
  marginDb: number;
}

export interface HopEvent {
  step: number;
  timeMs: number;
  fromId: number;
  fromCallsign: string;
  toId: number;
  toCallsign: string;
  hopNumber: number;
  remainingTtl: number;
  rssiDbm: number;
  snrDb: number;
  status: 'delivered' | 'relayed' | 'dedup_drop' | 'auth_fail' | 'ttl_expired';
}

export interface FloodSimResult {
  originId: number;
  message: string;
  isSos: boolean;
  events: HopEvent[];
  reachedNodeIds: number[];
  eligibleCount: number;
  deliveryRatePct: number;
  maxHopsUsed: number;
  totalAirTx: number;
  dedupDrops: number;
  authFails: number;
}

export interface TerrainScenario {
  id: ScenarioId;
  name: string;
  envLossDbPerKm: number; // extra clutter attenuation
  contours: Array<{ cx: number; cy: number; rx: number; ry: number; label: string }>;
  nodes: SimNode[];
}

export function createScenario(id: ScenarioId): TerrainScenario {
  if (id === 'urban') {
    return {
      id: 'urban',
      name: '城市街区 · Urban Grid (High Clutter)',
      envLossDbPerKm: 5.5,
      contours: [
        { cx: 3.0, cy: 2.5, rx: 1.8, ry: 1.2, label: 'CBD +80m' },
        { cx: 8.5, cy: 5.5, rx: 2.1, ry: 1.4, label: 'TOWER +120m' },
      ],
      nodes: [
        { id: 1, callsign: 'BASE-01', xKm: 1.4, yKm: 6.2, altM: 35, batteryPct: 96, online: true, sameKey: true },
        { id: 2, callsign: 'ROOF-02', xKm: 3.6, yKm: 4.5, altM: 95, batteryPct: 88, online: true, sameKey: true },
        { id: 3, callsign: 'MALL-03', xKm: 5.8, yKm: 6.0, altM: 42, batteryPct: 79, online: true, sameKey: true },
        { id: 4, callsign: 'PARK-04', xKm: 6.1, yKm: 2.8, altM: 30, batteryPct: 84, online: true, sameKey: true },
        { id: 5, callsign: 'TOWR-05', xKm: 8.4, yKm: 4.6, altM: 125, batteryPct: 91, online: true, sameKey: true },
        { id: 6, callsign: 'EAST-06', xKm: 10.6, yKm: 2.4, altM: 40, batteryPct: 68, online: true, sameKey: true },
        { id: 7, callsign: 'PORT-07', xKm: 10.8, yKm: 6.6, altM: 28, batteryPct: 73, online: true, sameKey: true },
        { id: 8, callsign: 'ROGUE-X', xKm: 5.2, yKm: 4.2, altM: 50, batteryPct: 80, online: true, sameKey: false },
      ],
    };
  }
  if (id === 'alpine') {
    return {
      id: 'alpine',
      name: '山地搜救 · Alpine SAR (Relay Peak)',
      envLossDbPerKm: 1.4,
      contours: [
        { cx: 5.8, cy: 3.4, rx: 3.1, ry: 2.1, label: 'PEAK 2140m' },
        { cx: 9.8, cy: 5.8, rx: 2.0, ry: 1.5, label: 'RIDGE 1760m' },
      ],
      nodes: [
        { id: 1, callsign: 'SAR-HQ', xKm: 1.2, yKm: 6.5, altM: 920, batteryPct: 98, online: true, sameKey: true },
        { id: 2, callsign: 'PASS-02', xKm: 3.5, yKm: 4.4, altM: 1480, batteryPct: 86, online: true, sameKey: true },
        { id: 3, callsign: 'PEAK-R3', xKm: 6.0, yKm: 3.2, altM: 2140, batteryPct: 93, online: true, sameKey: true },
        { id: 4, callsign: 'NORTH-4', xKm: 8.6, yKm: 1.8, altM: 1620, batteryPct: 64, online: true, sameKey: true },
        { id: 5, callsign: 'VALY-05', xKm: 9.4, yKm: 5.6, altM: 1310, batteryPct: 58, online: true, sameKey: true },
        { id: 6, callsign: 'TEAM-06', xKm: 11.1, yKm: 4.2, altM: 1190, batteryPct: 47, online: true, sameKey: true },
      ],
    };
  }
  return {
    id: 'ridge',
    name: '山谷徒步 · Ridge Trail (Default)',
    envLossDbPerKm: 5.4,
    contours: [
      { cx: 4.0, cy: 3.0, rx: 2.8, ry: 1.8, label: '820m' },
      { cx: 8.4, cy: 5.1, rx: 2.6, ry: 1.9, label: '960m' },
      { cx: 6.2, cy: 6.6, rx: 1.9, ry: 1.1, label: '640m' },
    ],
    nodes: [
      { id: 1, callsign: 'BASE-01', xKm: 1.3, yKm: 6.0, altM: 420, batteryPct: 95, online: true, sameKey: true },
      { id: 2, callsign: 'TRAIL-2', xKm: 3.4, yKm: 4.1, altM: 680, batteryPct: 89, online: true, sameKey: true },
      { id: 3, callsign: 'RIDGE-3', xKm: 5.6, yKm: 2.5, altM: 840, batteryPct: 82, online: true, sameKey: true },
      { id: 4, callsign: 'CREEK-4', xKm: 5.9, yKm: 6.2, altM: 510, batteryPct: 76, online: true, sameKey: true },
      { id: 5, callsign: 'PASS-05', xKm: 8.2, yKm: 4.8, altM: 940, batteryPct: 91, online: true, sameKey: true },
      { id: 6, callsign: 'CAMP-06', xKm: 10.6, yKm: 2.9, altM: 710, batteryPct: 67, online: true, sameKey: true },
      { id: 7, callsign: 'OTHER-K', xKm: 8.1, yKm: 1.7, altM: 690, batteryPct: 85, online: true, sameKey: false },
    ],
  };
}

export function computeLinks(
  nodes: SimNode[],
  params: { freqHz: number; sf: number; bwKhz: number; txPowerDbm: number; envLossDbPerKm: number },
): RadioLink[] {
  const freqMhz = params.freqHz / 1e6;
  const rxSens = estimateRxSensitivityDbm(params.sf, params.bwKhz);
  const links: RadioLink[] = [];

  for (let i = 0; i < nodes.length; i++) {
    for (let j = i + 1; j < nodes.length; j++) {
      const a = nodes[i];
      const b = nodes[j];
      if (!a.online || !b.online) continue;
      const distKm = Math.max(0.15, Math.hypot(a.xKm - b.xKm, a.yKm - b.yKm));
      // FSPL(dB) = 32.44 + 20*log10(d_km) + 20*log10(f_MHz)
      const fspl = 32.44 + 20 * Math.log10(distKm) + 20 * Math.log10(freqMhz);
      // Elevation clearance bonus (higher average altitude reduces Fresnel obstruction)
      const avgAlt = (a.altM + b.altM) / 2;
      const elevBonus = Math.min(8, Math.max(0, (avgAlt - 200) / 180));
      const clutterLoss = distKm * params.envLossDbPerKm;
      const antennaGainDb = 4.0; // 2dBi + 2dBi SMA whip antennas
      const rssi = Math.round((params.txPowerDbm + antennaGainDb - fspl - clutterLoss + elevBonus) * 10) / 10;
      const noiseFloor = -174 + 10 * Math.log10(params.bwKhz * 1000) + 6;
      const snr = Math.round((rssi - noiseFloor) * 10) / 10;
      const margin = Math.round((rssi - rxSens) * 10) / 10;
      if (margin >= 0) {
        links.push({ a: a.id, b: b.id, distanceKm: Math.round(distKm * 100) / 100, rssiDbm: rssi, snrDb: snr, marginDb: margin });
      }
    }
  }
  return links;
}

export function simulateManagedFlood(opts: {
  nodes: SimNode[];
  links: RadioLink[];
  originId: number;
  message: string;
  maxHops: number;
  isSos: boolean;
}): FloodSimResult {
  const byId = new Map(opts.nodes.map((n) => [n.id, n]));
  const origin = byId.get(opts.originId);
  if (!origin || !origin.online) {
    return {
      originId: opts.originId,
      message: opts.message,
      isSos: opts.isSos,
      events: [],
      reachedNodeIds: [],
      eligibleCount: 0,
      deliveryRatePct: 0,
      maxHopsUsed: 0,
      totalAirTx: 0,
      dedupDrops: 0,
      authFails: 0,
    };
  }

  const adj = new Map<number, Array<{ peerId: number; link: RadioLink }>>();
  for (const l of opts.links) {
    if (!adj.has(l.a)) adj.set(l.a, []);
    if (!adj.has(l.b)) adj.set(l.b, []);
    adj.get(l.a)!.push({ peerId: l.b, link: l });
    adj.get(l.b)!.push({ peerId: l.a, link: l });
  }

  const startTtl = opts.isSos ? Math.max(opts.maxHops, 5) : opts.maxHops;
  const seenByNode = new Set<number>([opts.originId]);
  const reached = new Set<number>([opts.originId]);
  const events: HopEvent[] = [];

  interface QueueTx {
    timeMs: number;
    senderId: number;
    remainingTtl: number;
    hopNumber: number;
  }
  const pq: QueueTx[] = [{ timeMs: 0, senderId: opts.originId, remainingTtl: startTtl, hopNumber: 0 }];

  let totalAirTx = 0;
  let dedupDrops = 0;
  let authFails = 0;
  let maxHopsUsed = 0;
  let step = 0;

  while (pq.length > 0) {
    pq.sort((a, b) => a.timeMs - b.timeMs);
    const tx = pq.shift()!;
    const sender = byId.get(tx.senderId)!;
    totalAirTx++;

    const neighbors = adj.get(tx.senderId) || [];
    for (const { peerId, link } of neighbors) {
      const peer = byId.get(peerId);
      if (!peer || !peer.online) continue;
      step++;
      const rxTime = tx.timeMs + 25;

      if (seenByNode.has(peerId)) {
        dedupDrops++;
        events.push({
          step,
          timeMs: rxTime,
          fromId: sender.id,
          fromCallsign: sender.callsign,
          toId: peer.id,
          toCallsign: peer.callsign,
          hopNumber: tx.hopNumber + 1,
          remainingTtl: tx.remainingTtl,
          rssiDbm: link.rssiDbm,
          snrDb: link.snrDb,
          status: 'dedup_drop',
        });
        continue;
      }

      if (!peer.sameKey) {
        authFails++;
        events.push({
          step,
          timeMs: rxTime,
          fromId: sender.id,
          fromCallsign: sender.callsign,
          toId: peer.id,
          toCallsign: peer.callsign,
          hopNumber: tx.hopNumber + 1,
          remainingTtl: tx.remainingTtl,
          rssiDbm: link.rssiDbm,
          snrDb: link.snrDb,
          status: 'auth_fail',
        });
        continue;
      }

      seenByNode.add(peerId);
      reached.add(peerId);
      maxHopsUsed = Math.max(maxHopsUsed, tx.hopNumber + 1);

      const nextTtl = tx.remainingTtl - 1;
      const willRelay = nextTtl > 0;
      events.push({
        step,
        timeMs: rxTime,
        fromId: sender.id,
        fromCallsign: sender.callsign,
        toId: peer.id,
        toCallsign: peer.callsign,
        hopNumber: tx.hopNumber + 1,
        remainingTtl: nextTtl,
        rssiDbm: link.rssiDbm,
        snrDb: link.snrDb,
        status: willRelay ? 'relayed' : 'delivered',
      });

      if (willRelay) {
        const clampedSnr = Math.max(-15, Math.min(15, link.snrDb));
        const backoff = opts.isSos ? 15 : 40 + Math.round((clampedSnr + 15) * 12);
        pq.push({
          timeMs: rxTime + backoff,
          senderId: peerId,
          remainingTtl: nextTtl,
          hopNumber: tx.hopNumber + 1,
        });
      }
    }
  }

  const eligible = opts.nodes.filter((n) => n.online && n.sameKey && n.id !== opts.originId);
  const reachedPeers = Array.from(reached).filter((id) => id !== opts.originId);
  const deliveryRatePct =
    eligible.length === 0 ? 100 : Math.round((reachedPeers.length / eligible.length) * 1000) / 10;

  return {
    originId: opts.originId,
    message: opts.message,
    isSos: opts.isSos,
    events,
    reachedNodeIds: Array.from(reached),
    eligibleCount: eligible.length,
    deliveryRatePct,
    maxHopsUsed,
    totalAirTx,
    dedupDrops,
    authFails,
  };
}
