#!/usr/bin/env node
/**
 * Unit & Contract Tests for `scripts/mcp-ingest.mjs --sync-engineering`
 * and #65 FindTag BLE (`open-ble-item-tracker-tag`) Rev A EasyEDA Pro archive.
 */
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');
const INGEST_SCRIPT = path.join(REPO_ROOT, 'scripts', 'mcp-ingest.mjs');
const PROJ_65_DIR = path.join(REPO_ROOT, 'projects', 'open-ble-item-tracker-tag');
const EDA_DIR = path.join(PROJ_65_DIR, 'eda_lceda_revA');

const EXPECTED_ARCHIVE_FILES = [
  'VERIFICATION.json',
  'NATIVE_CHECKS.json',
  'LIBRARY_BINDINGS.json',
  'REPORT.md',
  'MECHANICAL.md',
  'NETCHECK.md',
  'SCH_page1.png',
  'SCH_page1.svg',
  'SCH_reading.svg',
  'FindTag_PADS.net',
  'PINMAP.csv',
  'BOARD_BOM.csv',
  'SCH_BOM.csv',
  'EDGE_ONLY.dxf',
  'PCB_Outline.dxf',
  'CAP_CLEARANCE_REVIEW.dxf',
  'OPTIONAL_E73.patch',
];

const FORBIDDEN_ARCHIVE_FILES = [
  'PCB_RF_DETAIL.png',
  'PCB_BOTTOM_SILK_ONLY.png',
];

test('#65 eda_lceda_revA archive contains exact 17 verified files and excludes empty-board renders', () => {
  const actual = fs.readdirSync(EDA_DIR).sort();
  assert.deepEqual(actual, [...EXPECTED_ARCHIVE_FILES].sort());
  for (const forbidden of FORBIDDEN_ARCHIVE_FILES) {
    assert.equal(fs.existsSync(path.join(EDA_DIR, forbidden)), false, `Forbidden file present: ${forbidden}`);
  }
  const ver = JSON.parse(fs.readFileSync(path.join(EDA_DIR, 'VERIFICATION.json'), 'utf8'));
  assert.equal(ver.project, 'CG065_FindTag_BLE_RevA');
  assert.equal(ver.lceda_url, 'https://pro.lceda.cn/editor#id=4a25e2257cf04297a4d3be82571c6914');
  assert.equal(ver.erc_errors, 0);
  assert.equal(ver.drc_errors, 1);
  assert.equal(ver.fab_ready, false);
});

test('#65 --sync-engineering --dry-run preserves existing assets, enforces fab_ready=false, and matches MCP schema', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg065-sync-test-'));
  const reportPath = path.join(tmpDir, 'dry-report.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'open-ble-item-tracker-tag', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    assert.equal(report.count, 1);
    const r = report.results[0];
    const spec = r.engineering_spec;

    // Allowed top-level keys in guild.vcorp.ai update_project.engineering_spec (additionalProperties: false)
    const allowedSpecKeys = new Set(['scene_previews', 'pcb', 'assembly_gallery', 'wiring_routes', 'pin_check', 'qc_gates']);
    for (const k of Object.keys(spec)) {
      assert.ok(allowedSpecKeys.has(k), `Unexpected engineering_spec key: ${k}`);
    }

    // Lossless preservation checks
    assert.equal(spec.scene_previews.length, 3);
    assert.equal(spec.assembly_gallery.length, 5);
    assert.equal(spec.pin_check.length, 15);
    assert.equal(spec.qc_gates.length, 15);
    assert.ok(r.phaseFiles.some((f) => f.phase === 'manufacturing' && f.name === 'Assembly_Plates.pdf'));
    assert.ok(r.phaseFiles.some((f) => f.phase === 'product' && f.name === 'ASSEMBLY_GUIDE.md'));

    // PCB schema & honesty gate checks
    const pcb = spec.pcb;
    assert.ok(pcb, 'pcb section missing');
    const allowedPcbKeys = new Set([
      'eda_tool', 'lceda_url', 'fab_ready', 'revision', 'board_size_mm', 'layers',
      'thickness_mm', 'copper_oz', 'surface_finish', 'erc_errors', 'drc_errors',
      'summary_zh', 'summary_en', 'metrics', 'images', 'fab_files',
    ]);
    for (const k of Object.keys(pcb)) {
      assert.ok(allowedPcbKeys.has(k), `Unexpected pcb key: ${k}`);
    }
    assert.equal(pcb.lceda_url, 'https://pro.lceda.cn/editor#id=4a25e2257cf04297a4d3be82571c6914');
    assert.equal(pcb.erc_errors, 0);
    assert.equal(pcb.drc_errors, 1);
    assert.equal(pcb.fab_ready, false);
    assert.equal(typeof pcb.board_size_mm, 'string');
    assert.ok(!pcb.board_size_mm.includes('[object Object]'));
    assert.ok(pcb.summary_zh.includes('嘉立创 EDA Pro 云端 0-ERC 原理图与立创 BOM 已验真 · PCB 待打板（禁止用旧 Gerber 投产）'));

    // Only verified schematic images; zero empty-board PCB renders
    assert.equal(pcb.images.length, 2);
    for (const img of pcb.images) {
      assert.equal(img.side, 'schematic');
      assert.ok(!/PCB_RF_DETAIL|PCB_BOTTOM_SILK_ONLY/i.test(img.url));
    }

    // Zero legacy Gerber or CPL in fab_files
    assert.equal(pcb.fab_files.length, 4);
    for (const ff of pcb.fab_files) {
      assert.ok(['bom', 'dxf', 'pdf'].includes(ff.kind), `Unexpected fab_files kind while fab_ready=false: ${ff.kind}`);
      assert.ok(!/gerber/i.test(ff.name) && !/gerber/i.test(ff.url));
    }

    // Verified 18-part LCSC BOM totaling 35 pcs and ¥69.84
    assert.equal(r.bomCount, 18);
    const totalQty = r.bom.reduce((s, x) => s + x.qty, 0);
    const totalCost = Math.round(r.bom.reduce((s, x) => s + x.qty * x.unit_price, 0) * 100) / 100;
    assert.equal(totalQty, 35);
    assert.equal(totalCost, 69.84);
    for (const item of r.bom) {
      assert.ok(item.name_zh && item.name_zh.length <= 120);
      assert.ok(item.name_en && item.name_en.length <= 120);
      assert.ok(item.qty > 0);
      assert.ok(item.unit_price > 0, `unit_price missing for ${item.designator}`);
      assert.ok(/^C\d+$/.test(item.lcsc), `Invalid LCSC code: ${item.lcsc}`);
      assert.ok(/^https:\/\/item\.szlcsc\.com\/\d+\.html$/.test(item.lcsc_url), `Invalid LCSC URL: ${item.lcsc_url}`);
    }
    const u1 = r.bom.find((x) => x.lcsc === 'C356849');
    assert.ok(u1, 'C356849 missing from BOM');
    assert.match(u1.name_zh, /在途998/);
    assert.match(u1.name_en, /In transit 998/);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('Regression: #66 and #81 --sync-engineering --dry-run remain green', () => {
  for (const slug of ['usbc-pd-power-meter-tester', 'open-lcd-key-stream-deck']) {
    const out = execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', slug, '--dry-run'],
      { cwd: REPO_ROOT, encoding: 'utf8' },
    );
    assert.match(out, new RegExp(`\\[DRY SYNC OK\\] ${slug}`));
  }
});
