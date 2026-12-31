import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const portalRoot = resolve(__dirname, "..");
const repoRoot = resolve(portalRoot, "..");
const distWeb = resolve(portalRoot, "dist", "web");
const srcWeb = resolve(portalRoot, "src", "web");
const fwWww = resolve(repoRoot, "firmware", "components", "wifi_portal", "www");

mkdirSync(distWeb, { recursive: true });
mkdirSync(fwWww, { recursive: true });

copyFileSync(resolve(srcWeb, "index.html"), resolve(distWeb, "index.html"));
copyFileSync(resolve(srcWeb, "styles.css"), resolve(distWeb, "styles.css"));

for (const fname of ["index.html", "styles.css", "app.js"]) {
  copyFileSync(resolve(distWeb, fname), resolve(fwWww, fname));
}

console.log(`Synced portal web assets -> ${fwWww}`);
