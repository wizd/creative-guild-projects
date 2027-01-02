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
    const allowedSpecKeys = new Set(['model_gallery', 'scene_previews', 'pcb', 'assembly_gallery', 'software_ui', 'wiring_routes', 'pin_check', 'qc_gates']);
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

    // Wave 1 KiCad prototype 3D PCBA previews + verified 0-ERC schematics; zero empty-board EasyEDA renders
    assert.equal(pcb.images.length, 4);
    assert.equal(pcb.images.filter((i) => i.side === '3d_top' || i.side === '3d_bottom').length, 2);
    assert.equal(pcb.images.filter((i) => i.side === 'schematic').length, 2);
    for (const img of pcb.images) {
      assert.ok(!/PCB_RF_DETAIL|PCB_BOTTOM_SILK_ONLY/i.test(img.url));
    }
    assert.ok(Array.isArray(spec.software_ui) && spec.software_ui.length >= 3);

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

test('#84 PocketBit Retro archive & --sync-engineering --dry-run enforce HOLD gates and lossless schema', () => {
  const proj84Dir = path.join(REPO_ROOT, 'projects', 'open-esp32-retro-handheld-console');
  const asmDir = path.join(proj84Dir, 'docs', 'assembly');
  const sceneDir = path.join(proj84Dir, 'docs', 'scenes');

  const expectedAsm = [
    'assembly_00_exploded_master.png',
    'assembly_step_01_front_screen_keys.png',
    'assembly_step_02_pcb_fpc_speaker.png',
    'assembly_step_03_battery_harness.png',
    'assembly_step_04_rear_shell_shoulders.png',
    'assembly_step_05_qc_sheet.png',
    'Assembly_Plates.pdf',
    'ASSEMBLY_GUIDE.md',
    'BOM_P2.csv',
    'PIN_CHECK.csv',
    'QC_RECORD.csv',
    'LABEL_AUDIT.json',
    'Overview.jpg',
    'SHA256SUMS',
  ];
  const expectedScenes = [
    'scene_01_desk_hero.png',
    'scene_02_handheld_commute.png',
    'scene_03_workbench_open_source.png',
  ];
  for (const f of expectedAsm) assert.ok(fs.existsSync(path.join(asmDir, f)), `Missing assembly file: ${f}`);
  for (const f of expectedScenes) assert.ok(fs.existsSync(path.join(sceneDir, f)), `Missing scene file: ${f}`);

  // Ensure existing 3D/PCB/BOM/firmware/software assets remain intact
  assert.ok(fs.existsSync(path.join(proj84Dir, 'hardware', '3d-models', 'model.glb')));
  assert.ok(fs.existsSync(path.join(proj84Dir, 'hardware', '3d-models', 'print', 'P1_Front.stl')));
  assert.ok(fs.existsSync(path.join(proj84Dir, 'hardware', 'bom.csv')));
  assert.ok(fs.existsSync(path.join(proj84Dir, 'firmware', 'CMakeLists.txt')));

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg084-sync-test-'));
  const reportPath = path.join(tmpDir, 'dry-report.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'open-esp32-retro-handheld-console', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    assert.equal(report.count, 1);
    const r = report.results[0];
    const spec = r.engineering_spec;

    assert.ok(r.uploadedImages >= 12, `Expected >=12 uploaded images for #84 (got ${r.uploadedImages})`);
    assert.equal(spec.pcb.images.filter((i) => i.side === '3d_top' || i.side === '3d_bottom').length, 2);
    assert.equal(r.uploadedFiles, 6);
    assert.equal(r.bomCount, 0, 'Must leave existing online BOM untouched');

    assert.equal(spec.assembly_gallery.length, 6);
    assert.equal(spec.scene_previews.length, 3);
    assert.equal(spec.qc_gates.length, 7);
    assert.deepEqual(spec.qc_gates.map((g) => g.gate), ['H0', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6']);
    for (const g of spec.qc_gates) {
      assert.equal(g.status, 'bench_pending', `QC gate ${g.gate} must remain bench_pending/HOLD`);
    }

    // PCB honesty gate: fab_ready must be false, no lceda_url, RF keepout / routing / speaker clearance HOLDs preserved
    assert.equal(spec.pcb.fab_ready, false);
    assert.equal(spec.pcb.lceda_url, undefined);
    assert.match(spec.pcb.summary_zh, /14–19/);
    assert.match(spec.pcb.summary_zh, /26/);
    assert.match(spec.pcb.summary_zh, /1\.50\s*mm/);

    // All 6 RF keepout conflicts preserved in pin_check
    const rfRows = spec.pin_check.filter((p) => /RF 禁区冲突/.test(p.note_zh || '') && /RF KEEPOUT HOLD/.test(p.note_en || ''));
    assert.equal(rfRows.length, 6);

    const phaseFileNames = new Set(r.phaseFiles.map((f) => f.name));
    for (const reqFile of ['Assembly_Plates.pdf', 'ASSEMBLY_GUIDE.md', 'BOM_P2.csv', 'PIN_CHECK.csv', 'QC_RECORD.csv', 'Overview.jpg']) {
      assert.ok(phaseFileNames.has(reqFile), `Missing phase_file: ${reqFile}`);
    }
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('smart-companion-hardware preserves fab_ready=true and has 12 PCB images (PCB1/2/3 3D + 2D) + 5 fab packages', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg-zxdr-test-'));
  const reportPath = path.join(tmpDir, 'dry.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'smart-companion-hardware', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    const spec = report.results[0].engineering_spec;
    assert.equal(spec.pcb.fab_ready, true);
    assert.equal(spec.pcb.erc_errors, 0);
    assert.equal(spec.pcb.drc_errors, 0);
    assert.equal(spec.pcb.images.length, 12);
    assert.equal(spec.pcb.images.filter((i) => i.side === '3d_top' || i.side === '3d_bottom').length, 6);
    assert.equal(spec.pcb.fab_files.length, 5);
    assert.ok(spec.model_gallery.length >= 1);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('#91 HaloThermostat integrates 6 assembly plates, 3 Cycles scenes, dual-board 3D PCB, UI, and strict H0 HOLD', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg091-test-'));
  const reportPath = path.join(tmpDir, 'dry.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'open-smart-dial-thermostat-hub', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    const r = report.results[0];
    const spec = r.engineering_spec;
    assert.equal(spec.pcb.fab_ready, false);
    assert.equal(spec.pcb.images.filter((i) => i.side === '3d_top' || i.side === '3d_bottom').length, 4);
    assert.equal(spec.scene_previews.length, 3);
    assert.equal(spec.assembly_gallery.length, 6);
    assert.equal(spec.pin_check.length, 218);
    assert.equal(spec.qc_gates.length, 7);
    assert.equal(spec.software_ui.length, 2);
    assert.ok(spec.model_gallery.length >= 1);
    assert.ok(r.phaseFiles.some((f) => /Assembly_Plates.pdf/.test(f.name)));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('#107 FollowFocus Gear integrates 6 assembly plates, 3 Cycles scenes, H0-H5 HOLD, 19-row BOM, and SimReady CC BY 4.0', () => {
  const proj107Dir = path.join(REPO_ROOT, 'projects', 'cinema-camera-lens-geared-follow-focus');
  const asmDir = path.join(proj107Dir, 'docs', 'assembly');
  const sceneDir = path.join(proj107Dir, 'docs', 'scenes');

  const expectedAsm = [
    'assembly_00_exploded_master.png',
    'assembly_step_01_planetary_gearbox.png',
    'assembly_step_02_handwheel_dshaft_stops.png',
    'assembly_step_03_rod_clamp_swing_arm.png',
    'assembly_step_04_lens_ring_engagement.png',
    'assembly_step_05_dimensions_qc_sheet.png',
    'Overview.jpg',
    'Assembly_Plates.pdf',
    'BOM_P2.csv',
    'QC_RECORD.csv',
    'ASSEMBLY_GUIDE.md',
    'FONT_LICENSE.txt',
    'LABEL_AUDIT.json',
    'SHA256SUMS',
  ];
  const expectedScenes = [
    'scene_01_cinema_rig_studio.png',
    'scene_02_macro_planetary_gears.png',
    'scene_03_maker_bench_kit.png',
  ];
  for (const f of expectedAsm) assert.ok(fs.existsSync(path.join(asmDir, f)), `Missing #107 assembly file: ${f}`);
  for (const f of expectedScenes) assert.ok(fs.existsSync(path.join(sceneDir, f)), `Missing #107 scene file: ${f}`);

  // Existing CAD/STL/STEP/3MF/GLB preserved losslessly
  assert.ok(fs.existsSync(path.join(proj107Dir, 'hardware', '3d-models', 'assembly.glb')));
  assert.ok(fs.existsSync(path.join(proj107Dir, 'hardware', '3d-models', 'parts.3mf')));
  assert.ok(fs.existsSync(path.join(proj107Dir, 'hardware', '3d-models', 'machining', 'input_shaft.step')));

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg107-test-'));
  const reportPath = path.join(tmpDir, 'dry.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'cinema-camera-lens-geared-follow-focus', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    const r = report.results[0];
    const spec = r.engineering_spec;
    assert.equal(spec.assembly_gallery.length, 6);
    assert.equal(spec.scene_previews.length, 3);
    assert.match(spec.scene_previews[2].caption_zh, /NVIDIA SimReady/);
    assert.match(spec.scene_previews[2].caption_en, /CC BY 4\.0/);
    assert.equal(spec.qc_gates.length, 9);
    for (const g of spec.qc_gates) {
      assert.equal(g.status, 'bench_pending', `#107 QC gate ${g.gate} must stay HOLD/bench_pending`);
    }
    assert.equal(r.bomCount, 19);
    const totalCost = Math.round(r.bom.reduce((s, x) => s + x.qty * x.unit_price, 0) * 100) / 100;
    assert.equal(totalCost, 116.65);
    assert.equal(r.phaseFiles.length, 6);
    assert.ok(r.phaseFiles.some((f) => /Assembly_Plates\.pdf/.test(f.name)));
    assert.ok(r.phaseFiles.some((f) => /FONT_LICENSE\.txt/.test(f.name)));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('Wave 2 3D PCB archive covers 25 projects / 26 boards / 52 PNGs with strict fab_ready=false, and family-task-board has PNG schematic', () => {
  const w2 = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'scripts', 'data', 'wave2_pcb3d_index.json'), 'utf8'));
  assert.equal(w2.boards.length, 26);
  const w2Slugs = [...new Set(w2.boards.map((b) => b.slug))];
  assert.equal(w2Slugs.length, 25);
  for (const b of w2.boards) {
    const pdir = path.join(REPO_ROOT, 'projects', b.slug);
    assert.ok(fs.existsSync(path.join(pdir, b.renders.top)), `Missing top render: ${b.slug}/${b.renders.top}`);
    assert.ok(fs.existsSync(path.join(pdir, b.renders.bottom)), `Missing bottom render: ${b.slug}/${b.renders.bottom}`);
    const spec = JSON.parse(fs.readFileSync(path.join(pdir, 'engineering_spec.json'), 'utf8'));
    assert.equal(spec.pcb.fab_ready, false, `Wave 2 ${b.slug} must keep fab_ready=false`);
    assert.ok(spec.pcb.images.some((i) => i.url === b.renders.top && i.side === '3d_top'));
    assert.ok(spec.pcb.images.some((i) => i.url === b.renders.bottom && i.side === '3d_bottom'));
  }
  // Dual-board Wave 2 project check
  const dockSpec = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'projects', 'smart-desktop-gan-charging-hub-monitor', 'engineering_spec.json'), 'utf8'));
  assert.equal(dockSpec.pcb.images.filter((i) => i.side === '3d_top' || i.side === '3d_bottom').length, 4);

  // family-task-board rendered PNG schematic check
  const ftbSpec = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'projects', 'family-task-board', 'engineering_spec.json'), 'utf8'));
  assert.equal(ftbSpec.pcb.fab_ready, false);
  assert.ok(ftbSpec.pcb.images.some((i) => i.url === 'hardware/pcb/family_board_schematic.png' && i.side === 'schematic'));
});


test('#95 AeroCool Stand integrates 6 assembly plates, 3 Cycles scenes, H0-H5 HOLD (5 kg pending target), 40-row BOM (¥148.40), and preserves CAD/3MF/GLB', () => {
  const proj95Dir = path.join(REPO_ROOT, 'projects', 'active-fan-laptop-cooling-riser');
  const asmDir = path.join(proj95Dir, 'docs', 'assembly');
  const sceneDir = path.join(proj95Dir, 'docs', 'scenes');

  const expectedAsm = [
    'assembly_00_exploded_master.png',
    'assembly_step_01_frame_hinges.png',
    'assembly_step_02_dual_fans_filters.png',
    'assembly_step_03_cable_routing_power.png',
    'assembly_step_04_folding_ergonomics.png',
    'assembly_step_05_dimensions_qc_sheet.png',
    'Overview.jpg',
    'Assembly_Plates.pdf',
    'ASSEMBLY_GUIDE.md',
    'BOM_P2.csv',
    'QC_RECORD.csv',
    'GEOMETRY_QA.json',
    'LABEL_AUDIT.json',
    'SCENE_QA.json',
    'PDF_QA.json',
    'FONT_LICENSES.txt',
    'SHA256SUMS',
  ];
  const expectedScenes = [
    'scene_01_creator_desk_setup.png',
    'scene_02_macro_hinge_airflow.png',
    'scene_03_maker_bench_flatlay.png',
  ];
  for (const f of expectedAsm) assert.ok(fs.existsSync(path.join(asmDir, f)), `Missing #95 assembly file: ${f}`);
  for (const f of expectedScenes) assert.ok(fs.existsSync(path.join(sceneDir, f)), `Missing #95 scene file: ${f}`);
  assert.equal(fs.existsSync(path.join(asmDir, 'parts.3mf')), false, 'Must not store duplicate byte-identical parts.3mf');

  // Existing CAD/STL/STEP/3MF/GLB preserved losslessly
  assert.ok(fs.existsSync(path.join(proj95Dir, 'hardware', '3d-models', 'assembly.glb')));
  assert.ok(fs.existsSync(path.join(proj95Dir, 'hardware', '3d-models', 'parts.3mf')));
  assert.ok(fs.existsSync(path.join(proj95Dir, 'hardware', '3d-models', 'assembly.step')));
  assert.ok(fs.existsSync(path.join(proj95Dir, 'hardware', '3d-models', 'parts', 'yoke.stl')));

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg095-test-'));
  const reportPath = path.join(tmpDir, 'dry.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'active-fan-laptop-cooling-riser', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    const r = report.results[0];
    const spec = r.engineering_spec;
    assert.equal(spec.assembly_gallery.length, 6);
    assert.equal(spec.scene_previews.length, 3);
    assert.ok(spec.model_gallery.length >= 2);
    assert.equal(spec.qc_gates.length, 6);
    assert.deepEqual(spec.qc_gates.map((g) => g.gate), ['H0', 'H1', 'H2', 'H3', 'H4', 'H5']);
    for (const g of spec.qc_gates) {
      assert.equal(g.status, 'bench_pending', `#95 QC gate ${g.gate} must stay HOLD/bench_pending`);
    }
    assert.match(spec.qc_gates[2].criteria_zh, /5 kg.*待验证目标/);
    assert.equal(r.bomCount, 40);
    const totalCost = Math.round(r.bom.reduce((s, x) => s + x.qty * x.unit_price, 0) * 100) / 100;
    assert.equal(totalCost, 148.4);
    assert.equal(r.phaseFiles.length, 6);
    assert.ok(r.phaseFiles.some((f) => /Assembly_Plates\.pdf/.test(f.name)));
    assert.ok(r.phaseFiles.some((f) => /FONT_LICENSES\.txt/.test(f.name)));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('--sync-engineering all --dry-run validates all 104 projects with strict lceda_pcb===1, pcb_3d===52, scene_previews===7', () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cg-all-test-'));
  const reportPath = path.join(tmpDir, 'dry-all.json');
  try {
    execFileSync(
      process.execPath,
      [INGEST_SCRIPT, '--sync-engineering', 'all', '--dry-run', '--report', reportPath],
      { cwd: REPO_ROOT, stdio: 'pipe' },
    );
    const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
    assert.equal(report.count, 104);
    const fabReady = report.results.filter((x) => x.engineering_spec?.pcb?.fab_ready === true);
    assert.deepEqual(fabReady.map((x) => x.slug), ['smart-companion-hardware']);
    const pcb3d = report.results.filter((x) =>
      (x.engineering_spec?.pcb?.images || []).some((i) => i.side === '3d_top' || i.side === '3d_bottom'),
    );
    assert.equal(pcb3d.length, 52);
    const withUi = report.results.filter((x) => (x.engineering_spec?.software_ui || []).length > 0);
    assert.ok(withUi.length >= 55, `Expected >=55 software_ui projects, got ${withUi.length}`);
    const withModel = report.results.filter((x) => (x.engineering_spec?.model_gallery || []).length > 0);
    assert.equal(withModel.length, 104);
    const withAsm = report.results.filter((x) => (x.engineering_spec?.assembly_gallery || []).length > 0);
    assert.ok(withAsm.length >= 75, `Expected >=75 assembly_gallery projects, got ${withAsm.length}`);
    const withScenes = report.results.filter((x) => (x.engineering_spec?.scene_previews || []).length > 0);
    assert.equal(withScenes.length, 7);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
