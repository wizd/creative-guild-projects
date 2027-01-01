import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";

export function signHmacSha256(secret: string, payload: string): string {
  return createHmac("sha256", secret).update(payload, "utf8").digest("hex");
}

export function verifyHmacSha256(secret: string, payload: string, providedHex: string): boolean {
  if (!secret || !providedHex || providedHex.length !== 64) {
    return false;
  }
  const expected = signHmacSha256(secret, payload);
  try {
    return timingSafeEqual(Buffer.from(expected, "hex"), Buffer.from(providedHex.toLowerCase(), "hex"));
  } catch {
    return false;
  }
}

export function generateDeviceSecret(): string {
  return randomBytes(24).toString("hex");
}
