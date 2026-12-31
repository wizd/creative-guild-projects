import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const simPath = path.resolve(__dirname, "../src/data/firmware_sim_night.json");

test("firmware simulation night JSON satisfies privacy and schema invariants", () => {
  const data = JSON.parse(fs.readFileSync(simPath, "utf8"));
  assert.equal(data.privacy.local_only, true);
  assert.equal(data.privacy.cloud_uploads, 0);
  assert.equal(data.privacy.has_camera, false);
  assert.equal(data.radar_model, "HLK-LD2410B");
  assert.equal(data.summary.has_respiration, false, "24GHz LD2410B must not fabricate respiration BPM");
  assert.ok(data.summary.in_bed_minutes >= 400, "Realistic overnight duration expected");
  assert.ok(data.summary.nightlight_triggers >= 1, "Nocturnal bed-exit footlight trigger expected");
  assert.ok(data.summary.toss_count >= 1, "Toss-and-turn detections expected");
  assert.ok(Array.isArray(data.timeline) && data.timeline.length >= 450, "Minute timeline populated");
});

test("breathing phase evaluation math matches 4-7-8 cadence boundaries", () => {
  const evaluate = (i, h, e, elapsed) => {
    const cycle = i + h + e;
    const t = ((elapsed % cycle) + cycle) % cycle;
    if (t < i) return "inhale";
    if (t < i + h) return "hold";
    return "exhale";
  };
  assert.equal(evaluate(4, 7, 8, 0.5), "inhale");
  assert.equal(evaluate(4, 7, 8, 3.9), "inhale");
  assert.equal(evaluate(4, 7, 8, 4.1), "hold");
  assert.equal(evaluate(4, 7, 8, 10.9), "hold");
  assert.equal(evaluate(4, 7, 8, 11.1), "exhale");
  assert.equal(evaluate(4, 7, 8, 18.9), "exhale");
  assert.equal(evaluate(4, 7, 8, 19.2), "inhale");
});
