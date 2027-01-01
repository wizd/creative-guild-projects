import type { AppConfig } from "./types.js";

function parseBool(val: string | undefined, fallback: boolean): boolean {
  if (val === undefined || val === "") return fallback;
  return val.toLowerCase() === "true" || val === "1";
}

export function loadConfig(overrides: Partial<AppConfig> = {}): AppConfig {
  return {
    port: overrides.port ?? Number(process.env.PORT ?? 8080),
    host: overrides.host ?? process.env.HOST ?? "127.0.0.1",
    dbPath: overrides.dbPath ?? process.env.AQUAGUARD_DB_PATH ?? "/tmp/aquaguard.sqlite",
    adminToken: overrides.adminToken ?? process.env.AQUAGUARD_ADMIN_TOKEN ?? "",
    allowPrivateWebhooks:
      overrides.allowPrivateWebhooks ?? parseBool(process.env.AQUAGUARD_ALLOW_PRIVATE_WEBHOOKS, false),
    seedDemo: overrides.seedDemo ?? parseBool(process.env.AQUAGUARD_SEED_DEMO, true),
    offlineCheckMs: overrides.offlineCheckMs ?? Number(process.env.AQUAGUARD_OFFLINE_CHECK_MS ?? 60_000),
    requireDeviceSignature:
      overrides.requireDeviceSignature ?? parseBool(process.env.AQUAGUARD_REQUIRE_SIGNATURE, true),
  };
}
