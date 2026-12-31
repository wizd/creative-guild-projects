#!/usr/bin/env node
/**
 * Generate 3 crisp 640x480 JPEG sample camera scenes for the ESP32-CAM simulator
 * using Playwright headless Chromium (--no-sandbox --disable-dev-shm-usage).
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire("/opt/dev-tools/package.json");
const { chromium } = require("playwright");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.resolve(__dirname, "..", "assets");
fs.mkdirSync(OUT_DIR, { recursive: true });

const scenes = [
  {
    file: "porch_idle.jpg",
    title: "FRONT PORCH · IDLE",
    badge: "OV2640 VGA · DAYLIGHT",
    accent: "#38bcb7",
    bg1: "#182838",
    bg2: "#0d1722",
    visitor: false,
    note: "Clear walkway · 0 motion",
  },
  {
    file: "porch_visitor.jpg",
    title: "VISITOR AT DOOR · RING",
    badge: "BUTTON TRIGGERED · CHIME",
    accent: "#34d399",
    bg1: "#1c3330",
    bg2: "#0e1d1c",
    visitor: true,
    note: "Courier holding parcel · 0.9m",
  },
  {
    file: "porch_pir.jpg",
    title: "PORCH APPROACH · PIR",
    badge: "AM312 PIR · AUTO SNAPSHOT",
    accent: "#f5a623",
    bg1: "#2d2416",
    bg2: "#16110b",
    visitor: true,
    note: "Motion detected in 3m zone",
  },
];

function sceneHtml(s) {
  return `<!DOCTYPE html><html><body style="margin:0;width:640px;height:480px;overflow:hidden;font-family:monospace;background:radial-gradient(circle at 50% 35%,${s.bg1},${s.bg2});color:#e2e8f0;position:relative">
  <svg width="640" height="480" viewBox="0 0 640 480" xmlns="http://www.w3.org/2000/svg">
    <!-- Perspective hallway / porch architecture -->
    <polygon points="0,370 640,370 640,480 0,480" fill="#0b1218"/>
    <line x1="0" y1="370" x2="640" y2="370" stroke="#334155" stroke-width="2"/>
    <polygon points="60,80 580,80 580,370 60,370" fill="none" stroke="#1e293b" stroke-width="2"/>
    <rect x="115" y="105" width="160" height="265" fill="#131f2b" stroke="#334155" stroke-width="2"/>
    <rect x="135" y="130" width="120" height="90" fill="#1e3144" stroke="#475569" stroke-width="1.5"/>
    <circle cx="255" cy="248" r="6" fill="#94a3b8"/>
    <!-- House number plaque -->
    <rect x="445" y="135" width="90" height="44" rx="6" fill="#0f172a" stroke="${s.accent}" stroke-width="1.5"/>
    <text x="490" y="163" text-anchor="middle" fill="${s.accent}" font-size="20" font-weight="700">#27</text>
    ${
      s.visitor
        ? `
      <!-- Stylized visitor silhouette -->
      <ellipse cx="355" cy="368" rx="68" ry="12" fill="rgba(0,0,0,0.45)"/>
      <circle cx="355" cy="182" r="34" fill="#cbd5e1"/>
      <path d="M292,368 C296,262 320,226 355,226 C390,226 414,262 418,368 Z" fill="#475569"/>
      <rect x="315" y="274" width="80" height="58" rx="6" fill="#b45309" stroke="#f59e0b" stroke-width="2"/>
      <line x1="355" y1="274" x2="355" y2="332" stroke="#fcd34d" stroke-width="2"/>
      <!-- Detection bounding box -->
      <rect x="278" y="136" width="154" height="238" fill="none" stroke="${s.accent}" stroke-width="2" stroke-dasharray="8 5"/>
      <rect x="278" y="114" width="154" height="22" fill="${s.accent}"/>
      <text x="355" y="129" text-anchor="middle" fill="#04151a" font-size="11" font-weight="700">PERSON · 98%</text>
    `
        : `
      <rect x="240" y="348" width="160" height="22" rx="4" fill="#1e293b" stroke="#475569"/>
      <text x="320" y="363" text-anchor="middle" fill="#94a3b8" font-size="11">WELCOME · GUILD #27</text>
    `
    }
    <!-- Camera OSD HUD -->
    <rect x="14" y="14" width="270" height="28" rx="6" fill="rgba(2,6,23,0.78)" stroke="${s.accent}"/>
    <text x="26" y="33" fill="${s.accent}" font-size="13" font-weight="700">${s.title}</text>
    <rect x="422" y="14" width="204" height="28" rx="6" fill="rgba(2,6,23,0.78)" stroke="#334155"/>
    <text x="524" y="33" text-anchor="middle" fill="#cbd5e1" font-size="11">${s.badge}</text>
    <rect x="14" y="438" width="612" height="28" rx="6" fill="rgba(2,6,23,0.78)"/>
    <text x="26" y="457" fill="#94a3b8" font-size="12">ESP32-CAM 640x480 JPEG | ${s.note}</text>
    <text x="614" y="457" text-anchor="end" fill="${s.accent}" font-size="12">CAM-01</text>
  </svg>
  </body></html>`;
}

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});
try {
  const page = await browser.newPage({ viewport: { width: 640, height: 480 } });
  for (const s of scenes) {
    await page.setContent(sceneHtml(s));
    const outPath = path.join(OUT_DIR, s.file);
    await page.screenshot({ path: outPath, type: "jpeg", quality: 86 });
    const size = fs.statSync(outPath).size;
    console.log(`Generated ${outPath} (${size} bytes)`);
  }
} finally {
  await browser.close();
}
