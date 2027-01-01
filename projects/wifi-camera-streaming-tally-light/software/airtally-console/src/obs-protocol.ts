import crypto from 'node:crypto';
import type { RgbColor, StudioFlags, TallyDevice, TallyState } from './types.js';

export const OBS_SUB_AIRTALLY_MASK = (1 << 2) | (1 << 3) | (1 << 6) | (1 << 10);

/**
 * OBS Studio WebSocket v5 SHA-256 authentication (exact parity with firmware obs_ws_v5.c):
 *   secret = base64(sha256(password + salt))
 *   auth   = base64(sha256(secret + challenge))
 */
export function computeObsV5Auth(password: string, salt: string, challenge: string): string {
  const secret = crypto
    .createHash('sha256')
    .update(`${password}${salt}`, 'utf8')
    .digest('base64');
  return crypto
    .createHash('sha256')
    .update(`${secret}${challenge}`, 'utf8')
    .digest('base64');
}

export function buildObsV5IdentifyPayload(
  rpcVersion: number,
  authentication?: string
): Record<string, unknown> {
  const d: Record<string, unknown> = {
    rpcVersion: rpcVersion > 0 ? rpcVersion : 1,
    eventSubscriptions: OBS_SUB_AIRTALLY_MASK,
  };
  if (authentication) {
    d.authentication = authentication;
  }
  return { op: 1, d };
}

export interface VmixTallyResult {
  cameras: Array<'OFF' | 'PROGRAM' | 'PREVIEW'>;
  recording: boolean;
  streaming: boolean;
}

export function parseVmixTcpTally(line: string): VmixTallyResult | null {
  const trimmed = line.trim();
  if (!trimmed.startsWith('TALLY OK ')) return null;
  const digits = trimmed.slice('TALLY OK '.length).trim();
  if (!digits || !/^[012]+$/.test(digits)) return null;
  const cameras = digits.slice(0, 8).split('').map((ch) => {
    if (ch === '1') return 'PROGRAM' as const;
    if (ch === '2') return 'PREVIEW' as const;
    return 'OFF' as const;
  });
  return { cameras, recording: false, streaming: false };
}

export function parseVmixHttpXml(xml: string): VmixTallyResult | null {
  const activeMatch = xml.match(/<active>(\d+)<\/active>/i);
  const previewMatch = xml.match(/<preview>(\d+)<\/preview>/i);
  if (!activeMatch && !previewMatch) return null;

  const cameras: Array<'OFF' | 'PROGRAM' | 'PREVIEW'> = Array(8).fill('OFF');
  const activeIdx = activeMatch ? Number(activeMatch[1]) - 1 : -1;
  const previewIdx = previewMatch ? Number(previewMatch[1]) - 1 : -1;
  if (previewIdx >= 0 && previewIdx < 8) cameras[previewIdx] = 'PREVIEW';
  if (activeIdx >= 0 && activeIdx < 8) cameras[activeIdx] = 'PROGRAM';

  const recMatch = xml.match(/<recording>(true|false)<\/recording>/i);
  const strMatch = xml.match(/<streaming>(true|false)<\/streaming>/i);

  return {
    cameras,
    recording: recMatch ? recMatch[1].toLowerCase() === 'true' : false,
    streaming: strMatch ? strMatch[1].toLowerCase() === 'true' : false,
  };
}

export function resolveDeviceTally(
  device: Pick<TallyDevice, 'cameraSlot' | 'scenePattern'>,
  studio: StudioFlags
): TallyState {
  const slotTag = `CAM${device.cameraSlot}`.toLowerCase();
  const pat = (device.scenePattern || slotTag).toLowerCase();
  const pgm = studio.programScene.toLowerCase();
  const pvw = studio.previewScene.toLowerCase();

  if (studio.programCamera === device.cameraSlot || pgm.includes(pat) || pgm.includes(slotTag)) {
    return 'PROGRAM';
  }
  if (
    studio.studioMode &&
    (studio.previewCamera === device.cameraSlot || (pvw.length > 0 && (pvw.includes(pat) || pvw.includes(slotTag))))
  ) {
    return 'PREVIEW';
  }
  if (studio.recording) {
    return 'RECORDING';
  }
  if (studio.micMuted) {
    return 'MUTE_ALERT';
  }
  return 'IDLE';
}

function toHex(r: number, g: number, b: number): string {
  const h = (n: number) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, '0');
  return `#${h(r)}${h(g)}${h(b)}`;
}

export function computeDualSidedColors(
  state: TallyState,
  frontBrightnessPct: number,
  rearRatioPct: number
): { front: RgbColor; rear: RgbColor } {
  const palette: Record<TallyState, [number, number, number]> = {
    PROGRAM: [255, 30, 30],
    PREVIEW: [18, 224, 96],
    RECORDING: [30, 120, 255],
    MUTE_ALERT: [255, 152, 0],
    IDLE: [0, 0, 0],
  };

  const [br, bg, bb] = palette[state];
  const fScale = Math.max(0, Math.min(100, frontBrightnessPct)) / 100;
  const rScale = Math.min(0.3, (fScale * Math.max(5, Math.min(40, rearRatioPct))) / 100);

  const fr = Math.round(br * fScale);
  const fg = Math.round(bg * fScale);
  const fb = Math.round(bb * fScale);

  let rr = Math.min(64, Math.round(br * rScale));
  let rg = Math.min(64, Math.round(bg * rScale));
  let rb = Math.min(64, Math.round(bb * rScale));
  if (state === 'IDLE') {
    rr = 10;
    rg = 14;
    rb = 22;
  }

  return {
    front: { r: fr, g: fg, b: fb, hex: toHex(fr, fg, fb) },
    rear: { r: rr, g: rg, b: rb, hex: toHex(rr, rg, rb) },
  };
}
