import { execFileSync } from "node:child_process";
import { cpSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const distDir = resolve(root, "dist");

rmSync(distDir, { recursive: true, force: true });
mkdirSync(distDir, { recursive: true });

execFileSync("tsc", ["-p", resolve(root, "tsconfig.json")], {
  cwd: root,
  stdio: "inherit",
});

cpSync(resolve(root, "index.html"), resolve(distDir, "index.html"));
cpSync(resolve(root, "src", "styles.css"), resolve(distDir, "styles.css"));

console.log("Built airgauge-app -> dist/");
