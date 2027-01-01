import {
  AdvFrame,
  EpochIdentity,
  FINDTAG_DEFAULT_TX_PWR,
  FLAG_LED_BLINK,
  FLAG_LOST_MODE,
  FLAG_LOW_BATTERY,
  FLAG_RINGING,
  bytesToHex,
  cr2032MvToPct,
  deriveEpochIdentity,
  estimateBatteryDays,
  packAdvFrame,
  unpackAdvFrame,
} from './protocol';
import { ProximityZone, RssiKalmanFilter } from './rssi';

export interface RssiSamplePoint {
  raw: number;
  filtered: number;
}

export interface TrackedTag {
  id: string;
  nameZh: string;
  nameEn: string;
  icon: 'keys' | 'backpack';
  color: string;
  source: 'simulator' | 'webbluetooth';
  masterKey: Uint8Array;
  epoch: number;
  identity: EpochIdentity;
  bearingDeg: number;
  targetDistanceM: number;
  rawRssi: number;
  filteredRssi: number;
  estimatedDistanceM: number;
  zone: ProximityZone;
  vbatMv: number;
  batteryPct: number;
  lowBattery: boolean;
  ringing: boolean;
  ringRemainingSec: number;
  ledBlinking: boolean;
  ledRemainingSec: number;
  lostMode: boolean;
  lostMessage: string;
  advIntervalMs: number;
  estBatteryDays: number;
  lastAdvPduHex: string;
  lastAdvFrame: AdvFrame | null;
  history: RssiSamplePoint[];
  filter: RssiKalmanFilter;
}

function makeSeedKey(seedByte: number): Uint8Array {
  const k = new Uint8Array(32);
  for (let i = 0; i < 32; i++) {
    k[i] = (seedByte + i * 13) & 0xff;
  }
  return k;
}

function buildTag(params: {
  id: string;
  nameZh: string;
  nameEn: string;
  icon: 'keys' | 'backpack';
  color: string;
  seedByte: number;
  epoch: number;
  bearingDeg: number;
  targetDistanceM: number;
  vbatMv: number;
  lostMode: boolean;
  lostMessage: string;
}): TrackedTag {
  const masterKey = makeSeedKey(params.seedByte);
  const identity = deriveEpochIdentity(masterKey, params.epoch);
  const filter = new RssiKalmanFilter(FINDTAG_DEFAULT_TX_PWR, 2.2);
  const idealRssi = RssiKalmanFilter.distanceToIdealRssi(params.targetDistanceM);
  const history: RssiSamplePoint[] = [];

  for (let i = 0; i < 8; i++) {
    const jitter = ((i % 3) - 1) * 0.9;
    const raw = idealRssi + jitter;
    const filt = filter.update(raw);
    history.push({ raw, filtered: filt });
  }

  const batteryPct = cr2032MvToPct(params.vbatMv);
  const lowBattery = params.vbatMv <= 2400 || batteryPct <= 15;
  const advIntervalMs = params.lostMode ? 1000 : lowBattery ? 5000 : 2000;
  const flags =
    (params.lostMode ? FLAG_LOST_MODE : 0) | (lowBattery ? FLAG_LOW_BATTERY : 0);
  const pdu = packAdvFrame(identity, flags, batteryPct, FINDTAG_DEFAULT_TX_PWR);
  const estimatedDistanceM = filter.estimateDistanceMeters();

  return {
    id: params.id,
    nameZh: params.nameZh,
    nameEn: params.nameEn,
    icon: params.icon,
    color: params.color,
    source: 'simulator',
    masterKey,
    epoch: params.epoch,
    identity,
    bearingDeg: params.bearingDeg,
    targetDistanceM: params.targetDistanceM,
    rawRssi: history[history.length - 1].raw,
    filteredRssi: filter.getFilteredRssi(),
    estimatedDistanceM,
    zone: RssiKalmanFilter.classifyZone(estimatedDistanceM),
    vbatMv: params.vbatMv,
    batteryPct,
    lowBattery,
    ringing: false,
    ringRemainingSec: 0,
    ledBlinking: false,
    ledRemainingSec: 0,
    lostMode: params.lostMode,
    lostMessage: params.lostMessage,
    advIntervalMs,
    estBatteryDays: estimateBatteryDays(advIntervalMs, batteryPct),
    lastAdvPduHex: bytesToHex(pdu),
    lastAdvFrame: unpackAdvFrame(pdu, identity.epochKey),
    history,
    filter,
  };
}

export class DualTagSimulator {
  public tags: TrackedTag[];
  private tickIndex = 0;

  constructor(initialEpoch = Math.floor(Date.now() / 1000 / 900)) {
    this.tags = [
      buildTag({
        id: 'keys-01',
        nameZh: '随身钥匙 · Keys',
        nameEn: 'House Keys · Tag #1',
        icon: 'keys',
        color: '#2dd4bf',
        seedByte: 0x31,
        epoch: initialEpoch,
        bearingDeg: 42,
        targetDistanceM: 1.35,
        vbatMv: 2920,
        lostMode: false,
        lostMessage: '拾到请联系失主 / Found? Contact owner via FindTag BLE.',
      }),
      buildTag({
        id: 'pack-02',
        nameZh: '通勤背包 · Backpack',
        nameEn: 'Commuter Pack · Tag #2',
        icon: 'backpack',
        color: '#f59e0b',
        seedByte: 0x77,
        epoch: initialEpoch,
        bearingDeg: 215,
        targetDistanceM: 5.4,
        vbatMv: 2360,
        lostMode: false,
        lostMessage: '背包内有个人证件，请拨打联系或靠近响铃归还。',
      }),
    ];
  }

  public getTag(id: string): TrackedTag {
    return this.tags.find((t) => t.id === id) ?? this.tags[0];
  }

  public step(elapsedSec = 0.5): void {
    this.tickIndex++;
    for (const tag of this.tags) {
      if (tag.source !== 'simulator') continue;
      // Gentle deterministic angular drift + realistic BLE multipath noise
      tag.bearingDeg = (tag.bearingDeg + (tag.id === 'keys-01' ? 1.4 : -0.9) + 360) % 360;
      const ideal = RssiKalmanFilter.distanceToIdealRssi(tag.targetDistanceM);
      const wave = Math.sin(this.tickIndex * 0.65 + (tag.id === 'keys-01' ? 0 : 2.1)) * 1.6;
      const multipathSpike = this.tickIndex % 17 === 0 ? -9.5 : 0;
      const raw = ideal + wave + multipathSpike;

      const filtered = tag.filter.update(raw);
      const dist = tag.filter.estimateDistanceMeters();
      tag.rawRssi = raw;
      tag.filteredRssi = filtered;
      tag.estimatedDistanceM = dist;
      tag.zone = RssiKalmanFilter.classifyZone(dist);
      tag.history.push({ raw, filtered });
      if (tag.history.length > 36) tag.history.shift();

      if (tag.ringRemainingSec > 0) {
        tag.ringRemainingSec = Math.max(0, tag.ringRemainingSec - elapsedSec);
        tag.ringing = tag.ringRemainingSec > 0;
      }
      if (tag.ledRemainingSec > 0) {
        tag.ledRemainingSec = Math.max(0, tag.ledRemainingSec - elapsedSec);
        tag.ledBlinking = tag.ledRemainingSec > 0;
      }

      this.refreshAdvFrame(tag);
    }
  }

  public setTargetDistance(id: string, distanceM: number): void {
    const tag = this.getTag(id);
    tag.targetDistanceM = Math.max(0.25, Math.min(14.0, distanceM));
    // Push 3 clean samples so UI responds crisply while preserving Kalman smoothing
    const ideal = RssiKalmanFilter.distanceToIdealRssi(tag.targetDistanceM);
    for (let i = 0; i < 3; i++) {
      const filt = tag.filter.update(ideal);
      tag.rawRssi = ideal;
      tag.filteredRssi = filt;
      tag.history.push({ raw: ideal, filtered: filt });
      if (tag.history.length > 36) tag.history.shift();
    }
    tag.estimatedDistanceM = tag.filter.estimateDistanceMeters();
    tag.zone = RssiKalmanFilter.classifyZone(tag.estimatedDistanceM);
    this.refreshAdvFrame(tag);
  }

  public toggleRing(id: string, durationSec = 10): boolean {
    const tag = this.getTag(id);
    if (tag.ringing) {
      tag.ringing = false;
      tag.ringRemainingSec = 0;
    } else {
      tag.ringing = true;
      tag.ringRemainingSec = durationSec;
    }
    this.refreshAdvFrame(tag);
    return tag.ringing;
  }

  public triggerLedBlink(id: string, durationSec = 8): void {
    const tag = this.getTag(id);
    tag.ledBlinking = true;
    tag.ledRemainingSec = durationSec;
    this.refreshAdvFrame(tag);
  }

  public setLostMode(id: string, enabled: boolean, message?: string): void {
    const tag = this.getTag(id);
    tag.lostMode = enabled;
    if (message !== undefined && message.trim().length > 0) {
      tag.lostMessage = message.trim();
    }
    tag.advIntervalMs = enabled ? 1000 : tag.lowBattery ? 5000 : 2000;
    tag.estBatteryDays = estimateBatteryDays(tag.advIntervalMs, tag.batteryPct);
    this.refreshAdvFrame(tag);
  }

  public rotateEpoch(id: string): EpochIdentity {
    const tag = this.getTag(id);
    tag.epoch += 1;
    tag.identity = deriveEpochIdentity(tag.masterKey, tag.epoch);
    this.refreshAdvFrame(tag);
    return tag.identity;
  }

  private refreshAdvFrame(tag: TrackedTag): void {
    const flags =
      (tag.ringing ? FLAG_RINGING : 0) |
      (tag.ledBlinking ? FLAG_LED_BLINK : 0) |
      (tag.lostMode ? FLAG_LOST_MODE : 0) |
      (tag.lowBattery ? FLAG_LOW_BATTERY : 0);
    const pdu = packAdvFrame(tag.identity, flags, tag.batteryPct, FINDTAG_DEFAULT_TX_PWR);
    tag.lastAdvPduHex = bytesToHex(pdu);
    tag.lastAdvFrame = unpackAdvFrame(pdu, tag.identity.epochKey);
  }
}
