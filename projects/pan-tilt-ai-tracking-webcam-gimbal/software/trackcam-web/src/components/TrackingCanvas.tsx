import React, { useEffect, useRef } from "react";
import { GimbalTelemetry, MECHANICAL_LIMITS } from "../core/gimbalEngine";
import { SubjectPose } from "../core/virtualScene";
import { Lang, STRINGS } from "../core/i18n";

interface Props {
  mode: "virtual" | "webcam";
  lang: Lang;
  telemetry: GimbalTelemetry;
  subject: SubjectPose;
  deadzone: number;
  autoTrack: boolean;
  errVec: { x: number; y: number };
  webcamVideoRef: React.RefObject<HTMLVideoElement | null>;
  webcamBox: { x: number; y: number; w: number; h: number; conf: number } | null;
  onManualMove: (worldPan: number, worldTilt: number) => void;
}

export const TrackingCanvas: React.FC<Props> = ({
  mode,
  lang,
  telemetry,
  subject,
  deadzone,
  autoTrack,
  errVec,
  webcamVideoRef,
  webcamBox,
  onManualMove,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const draggingRef = useRef(false);
  const t = STRINGS[lang];

  const handlePointer = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (mode !== "virtual") return;
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1; // -1..1
    const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1); // -1..1 (+up)
    const worldPan = telemetry.pan + nx * (MECHANICAL_LIMITS.fovH / 2);
    const worldTilt = telemetry.tilt + ny * (MECHANICAL_LIMITS.fovV / 2);
    onManualMove(
      Math.max(-120, Math.min(120, worldPan)),
      Math.max(-28, Math.min(45, worldTilt)),
    );
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const W = canvas.width;
    const H = canvas.height;
    const halfFovH = MECHANICAL_LIMITS.fovH / 2;
    const halfFovV = MECHANICAL_LIMITS.fovV / 2;

    const worldToScreen = (wPan: number, wTilt: number) => {
      const sx = W / 2 + ((wPan - telemetry.pan) / halfFovH) * (W / 2);
      const sy = H / 2 - ((wTilt - telemetry.tilt) / halfFovV) * (H / 2);
      return { sx, sy };
    };

    ctx.clearRect(0, 0, W, H);

    const isPrivacy =
      telemetry.state === "PRIVACY_PARKED" ||
      (telemetry.state === "PRIVACY_PARKING" && telemetry.tilt < -62);

    if (mode === "webcam" && webcamVideoRef.current && webcamVideoRef.current.readyState >= 2) {
      ctx.drawImage(webcamVideoRef.current, 0, 0, W, H);
    } else {
      // --- Rich Virtual Studio Background (pans/tilts naturally opposite camera rotation!) ---
      const wallGrad = ctx.createLinearGradient(0, 0, 0, H);
      wallGrad.addColorStop(0, "#10192b");
      wallGrad.addColorStop(0.62, "#172338");
      wallGrad.addColorStop(1, "#0d1524");
      ctx.fillStyle = wallGrad;
      ctx.fillRect(0, 0, W, H);

      // Perspective studio grid lines
      ctx.strokeStyle = "rgba(148, 163, 184, 0.09)";
      ctx.lineWidth = 1;
      for (let deg = -140; deg <= 140; deg += 15) {
        const { sx } = worldToScreen(deg, 0);
        if (sx >= -20 && sx <= W + 20) {
          ctx.beginPath();
          ctx.moveTo(sx, 0);
          ctx.lineTo(sx, H);
          ctx.stroke();
        }
      }
      for (let deg = -60; deg <= 60; deg += 15) {
        const { sy } = worldToScreen(0, deg);
        if (sy >= -20 && sy <= H + 20) {
          ctx.beginPath();
          ctx.moveTo(0, sy);
          ctx.lineTo(W, sy);
          ctx.stroke();
        }
      }

      // Studio Desk Horizon (around tilt = -18..-40 deg)
      const deskTop = worldToScreen(telemetry.pan, -16).sy;
      if (deskTop < H) {
        const deskGrad = ctx.createLinearGradient(0, deskTop, 0, H);
        deskGrad.addColorStop(0, "#1e293b");
        deskGrad.addColorStop(1, "#0f172a");
        ctx.fillStyle = deskGrad;
        ctx.fillRect(0, Math.max(0, deskTop), W, H - Math.max(0, deskTop));
        ctx.strokeStyle = "rgba(234, 122, 54, 0.35)";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(0, deskTop);
        ctx.lineTo(W, deskTop);
        ctx.stroke();

        // PCB & soldering mat landmark on desk at (0 deg, -28 deg)
        const pcbPt = worldToScreen(0, -28);
        ctx.fillStyle = "#12342c";
        ctx.strokeStyle = "#34d399";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(pcbPt.sx - 74, pcbPt.sy - 32, 148, 64, 8);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = "#94f3d1";
        ctx.font = "600 11px monospace";
        ctx.textAlign = "center";
        ctx.fillText("DESK DEMO MAT · Ø54mm PCB", pcbPt.sx, pcbPt.sy + 4);
      }

      // Studio Whiteboard Landmark at (+45 deg, +12 deg)
      const wb = worldToScreen(45, 12);
      if (wb.sx > -220 && wb.sx < W + 220) {
        ctx.fillStyle = "rgba(241, 245, 249, 0.92)";
        ctx.strokeStyle = "#64748b";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.roundRect(wb.sx - 125, wb.sy - 72, 250, 144, 6);
        ctx.fill();
        ctx.stroke();

        // Diagram lines on whiteboard
        ctx.fillStyle = "#0f172a";
        ctx.font = "700 12px monospace";
        ctx.textAlign = "left";
        ctx.fillText("WHITEBOARD (+45°, +12°)", wb.sx - 112, wb.sy - 50);
        ctx.strokeStyle = "#ea7a36";
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(wb.sx - 108, wb.sy + 20);
        ctx.bezierCurveTo(wb.sx - 50, wb.sy + 20, wb.sx - 40, wb.sy - 26, wb.sx + 25, wb.sy - 26);
        ctx.bezierCurveTo(wb.sx + 70, wb.sy - 26, wb.sx + 80, wb.sy + 18, wb.sx + 108, wb.sy + 18);
        ctx.stroke();
        ctx.fillStyle = "#334155";
        ctx.font = "500 10px monospace";
        ctx.fillText("S-Curve 200Hz PID · Jerk Limited", wb.sx - 108, wb.sy + 52);
      }

      // Center Face Backdrop Frame at (0 deg, 0 deg)
      const centerFrame = worldToScreen(0, 6);
      ctx.strokeStyle = "rgba(56, 189, 248, 0.22)";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(centerFrame.sx - 82, centerFrame.sy - 52, 164, 104);

      // --- Animated Virtual Presenter ---
      const p = worldToScreen(subject.worldPanDeg, subject.worldTiltDeg);
      const bob = Math.sin(subject.walkPhase) * 3.5;
      const sc = subject.scale;
      const headY = p.sy + bob;
      const headR = 28 * sc;

      // Shoulders / torso
      ctx.fillStyle = "#24344d";
      ctx.strokeStyle = "#64748b";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.ellipse(p.sx, headY + 72 * sc, 54 * sc, 44 * sc, 0, Math.PI, Math.PI * 2);
      ctx.lineTo(p.sx + 54 * sc, headY + 125 * sc);
      ctx.lineTo(p.sx - 54 * sc, headY + 125 * sc);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Copper lanyard accent
      ctx.strokeStyle = "#ea7a36";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(p.sx - 12 * sc, headY + 34 * sc);
      ctx.lineTo(p.sx, headY + 64 * sc);
      ctx.lineTo(p.sx + 12 * sc, headY + 34 * sc);
      ctx.stroke();

      // Head
      ctx.fillStyle = "#f1c8a5";
      ctx.strokeStyle = "#d99b6c";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.arc(p.sx, headY, headR, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Hair silhouette
      ctx.fillStyle = "#1e293b";
      ctx.beginPath();
      ctx.arc(p.sx, headY - 4 * sc, headR * 1.02, Math.PI * 1.05, Math.PI * 1.95);
      ctx.fill();

      // Eyes & expression
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      ctx.arc(p.sx - 9 * sc, headY - 2 * sc, 2.8 * sc, 0, Math.PI * 2);
      ctx.arc(p.sx + 9 * sc, headY - 2 * sc, 2.8 * sc, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#8a4d32";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(p.sx, headY + 7 * sc, 7 * sc, 0.15 * Math.PI, 0.85 * Math.PI);
      ctx.stroke();

      // Gesture indicator badge if active
      if (subject.gesture !== "none") {
        const gLabel =
          subject.gesture === "palm_track"
            ? "✋ PALM · TRACK"
            : subject.gesture === "peace_whiteboard"
              ? "✌️ PEACE · WHITEBOARD"
              : "✊ FIST · PRIVACY";
        ctx.fillStyle = "rgba(234, 122, 54, 0.92)";
        ctx.beginPath();
        ctx.roundRect(p.sx + 34 * sc, headY - 40 * sc, 134, 24, 6);
        ctx.fill();
        ctx.fillStyle = "#fff";
        ctx.font = "700 10px monospace";
        ctx.textAlign = "left";
        ctx.fillText(gLabel, p.sx + 42 * sc, headY - 24 * sc);
      }

      // AI Face Bounding Box
      if (!isPrivacy) {
        const bx = p.sx - 42 * sc;
        const by = headY - 40 * sc;
        const bw = 84 * sc;
        const bh = 88 * sc;
        ctx.strokeStyle = autoTrack ? "#10b981" : "#38bdf8";
        ctx.lineWidth = 2;
        ctx.strokeRect(bx, by, bw, bh);

        // Corner ticks
        const tk = 12;
        ctx.lineWidth = 3.2;
        const corners = [
          [bx, by, tk, 0, 0, tk],
          [bx + bw, by, -tk, 0, 0, tk],
          [bx, by + bh, tk, 0, 0, -tk],
          [bx + bw, by + bh, -tk, 0, 0, -tk],
        ];
        for (const [cx, cy, dx1, dy1, dx2, dy2] of corners) {
          ctx.beginPath();
          ctx.moveTo(cx + dx1, cy + dy1);
          ctx.lineTo(cx, cy);
          ctx.lineTo(cx + dx2, cy + dy2);
          ctx.stroke();
        }
        ctx.fillStyle = autoTrack ? "#10b981" : "#38bdf8";
        ctx.font = "600 11px monospace";
        ctx.textAlign = "left";
        ctx.fillText(`FACE ${(subject.confidence * 100).toFixed(0)}%`, bx, by - 6);
      }
    }

    // Webcam bounding box overlay
    if (mode === "webcam" && webcamBox && webcamBox.conf > 0.25 && !isPrivacy) {
      ctx.strokeStyle = "#10b981";
      ctx.lineWidth = 2.5;
      ctx.strokeRect(webcamBox.x, webcamBox.y, webcamBox.w, webcamBox.h);
      ctx.fillStyle = "#10b981";
      ctx.font = "600 11px monospace";
      ctx.fillText(`SUBJECT ${(webcamBox.conf * 100).toFixed(0)}%`, webcamBox.x, Math.max(14, webcamBox.y - 6));
    }

    // --- Center Deadzone Reticle & Error Vector ---
    if (!isPrivacy) {
      const dzRx = deadzone * (W / 2);
      const dzRy = deadzone * (H / 2);
      ctx.strokeStyle = "rgba(234, 122, 54, 0.72)";
      ctx.lineWidth = 1.5;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      ctx.ellipse(W / 2, H / 2, Math.max(6, dzRx), Math.max(6, dzRy), 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);

      // Center crosshair
      ctx.strokeStyle = "rgba(248, 250, 252, 0.45)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(W / 2 - 12, H / 2);
      ctx.lineTo(W / 2 + 12, H / 2);
      ctx.moveTo(W / 2, H / 2 - 12);
      ctx.lineTo(W / 2, H / 2 + 12);
      ctx.stroke();

      // Error vector line from center to target
      if (Math.hypot(errVec.x, errVec.y) > 0.01) {
        const tx = W / 2 + errVec.x * (W / 2);
        const ty = H / 2 - errVec.y * (H / 2);
        ctx.strokeStyle = "#f59e0b";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(W / 2, H / 2);
        ctx.lineTo(tx, ty);
        ctx.stroke();
      }
    }

    // --- Physical Privacy Blackout Shutter Overlay (Tilt <= -62° -> -90°) ---
    if (telemetry.state === "PRIVACY_PARKING" || telemetry.state === "PRIVACY_PARKED") {
      const progress = Math.max(0, Math.min(1, (-telemetry.tilt - 20) / 70));
      ctx.fillStyle = `rgba(6, 9, 16, ${0.25 + progress * 0.73})`;
      ctx.fillRect(0, 0, W, H);
      if (progress > 0.6) {
        // Draw opaque matte-black 05_blackout pad silhouette
        ctx.strokeStyle = "#ea7a36";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(W / 2, H / 2 - 14, 64, 0, Math.PI * 2);
        ctx.stroke();

        ctx.fillStyle = "#ea7a36";
        ctx.font = "700 15px monospace";
        ctx.textAlign = "center";
        ctx.fillText("PRIVACY BLACKOUT · -90.0°", W / 2, H / 2 - 18);
        ctx.fillStyle = "#cbd5e1";
        ctx.font = "500 12px monospace";
        ctx.fillText(
          telemetry.tiltEnabled ? "PARKING TO 05_BLACKOUT PAD..." : "TILT COIL ISOLATED (EN=OFF)",
          W / 2,
          H / 2 + 6,
        );
      }
    }

    // --- Top-Left & Bottom Telemetry HUD ---
    ctx.fillStyle = "rgba(11, 17, 32, 0.78)";
    ctx.beginPath();
    ctx.roundRect(12, 12, 232, 30, 6);
    ctx.fill();
    ctx.fillStyle = telemetry.rgbHex;
    ctx.beginPath();
    ctx.arc(26, 27, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#f8fafc";
    ctx.font = "600 11px monospace";
    ctx.textAlign = "left";
    ctx.fillText(
      `${telemetry.state} · P:${telemetry.pan.toFixed(1)}° T:${telemetry.tilt.toFixed(1)}°`,
      38,
      31,
    );

    ctx.fillStyle = "rgba(11, 17, 32, 0.74)";
    ctx.beginPath();
    ctx.roundRect(W - 210, 12, 198, 30, 6);
    ctx.fill();
    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "right";
    ctx.fillText(
      `DZ:${(deadzone * 100).toFixed(1)}% · Δ(${(errVec.x * 100).toFixed(0)}%,${(errVec.y * 100).toFixed(0)}%)`,
      W - 22,
      31,
    );
  }, [mode, telemetry, subject, deadzone, autoTrack, errVec, webcamVideoRef, webcamBox]);

  return (
    <div className="viewport-card">
      <div className="viewport-stage">
        <canvas
          ref={canvasRef}
          width={760}
          height={428}
          className="tracking-canvas"
          data-testid="tracking-canvas"
          onPointerDown={(e) => {
            draggingRef.current = true;
            handlePointer(e);
          }}
          onPointerMove={(e) => {
            if (draggingRef.current) handlePointer(e);
          }}
          onPointerUp={() => {
            draggingRef.current = false;
          }}
          onPointerLeave={() => {
            draggingRef.current = false;
          }}
        />
        <video ref={webcamVideoRef} autoPlay playsInline muted className="hidden-video" />
      </div>
      <div className="viewport-footer">
        <span className="hint-text">{t.dragHint}</span>
        <div className="motor-pills">
          <span className={`pill ${telemetry.panEnabled ? "pill-ok" : "pill-warn"}`}>
            {t.motorPan}: {telemetry.panEnabled ? t.enabled : t.isolated}
          </span>
          <span
            className={`pill ${telemetry.tiltEnabled ? "pill-ok" : "pill-warn"}`}
            data-testid="tilt-motor-status"
          >
            {t.motorTilt}: {telemetry.tiltEnabled ? t.enabled : t.isolated}
          </span>
        </div>
      </div>
      {(telemetry.state === "PRIVACY_PARKING" || telemetry.state === "PRIVACY_PARKED") && (
        <div className="privacy-banner" data-testid="privacy-banner">
          <strong>{t.privacyActiveBanner}</strong>
          <span>{t.privacyLockHint}</span>
        </div>
      )}
    </div>
  );
};
