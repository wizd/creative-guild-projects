import crypto from "node:crypto";

export interface AuthGuardState {
  failedAttempts: number;
  lockedUntilMs: number;
}

const MAX_PIN_ATTEMPTS = 5;
const LOCKOUT_MS = 300_000;

/**
 * Strictly verify RFC1918 private LAN, loopback, and link-local IPv4/IPv6 addresses.
 * Rejects public internet clients to enforce 100% LAN zero-cloud isolation.
 */
export function isLanAddress(rawIp: string | undefined): boolean {
  if (!rawIp) return false;
  let ip = rawIp.trim();
  if (ip === "::1") return true;
  if (ip.startsWith("::ffff:")) {
    ip = ip.slice(7);
  }
  // IPv6 ULA (fc00::/7) or link-local (fe80::/10)
  if (ip.includes(":")) {
    const low = ip.toLowerCase();
    return low.startsWith("fc") || low.startsWith("fd") || low.startsWith("fe80:");
  }
  const parts = ip.split(".");
  if (parts.length !== 4) return false;
  const nums = parts.map((p) => Number(p));
  if (nums.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) return false;
  const [a, b] = nums;
  if (a === 10) return true;
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 127) return true;
  if (a === 169 && b === 254) return true;
  return false;
}

export function constantTimeEqualStr(a: string, b: string): boolean {
  const bufA = Buffer.from(a, "utf8");
  const bufB = Buffer.from(b, "utf8");
  if (bufA.length !== bufB.length) return false;
  return crypto.timingSafeEqual(bufA, bufB);
}

export function signSessionToken(secret: Buffer, expiresAtSec: number): string {
  const payload = String(expiresAtSec);
  const sig = crypto.createHmac("sha256", secret).update(payload).digest("hex");
  return `${payload}.${sig}`;
}

export function verifySessionToken(
  secret: Buffer,
  token: string | undefined,
  nowSec = Math.floor(Date.now() / 1000)
): boolean {
  if (!token) return false;
  const parts = token.split(".");
  if (parts.length !== 2) return false;
  const [expStr, sigHex] = parts;
  if (!/^\d+$/.test(expStr) || !/^[0-9a-f]{64}$/.test(sigHex)) return false;
  const exp = Number(expStr);
  if (!Number.isFinite(exp) || exp < nowSec) return false;
  const expected = signSessionToken(secret, exp);
  return constantTimeEqualStr(expected, token);
}

export function parseCookie(header: string | undefined, name: string): string | undefined {
  if (!header) return undefined;
  for (const part of header.split(";")) {
    const idx = part.indexOf("=");
    if (idx < 0) continue;
    const k = part.slice(0, idx).trim();
    if (k === name) {
      return part.slice(idx + 1).trim();
    }
  }
  return undefined;
}

export function verifyPinWithGuard(
  guard: AuthGuardState,
  expectedPin: string,
  providedPin: string,
  nowMs = Date.now()
): { ok: boolean; locked: boolean; retryAfterSec: number } {
  if (guard.lockedUntilMs > nowMs) {
    return {
      ok: false,
      locked: true,
      retryAfterSec: Math.ceil((guard.lockedUntilMs - nowMs) / 1000),
    };
  }
  if (constantTimeEqualStr(expectedPin, providedPin)) {
    guard.failedAttempts = 0;
    guard.lockedUntilMs = 0;
    return { ok: true, locked: false, retryAfterSec: 0 };
  }
  guard.failedAttempts += 1;
  if (guard.failedAttempts >= MAX_PIN_ATTEMPTS) {
    guard.lockedUntilMs = nowMs + LOCKOUT_MS;
    return { ok: false, locked: true, retryAfterSec: Math.ceil(LOCKOUT_MS / 1000) };
  }
  return { ok: false, locked: false, retryAfterSec: 0 };
}
