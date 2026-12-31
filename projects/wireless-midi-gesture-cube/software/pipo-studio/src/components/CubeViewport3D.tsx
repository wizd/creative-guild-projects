import React, { useEffect, useRef } from 'react';
import { rotateVec3ByQuat } from '../engine/ahrsSim';
import type { GestureDemoId, SensorState } from '../engine/types';

interface Props {
  sensor: SensorState;
  activeDemo: GestureDemoId;
  onSelectDemo: (demo: GestureDemoId) => void;
  onUpdateManual: (patch: Partial<Pick<SensorState, 'pitchDeg' | 'rollDeg' | 'yawDeg' | 'shake' | 'fsr'>>) => void;
  onResetZero: () => void;
  lang: 'zh' | 'en';
}

interface Face3D {
  pts: Array<[number, number, number]>;
  outwardNormal: [number, number, number];
  baseColor: [number, number, number];
  emissive?: boolean;
}

function buildOctagonPoints(halfSize: number, clip: number, z: number): Array<[number, number, number]> {
  return [
    [-halfSize + clip, halfSize, z],
    [halfSize - clip, halfSize, z],
    [halfSize, halfSize - clip, z],
    [halfSize, -halfSize + clip, z],
    [halfSize - clip, -halfSize, z],
    [-halfSize + clip, -halfSize, z],
    [-halfSize, -halfSize + clip, z],
    [-halfSize, halfSize - clip, z],
  ];
}

function buildExtrudedOctagon(
  halfSize: number,
  clip: number,
  z0: number,
  z1: number,
  color: [number, number, number],
  emissive = false,
  sideColors?: Array<[number, number, number]>,
): Face3D[] {
  const bot = buildOctagonPoints(halfSize, clip, z0);
  const top = buildOctagonPoints(halfSize, clip, z1);
  const faces: Face3D[] = [];
  faces.push({ pts: top, outwardNormal: [0, 0, 1], baseColor: color, emissive });
  faces.push({ pts: [...bot].reverse(), outwardNormal: [0, 0, -1], baseColor: color, emissive });
  for (let i = 0; i < 8; i++) {
    const j = (i + 1) % 8;
    const mx = (bot[i][0] + bot[j][0]) * 0.5;
    const my = (bot[i][1] + bot[j][1]) * 0.5;
    const l = Math.hypot(mx, my) || 1;
    const c = sideColors ? sideColors[i] : color;
    faces.push({
      pts: [bot[i], bot[j], top[j], top[i]],
      outwardNormal: [mx / l, my / l, 0],
      baseColor: c,
      emissive,
    });
  }
  return faces;
}

function dot(a: [number, number, number], b: [number, number, number]): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function normalize(v: [number, number, number]): [number, number, number] {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
}

export const CubeViewport3D: React.FC<Props> = ({
  sensor,
  activeDemo,
  onSelectDemo,
  onUpdateManual,
  onResetZero,
  lang,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const dragRef = useRef<{ active: boolean; x: number; y: number; pitch: number; roll: number; yaw: number }>({
    active: false,
    x: 0,
    y: 0,
    pitch: 0,
    roll: 0,
    yaw: 0,
  });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = canvas.clientWidth || 520;
    const height = canvas.clientHeight || 360;
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
    }
    ctx.save();
    ctx.scale(dpr, dpr);

    // Studio radial backdrop
    const bg = ctx.createRadialGradient(width * 0.5, height * 0.45, 24, width * 0.5, height * 0.5, Math.max(width, height) * 0.72);
    bg.addColorStop(0, '#162338');
    bg.addColorStop(1, '#080d16');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, width, height);

    // Subtle perspective grid ring on floor
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.12)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.ellipse(width * 0.5, height * 0.74, width * 0.34, height * 0.12, 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.ellipse(width * 0.5, height * 0.74, width * 0.21, height * 0.075, 0, 0, Math.PI * 2);
    ctx.stroke();

    // Dynamic LED halo color (cyan at rest -> warm orange/magenta under FSR pressure & shake)
    const fsr = sensor.fsr;
    const shake = sensor.shake;
    const haloBase: [number, number, number] = [
      Math.round(34 + fsr * 215 + shake * 40),
      Math.round(218 - fsr * 110 + shake * 20),
      Math.round(238 - fsr * 195),
    ];
    const clampByte = (v: number) => Math.max(0, Math.min(255, v));
    const ledColor = (boost: number): [number, number, number] => [
      clampByte(Math.round(haloBase[0] * (0.72 + boost * 0.35))),
      clampByte(Math.round(haloBase[1] * (0.72 + boost * 0.35))),
      clampByte(Math.round(haloBase[2] * (0.72 + boost * 0.35))),
    ];
    const rollN = Math.max(-1, Math.min(1, sensor.rollDeg / 60));
    const pitchN = Math.max(-1, Math.min(1, sensor.pitchDeg / 60));
    const cRear = ledColor(Math.max(0, -pitchN));
    const cRight = ledColor(Math.max(0, rollN));
    const cFront = ledColor(Math.max(0, pitchN));
    const cLeft = ledColor(Math.max(0, -rollN));
    const haloSides: Array<[number, number, number]> = [
      cRear, cRear, cRight, cRight, cFront, cFront, cLeft, cLeft,
    ];

    // Exact Phase 1 geometry scaled around Z=0 (total 54x54x24mm -> Z from -12 to +12)
    // Tray: Z -12..-2 | Halo: Z -2..0 | Deck: Z 0..+9.4 | TPU Pad: Z +9.55..+12.0 (depresses up to 1.1mm with FSR!)
    const shellCol: [number, number, number] = [44, 58, 82];
    const padCol: [number, number, number] = [242, 92, 34];
    const padDepress = fsr * 1.1;

    const faces: Face3D[] = [
      ...buildExtrudedOctagon(27, 9, -12, -2, shellCol),
      ...buildExtrudedOctagon(27.2, 9.05, -2, 0.2, haloBase, true, haloSides),
      ...buildExtrudedOctagon(27, 9, 0.2, 9.4, shellCol),
      ...buildExtrudedOctagon(17.5, 5.5, 9.4 - padDepress, 12.0 - padDepress, padCol),
    ];

    // Recessed USB-C port & orange side button on front face (Y = -27, Z = 4.1)
    faces.push({
      pts: [
        [-10.0, -27.2, 1.8],
        [2.8, -27.2, 1.8],
        [2.8, -27.2, 6.4],
        [-10.0, -27.2, 6.4],
      ],
      outwardNormal: [0, -1, 0],
      baseColor: [14, 20, 30],
    });
    faces.push({
      pts: [
        [5.4, -27.3, 2.5],
        [10.2, -27.3, 2.5],
        [10.2, -27.3, 6.5],
        [5.4, -27.3, 6.5],
      ],
      outwardNormal: [0, -1, 0],
      baseColor: [244, 102, 38],
    });

    // Camera view transform: slight isometric pitch (28 deg down) + yaw (-28 deg)
    const camPitch = 0.50;
    const camYaw = -0.48;
    const cp = Math.cos(camPitch), sp = Math.sin(camPitch);
    const cy = Math.cos(camYaw), sy = Math.sin(camYaw);

    const toCamSpace = (v: [number, number, number]): [number, number, number] => {
      const [rx, ry, rz] = rotateVec3ByQuat(v, sensor.quaternion);
      const x1 = rx * cy - ry * sy;
      const y1 = rx * sy + ry * cy;
      const z1 = rz;
      const y2 = y1 * cp - z1 * sp;
      const z2 = y1 * sp + z1 * cp;
      return [x1, y2, z2];
    };

    const project = (pModel: [number, number, number]) => {
      const [cx, cy2, cz] = toCamSpace(pModel);
      // Perspective projection (camera at camY = -165 looking along +Y)
      const depth = 165 + cy2;
      const focal = Math.min(width, height) * 1.18;
      const scale = focal / Math.max(40, depth);
      return {
        sx: width * 0.5 + cx * scale,
        sy: height * 0.48 - cz * scale,
        depth,
      };
    };

    // Ambient halo glow behind cube
    const glowGrad = ctx.createRadialGradient(width * 0.5, height * 0.52, 10, width * 0.5, height * 0.52, 118);
    glowGrad.addColorStop(0, `rgba(${haloBase[0]}, ${haloBase[1]}, ${haloBase[2]}, ${0.22 + fsr * 0.2})`);
    glowGrad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = glowGrad;
    ctx.fillRect(0, 0, width, height);

    const lightDirCam = normalize([0.45, -0.72, 0.78]);

    // Depth-sort & draw front-facing faces using analytical outward normals in camera space
    const rendered = faces
      .map((f) => {
        const proj = f.pts.map(project);
        const avgDepth = proj.reduce((acc, p) => acc + p.depth, 0) / proj.length;
        const nCam = normalize(toCamSpace(f.outwardNormal));
        // Camera is at -Y looking toward +Y, so visible faces have nCam.y < 0
        const facing = -nCam[1];
        return { f, proj, avgDepth, nCam, facing };
      })
      .filter((item) => item.facing > -0.02)
      .sort((a, b) => b.avgDepth - a.avgDepth);

    for (const item of rendered) {
      const { f, proj, nCam } = item;
      const ndotl = Math.max(0, dot(nCam, lightDirCam));
      const diffuse = f.emissive ? 1.0 : 0.34 + 0.66 * ndotl;
      const r = Math.min(255, Math.round(f.baseColor[0] * diffuse));
      const g = Math.min(255, Math.round(f.baseColor[1] * diffuse));
      const b = Math.min(255, Math.round(f.baseColor[2] * diffuse));

      ctx.beginPath();
      ctx.moveTo(proj[0].sx, proj[0].sy);
      for (let i = 1; i < proj.length; i++) {
        ctx.lineTo(proj[i].sx, proj[i].sy);
      }
      ctx.closePath();

      if (f.emissive) {
        ctx.shadowColor = `rgb(${r},${g},${b})`;
        ctx.shadowBlur = 14 + fsr * 10;
      } else {
        ctx.shadowBlur = 0;
      }
      ctx.fillStyle = `rgb(${r},${g},${b})`;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = f.emissive ? `rgba(255,255,255,0.35)` : 'rgba(15,23,42,0.45)';
      ctx.lineWidth = 0.9;
      ctx.stroke();
    }

    // Draw the 7 iconic PipoCube tactile wave grooves on top of orange TPU pad
    const grooveLens = [4.5, 8.5, 13.5, 18.0, 13.5, 8.5, 4.5];
    const grooveZ = 12.1 - padDepress;
    ctx.strokeStyle = 'rgba(124, 34, 8, 0.72)';
    ctx.lineWidth = 2.0;
    ctx.lineCap = 'round';
    for (let i = 0; i < 7; i++) {
      const gx = (i - 3) * 3.1;
      const halfL = grooveLens[i] * 0.5;
      const p0 = project([gx, -halfL, grooveZ]);
      const p1 = project([gx, halfL, grooveZ]);
      ctx.beginPath();
      ctx.moveTo(p0.sx, p0.sy);
      ctx.lineTo(p1.sx, p1.sy);
      ctx.stroke();
    }

    // Draw 3D body-frame XYZ axis arrows
    const origin = project([0, 0, 0]);
    const axes: Array<{ vec: [number, number, number]; col: string; label: string }> = [
      { vec: [40, 0, 0], col: '#f43f5e', label: '+X Roll' },
      { vec: [0, 40, 0], col: '#22c55e', label: '+Y Pitch' },
      { vec: [0, 0, 34], col: '#38bdf8', label: '+Z Yaw' },
    ];
    ctx.font = '600 11px JetBrains Mono, monospace';
    for (const ax of axes) {
      const tip = project(ax.vec);
      ctx.strokeStyle = ax.col;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(origin.sx, origin.sy);
      ctx.lineTo(tip.sx, tip.sy);
      ctx.stroke();
      ctx.fillStyle = ax.col;
      ctx.beginPath();
      ctx.arc(tip.sx, tip.sy, 3.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillText(ax.label, tip.sx + 6, tip.sy + 4);
    }

    ctx.restore();
  }, [sensor]);

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    if (activeDemo !== 'manual') onSelectDemo('manual');
    dragRef.current = {
      active: true,
      x: e.clientX,
      y: e.clientY,
      pitch: sensor.pitchDeg,
      roll: sensor.rollDeg,
      yaw: sensor.yawDeg,
    };
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!dragRef.current.active) return;
    const dx = e.clientX - dragRef.current.x;
    const dy = e.clientY - dragRef.current.y;
    if (e.shiftKey) {
      const yawDeg = Math.max(-180, Math.min(180, dragRef.current.yaw + dx * 0.8));
      onUpdateManual({ yawDeg });
    } else {
      const rollDeg = Math.max(-85, Math.min(85, dragRef.current.roll + dx * 0.55));
      const pitchDeg = Math.max(-85, Math.min(85, dragRef.current.pitch + dy * 0.55));
      onUpdateManual({ rollDeg, pitchDeg });
    }
  };

  const handlePointerUp = () => {
    dragRef.current.active = false;
  };

  const demos: Array<{ id: GestureDemoId; zh: string; en: string }> = [
    { id: 'manual', zh: '手动拖动', en: 'Manual Drag' },
    { id: 'wrist-sweep', zh: '手腕扫频', en: 'Wrist Sweep' },
    { id: 'tilt-vibrato', zh: '倾斜颤音', en: 'Tilt Vibrato' },
    { id: 'shake-arp', zh: '摇晃共鸣', en: 'Shake Arp' },
    { id: 'fsr-swell', zh: '压感呼吸', en: 'FSR Swell' },
  ];

  const q = sensor.quaternion;

  return (
    <section className="panel viewport-panel" aria-label="3D Attitude Viewport">
      <div className="panel-header">
        <div>
          <h2>{lang === 'zh' ? '3D 实时姿态魔方 (200Hz AHRS)' : '3D Real-Time Attitude Cube (200Hz AHRS)'}</h2>
          <p className="subtitle">
            {lang === 'zh'
              ? '拖动魔方控制俯仰/横滚（Shift+拖动偏航），或切换自动演示手势'
              : 'Drag cube for Pitch/Roll (Shift+Drag for Yaw), or launch a live gesture preset'}
          </p>
        </div>
        <button type="button" className="btn btn-ghost" onClick={onResetZero} data-testid="btn-zero-attitude">
          {lang === 'zh' ? '归零校准' : 'Zero Tare'}
        </button>
      </div>

      <div className="canvas-stage">
        <canvas
          ref={canvasRef}
          className="cube-canvas"
          data-testid="cube-3d-canvas"
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
        />
        <div className="quat-hud" data-testid="quat-readout">
          <span>q = [{q.w.toFixed(2)}, {q.x.toFixed(2)}, {q.y.toFixed(2)}, {q.z.toFixed(2)}]</span>
          <span>P {sensor.pitchDeg.toFixed(1)}° · R {sensor.rollDeg.toFixed(1)}° · Y {sensor.yawDeg.toFixed(1)}°</span>
        </div>
      </div>

      <div className="demo-bar" role="group" aria-label="Gesture Demos">
        {demos.map((d) => (
          <button
            key={d.id}
            type="button"
            data-testid={`demo-${d.id}`}
            className={`pill ${activeDemo === d.id ? 'pill-active' : ''}`}
            onClick={() => onSelectDemo(d.id)}
          >
            {lang === 'zh' ? d.zh : d.en}
          </button>
        ))}
      </div>

      <div className="manual-sliders">
        <label className="slider-row">
          <span>Pitch ({sensor.pitchDeg.toFixed(0)}°)</span>
          <input
            type="range"
            min={-85}
            max={85}
            step={1}
            value={Math.round(sensor.pitchDeg)}
            data-testid="slider-pitch"
            onChange={(e) => {
              if (activeDemo !== 'manual') onSelectDemo('manual');
              onUpdateManual({ pitchDeg: Number(e.target.value) });
            }}
          />
        </label>
        <label className="slider-row">
          <span>Roll ({sensor.rollDeg.toFixed(0)}°)</span>
          <input
            type="range"
            min={-85}
            max={85}
            step={1}
            value={Math.round(sensor.rollDeg)}
            data-testid="slider-roll"
            onChange={(e) => {
              if (activeDemo !== 'manual') onSelectDemo('manual');
              onUpdateManual({ rollDeg: Number(e.target.value) });
            }}
          />
        </label>
        <label className="slider-row">
          <span>Yaw ({sensor.yawDeg.toFixed(0)}°)</span>
          <input
            type="range"
            min={-180}
            max={180}
            step={1}
            value={Math.round(sensor.yawDeg)}
            data-testid="slider-yaw"
            onChange={(e) => {
              if (activeDemo !== 'manual') onSelectDemo('manual');
              onUpdateManual({ yawDeg: Number(e.target.value) });
            }}
          />
        </label>
        <label className="slider-row">
          <span>Shake ({Math.round(sensor.shake * 100)}%)</span>
          <input
            type="range"
            min={0}
            max={100}
            step={1}
            value={Math.round(sensor.shake * 100)}
            data-testid="slider-shake"
            onChange={(e) => {
              if (activeDemo !== 'manual') onSelectDemo('manual');
              onUpdateManual({ shake: Number(e.target.value) / 100 });
            }}
          />
        </label>
        <label className="slider-row">
          <span>FSR Pad ({Math.round(sensor.fsr * 100)}%)</span>
          <input
            type="range"
            min={0}
            max={100}
            step={1}
            value={Math.round(sensor.fsr * 100)}
            data-testid="slider-fsr"
            onChange={(e) => {
              if (activeDemo !== 'manual') onSelectDemo('manual');
              onUpdateManual({ fsr: Number(e.target.value) / 100 });
            }}
          />
        </label>
      </div>
    </section>
  );
};
