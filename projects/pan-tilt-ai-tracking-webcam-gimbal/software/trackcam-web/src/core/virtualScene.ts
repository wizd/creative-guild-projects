/**
 * Offline Virtual Studio Presenter choreography + Gesture simulator
 * + lightweight zero-CDN Webcam skin/motion face centroid tracker.
 */

export type DemoScenario = "walk" | "whiteboard" | "desk" | "sway" | "manual";
export type GestureType = "none" | "palm_track" | "peace_whiteboard" | "fist_privacy";

export interface SubjectPose {
  /** Subject world azimuth relative to desk center (deg, -95..+95) */
  worldPanDeg: number;
  /** Subject world elevation relative to desk center (deg, -24..+35) */
  worldTiltDeg: number;
  /** Simulated apparent distance scale (0.8..1.25) */
  scale: number;
  /** Walk phase for subtle animated breathing & shoulder sway */
  walkPhase: number;
  /** Current hand gesture */
  gesture: GestureType;
  /** Detection confidence [0..1] */
  confidence: number;
}

export function evaluateVirtualPresenter(
  scenario: DemoScenario,
  timeSec: number,
  manualPose: { pan: number; tilt: number },
): SubjectPose {
  if (scenario === "manual") {
    return {
      worldPanDeg: manualPose.pan,
      worldTiltDeg: manualPose.tilt,
      scale: 1.0,
      walkPhase: timeSec * 2.2,
      gesture: "none",
      confidence: 0.98,
    };
  }

  if (scenario === "whiteboard") {
    // Presenter steps toward whiteboard (+45 deg) and gestures periodically
    const cycle = timeSec % 12;
    const pan =
      cycle < 3
        ? (cycle / 3) * 44
        : cycle < 8.5
          ? 44 + Math.sin((cycle - 3) * 1.1) * 5
          : 44 * (1 - (cycle - 8.5) / 3.5);
    const tilt = 6 + (pan / 45) * 6 + Math.sin(timeSec * 2.1) * 1.2;
    const gesture: GestureType = cycle > 2.2 && cycle < 3.4 ? "peace_whiteboard" : "none";
    return {
      worldPanDeg: pan,
      worldTiltDeg: tilt,
      scale: 0.95,
      walkPhase: timeSec * 3.1,
      gesture,
      confidence: 0.96,
    };
  }

  if (scenario === "desk") {
    // Presenter leans down to show circuit board on desk (-22 deg tilt)
    const pan = Math.sin(timeSec * 0.45) * 16;
    const tilt = -20 + Math.cos(timeSec * 0.8) * 4;
    return {
      worldPanDeg: pan,
      worldTiltDeg: tilt,
      scale: 1.12,
      walkPhase: timeSec * 1.8,
      gesture: "none",
      confidence: 0.94,
    };
  }

  if (scenario === "sway") {
    // Stress test: brisk studio walk across wide ±78 deg arc
    const pan = Math.sin(timeSec * 0.85) * 78;
    const tilt = 8 * Math.sin(timeSec * 1.45) + 3;
    return {
      worldPanDeg: pan,
      worldTiltDeg: tilt,
      scale: 0.98 + 0.08 * Math.cos(timeSec * 0.85),
      walkPhase: timeSec * 5.0,
      gesture: "none",
      confidence: 0.95,
    };
  }

  // Default "walk": natural presenter pacing with pauses & palm gesture
  const pan =
    Math.sin(timeSec * 0.42) * 48 + Math.sin(timeSec * 0.17) * 16;
  const tilt = 4 + Math.sin(timeSec * 0.65) * 7;
  const gesture: GestureType = Math.floor(timeSec) % 14 === 5 ? "palm_track" : "none";
  return {
    worldPanDeg: pan,
    worldTiltDeg: tilt,
    scale: 1.0 + 0.06 * Math.sin(timeSec * 0.5),
    walkPhase: timeSec * 3.4,
    gesture,
    confidence: 0.97,
  };
}

/**
 * Lightweight zero-dependency webcam skin-tone centroid detector (YCbCr heuristic).
 * Works 100% offline in any browser without downloading external ML weights.
 */
export function detectWebcamSubject(
  ctx: CanvasRenderingContext2D,
  w: number,
  h: number,
): { errX: number; errY: number; box: { x: number; y: number; w: number; h: number }; conf: number } {
  const step = 6;
  const img = ctx.getImageData(0, 0, w, h).data;
  let sumX = 0;
  let sumY = 0;
  let count = 0;
  let minX = w;
  let maxX = 0;
  let minY = h;
  let maxY = 0;

  for (let y = 0; y < h; y += step) {
    for (let x = 0; x < w; x += step) {
      const i = (y * w + x) * 4;
      const r = img[i];
      const g = img[i + 1];
      const b = img[i + 2];
      // Standard YCbCr skin-region band
      const cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b;
      const cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b;
      if (r > 65 && cb >= 77 && cb <= 127 && cr >= 133 && cr <= 173) {
        sumX += x;
        sumY += y;
        count++;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
  }

  if (count < 18) {
    return { errX: 0, errY: 0, box: { x: w * 0.38, y: h * 0.25, w: w * 0.24, h: h * 0.4 }, conf: 0 };
  }

  const cx = sumX / count;
  const cy = sumY / count;
  const errX = (cx - w / 2) / (w / 2);
  const errY = -(cy - h / 2) / (h / 2); // +Y up
  return {
    errX,
    errY,
    box: {
      x: Math.max(0, minX - 10),
      y: Math.max(0, minY - 10),
      w: Math.min(w, maxX - minX + 20),
      h: Math.min(h, maxY - minY + 20),
    },
    conf: Math.min(0.98, 0.55 + count / 350),
  };
}
