#!/usr/bin/env node
import { execFileSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const distDir = path.join(root, "dist");
const publicDir = path.join(root, "public");

rmSync(distDir, { recursive: true, force: true });
mkdirSync(distDir, { recursive: true });

// Resolve tsc from local node_modules or preinstalled global dev-tools
const tscCandidates = [
  path.join(root, "node_modules", ".bin", "tsc"),
  "/opt/dev-tools/node_modules/.bin/tsc",
  "tsc",
];
const tscBin = tscCandidates.find((p) => p === "tsc" || existsSync(p));
execFileSync(tscBin, ["-p", path.join(root, "tsconfig.json")], { stdio: "inherit" });

cpSync(publicDir, distDir, { recursive: true });
console.log(`Built MacroDeck WebHID Configurator -> ${distDir}`);
