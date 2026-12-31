import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import { BUILTIN_PATTERNS, generatePattern } from '../src/core/patterns.ts';
import { computeThrStats, parseThr, serializeThr } from '../src/core/thr.ts';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PATTERNS_DIR = path.resolve(__dirname, '..', '..', '..', 'patterns');

test('parseThr handles comments, valid coordinates, clamping, and error detection', () => {
  const sample = '# ZenSand test\n0.0 0.0\n3.1415926 0.5 # mid\n6.2831853 1.4\n';
  const clamped = parseThr(sample, false);
  assert.equal(clamped.ok, true);
  assert.equal(clamped.points.length, 3);
  assert.equal(clamped.points[2].rho, 1.0);
  assert.ok(clamped.stats.totalLengthMm > 50);

  const strict = parseThr(sample, true);
  assert.equal(strict.ok, false);
  assert.equal(strict.errors.length, 1);

  const malformed = parseThr('0.0 0.2\nbad_line\n1.0 NaN\n');
  assert.equal(malformed.ok, false);
  assert.equal(malformed.errors.length, 2);
});

test('all 12 built-in mathematical patterns generate valid continuous .thr data', () => {
  assert.equal(BUILTIN_PATTERNS.length, 12);
  const slugs = new Set<string>();
  for (const def of BUILTIN_PATTERNS) {
    assert.ok(!slugs.has(def.slug), `Duplicate slug ${def.slug}`);
    slugs.add(def.slug);

    const pts = generatePattern(def.slug, def.defaults);
    assert.ok(pts.length >= 100, `${def.slug} has too few points`);
    for (const p of pts) {
      assert.ok(Number.isFinite(p.theta) && Number.isFinite(p.rho));
      assert.ok(p.rho >= 0 && p.rho <= 1, `${def.slug} rho out of [0,1]`);
    }

    const serialized = serializeThr(pts, def.nameEn, def.descEn);
    const roundtrip = parseThr(serialized, true);
    assert.equal(roundtrip.ok, true);
    assert.equal(roundtrip.points.length, pts.length);
    const stats = computeThrStats(roundtrip.points);
    assert.ok(stats.totalLengthMm > 200);
  }
});

test('WebUI .thr parser ingests all 12 C++ firmware-exported patterns cleanly', () => {
  for (const def of BUILTIN_PATTERNS) {
    const thrPath = path.join(PATTERNS_DIR, `${def.slug}.thr`);
    assert.ok(fs.existsSync(thrPath), `Missing C++ exported pattern: ${thrPath}`);
    const content = fs.readFileSync(thrPath, 'utf8');
    const parsed = parseThr(content, true);
    assert.equal(parsed.ok, true, `Failed to parse firmware .thr ${def.slug}`);
    assert.ok(parsed.points.length >= 1000, `${def.slug} point count unexpectedly low`);
  }
});
