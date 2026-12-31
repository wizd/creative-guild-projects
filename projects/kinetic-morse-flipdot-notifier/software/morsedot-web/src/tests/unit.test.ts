import assert from "node:assert/strict";
import test from "node:test";

import { angleToPulseUs, encodeMorseSteps, encodeMorseString, isInDndWindow, morseUnitMs } from "../shared/morse.js";
import { MorseDotSimulator } from "../shared/simulator.js";

test("Morse encoder matches Phase 1 UP (..- .--.) and ITU rules", () => {
  assert.equal(encodeMorseString("UP"), "..- .--.");
  assert.equal(encodeMorseString("sos"), "... --- ...");
  assert.equal(encodeMorseString("HI 42"), ".... .. / ....- ..---");
  const marks = encodeMorseSteps("UP").filter((s) => s.isMark);
  assert.equal(marks.length, 7);
  assert.equal(morseUnitMs(12), 100);
  assert.equal(angleToPulseUs(0), 550);
  assert.equal(angleToPulseUs(90), 1500);
  assert.equal(angleToPulseUs(180), 2450);
});

test("Night DND schedule handles overnight wrap-around", () => {
  assert.equal(isInDndWindow(true, 22, 0, 8, 0, 23, 30), true);
  assert.equal(isInDndWindow(true, 22, 0, 8, 0, 3, 15), true);
  assert.equal(isInDndWindow(true, 22, 0, 8, 0, 8, 0), false);
  assert.equal(isInDndWindow(true, 22, 0, 8, 0, 14, 0), false);
  assert.equal(isInDndWindow(false, 22, 0, 8, 0, 23, 30), false);
});

test("Simulator enforces stagger limit, progress mapping, webhooks, and DND parking", () => {
  const sim = new MorseDotSimulator();
  sim.setProgress(72, "CI Build");
  for (let i = 0; i < 60; i++) sim.tick(40);
  const st = sim.getStatus();
  assert.equal(st.mode, "progress_bar");
  assert.equal(st.dots.filter((d) => d.lit).length, 5);

  const gh = sim.handleGithubWebhook({ action: "completed", workflow_run: { conclusion: "failure" } });
  assert.equal(gh.ok, true);
  assert.equal(gh.event?.text, "SOS");
  assert.equal(gh.event?.priority, "critical");

  sim.setMode("night_dnd");
  for (let i = 0; i < 100; i++) sim.tick(40);
  const dnd = sim.getStatus();
  assert.equal(dnd.dndActive, true);
  assert.equal(dnd.dots.every((d) => !d.lit && d.angleDeg === 180), true);
  assert.equal(dnd.servoPowerEn, false);
});
