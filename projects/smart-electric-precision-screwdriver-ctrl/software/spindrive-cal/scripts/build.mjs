import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, "..");
const distDir = resolve(root, "dist");

rmSync(distDir, { recursive: true, force: true });
mkdirSync(distDir, { recursive: true });

execFileSync("tsc", ["-p", resolve(root, "tsconfig.json")], { stdio: "inherit" });
cpSync(resolve(root, "public"), distDir, { recursive: true });

console.log(`Built spindrive-cal -> ${distDir}`);
