/**
 * Zero-dependency binary glTF 2.0 (.glb) loader & interactive 3D Canvas viewer.
 * Directly loads and renders our generated hardware/enclosure/findtag-enclosure.glb
 * with PBR base colors and directional studio lighting.
 */

interface GlbMeshPart {
  name: string;
  positions: Float32Array;
  normals: Float32Array;
  indices: Uint32Array;
  color: [number, number, number];
}

interface GltfJson {
  meshes: Array<{
    name?: string;
    primitives: Array<{
      attributes: { POSITION: number; NORMAL?: number };
      indices: number;
      material?: number;
    }>;
  }>;
  materials?: Array<{
    pbrMetallicRoughness?: { baseColorFactor?: [number, number, number, number] };
  }>;
  accessors: Array<{ bufferView: number; count: number; componentType: number; type: string }>;
  bufferViews: Array<{ byteOffset?: number; byteLength: number }>;
}

export interface GlbLoadSummary {
  parts: number;
  triangles: number;
}

export function parseGlb(buffer: ArrayBuffer): GlbMeshPart[] {
  const dv = new DataView(buffer);
  const magic = dv.getUint32(0, true);
  const version = dv.getUint32(4, true);
  if (magic !== 0x46546c67 || version !== 2) {
    throw new Error('Invalid GLB 2.0 header');
  }

  let offset = 12;
  let jsonDoc: GltfJson | null = null;
  let binOffset = 0;

  while (offset < buffer.byteLength) {
    const chunkLen = dv.getUint32(offset, true);
    const chunkType = dv.getUint32(offset + 4, true);
    const dataStart = offset + 8;
    if (chunkType === 0x4e4f534a) {
      const text = new TextDecoder().decode(new Uint8Array(buffer, dataStart, chunkLen));
      jsonDoc = JSON.parse(text) as GltfJson;
    } else if (chunkType === 0x004e4942) {
      binOffset = dataStart;
    }
    offset = dataStart + chunkLen;
  }

  if (!jsonDoc || !binOffset) throw new Error('Incomplete GLB chunks');

  const parts: GlbMeshPart[] = [];
  for (const m of jsonDoc.meshes) {
    for (const prim of m.primitives) {
      const posAcc = jsonDoc.accessors[prim.attributes.POSITION];
      const posBv = jsonDoc.bufferViews[posAcc.bufferView];
      const positions = new Float32Array(buffer, binOffset + (posBv.byteOffset ?? 0), posAcc.count * 3);

      let normals = new Float32Array(posAcc.count * 3);
      if (prim.attributes.NORMAL !== undefined) {
        const normAcc = jsonDoc.accessors[prim.attributes.NORMAL];
        const normBv = jsonDoc.bufferViews[normAcc.bufferView];
        normals = new Float32Array(buffer, binOffset + (normBv.byteOffset ?? 0), normAcc.count * 3);
      }

      const idxAcc = jsonDoc.accessors[prim.indices];
      const idxBv = jsonDoc.bufferViews[idxAcc.bufferView];
      const indices =
        idxAcc.componentType === 5125
          ? new Uint32Array(buffer, binOffset + (idxBv.byteOffset ?? 0), idxAcc.count)
          : Uint32Array.from(new Uint16Array(buffer, binOffset + (idxBv.byteOffset ?? 0), idxAcc.count));

      const mat = prim.material !== undefined ? jsonDoc.materials?.[prim.material] : undefined;
      const bcf = mat?.pbrMetallicRoughness?.baseColorFactor ?? [0.85, 0.88, 0.92, 1.0];
      parts.push({
        name: m.name ?? 'Mesh',
        positions,
        normals,
        indices,
        color: [bcf[0], bcf[1], bcf[2]],
      });
    }
  }
  return parts;
}

export class Enclosure3DViewer {
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private parts: GlbMeshPart[] = [];
  private yaw = 0.55;
  private pitch = 0.62;
  private dragging = false;
  private lastX = 0;
  private lastY = 0;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('2D context unavailable');
    this.ctx = ctx;

    canvas.addEventListener('pointerdown', (e) => {
      this.dragging = true;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
    });
    window.addEventListener('pointermove', (e) => {
      if (!this.dragging) return;
      this.yaw += (e.clientX - this.lastX) * 0.012;
      this.pitch = Math.max(-1.2, Math.min(1.4, this.pitch + (e.clientY - this.lastY) * 0.012));
      this.lastX = e.clientX;
      this.lastY = e.clientY;
    });
    window.addEventListener('pointerup', () => {
      this.dragging = false;
    });
  }

  public async loadFromUrl(url: string): Promise<GlbLoadSummary> {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Failed to fetch GLB: ${res.status}`);
    const buf = await res.arrayBuffer();
    this.parts = parseGlb(buf);
    const triangles = this.parts.reduce((acc, p) => acc + p.indices.length / 3, 0);
    this.canvas.dataset.glbLoaded = 'true';
    this.canvas.dataset.glbTriangles = String(triangles);
    return { parts: this.parts.length, triangles };
  }

  public render(autoRotate = true): void {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(240, this.canvas.clientWidth || 320);
    const h = Math.max(190, this.canvas.clientHeight || 220);
    if (this.canvas.width !== Math.round(w * dpr) || this.canvas.height !== Math.round(h * dpr)) {
      this.canvas.width = Math.round(w * dpr);
      this.canvas.height = Math.round(h * dpr);
    }

    if (autoRotate && !this.dragging) {
      this.yaw += 0.009;
    }

    const ctx = this.ctx;
    ctx.save();
    ctx.scale(dpr, dpr);

    // Studio gradient backdrop
    const bg = ctx.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, '#0f172a');
    bg.addColorStop(1, '#1e293b');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    if (this.parts.length === 0) {
      ctx.restore();
      return;
    }

    const cy = Math.cos(this.yaw);
    const sy = Math.sin(this.yaw);
    const cp = Math.cos(this.pitch);
    const sp = Math.sin(this.pitch);

    const scale = Math.min(w, h) * 14.5;
    const ox = w * 0.5;
    const oy = h * 0.52;

    // Collect projected triangles (skip internal PCB in closed view for clean exterior)
    const drawList: Array<{
      z: number;
      x0: number;
      y0: number;
      x1: number;
      y1: number;
      x2: number;
      y2: number;
      fill: string;
    }> = [];

    const light = [0.42, 0.78, 0.46];
    const light2 = [-0.6, 0.35, -0.5];

    for (const part of this.parts) {
      if (part.name === 'FindTag_PCB_34mm') continue;
      const pos = part.positions;
      const idx = part.indices;
      const [cr, cg, cb] = part.color;

      for (let i = 0; i < idx.length; i += 3) {
        const i0 = idx[i] * 3;
        const i1 = idx[i + 1] * 3;
        const i2 = idx[i + 2] * 3;

        const transform = (k: number): [number, number, number] => {
          const x = pos[k];
          const y = pos[k + 1];
          const z = pos[k + 2] + 0.003; // center disc+eyelet slightly
          const rx = x * cy + z * sy;
          const rz = -x * sy + z * cy;
          const ry = y * cp - rz * sp;
          const fz = y * sp + rz * cp;
          return [rx, ry, fz];
        };

        const p0 = transform(i0);
        const p1 = transform(i1);
        const p2 = transform(i2);

        // Face normal in view space for backface culling + flat/smooth studio shading
        const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
        const vx = p2[0] - p0[0], vy = p2[1] - p0[1], vz = p2[2] - p0[2];
        const nx = uy * vz - uz * vy;
        const ny = uz * vx - ux * vz;
        const nz = ux * vy - uy * vx;
        if (nz <= 0) continue; // Back-face cull

        const nlen = Math.hypot(nx, ny, nz) || 1;
        const nnx = nx / nlen, nny = ny / nlen, nnz = nz / nlen;
        const diff1 = Math.max(0, nnx * light[0] + nny * light[1] + nnz * light[2]);
        const diff2 = Math.max(0, nnx * light2[0] + nny * light2[1] + nnz * light2[2]);
        const spec = Math.pow(Math.max(0, nnz * 0.8 + nny * 0.5), 14) * 0.25;
        const shade = Math.min(1.15, 0.28 + diff1 * 0.72 + diff2 * 0.22 + spec);

        const r = Math.min(255, Math.round(cr * 255 * shade));
        const g = Math.min(255, Math.round(cg * 255 * shade));
        const b = Math.min(255, Math.round(cb * 255 * shade));

        const zBias = part.name === 'FindTag_ButtonCap' ? 0.004 : 0;
        drawList.push({
          z: (p0[2] + p1[2] + p2[2]) / 3 + zBias,
          x0: ox + p0[0] * scale,
          y0: oy - p0[1] * scale,
          x1: ox + p1[0] * scale,
          y1: oy - p1[1] * scale,
          x2: ox + p2[0] * scale,
          y2: oy - p2[1] * scale,
          fill: `rgb(${r},${g},${b})`,
        });
      }
    }

    drawList.sort((a, b) => a.z - b.z);
    ctx.lineWidth = 0.75;
    ctx.lineJoin = 'round';
    for (const tri of drawList) {
      ctx.beginPath();
      ctx.moveTo(tri.x0, tri.y0);
      ctx.lineTo(tri.x1, tri.y1);
      ctx.lineTo(tri.x2, tri.y2);
      ctx.closePath();
      ctx.fillStyle = tri.fill;
      ctx.fill();
      ctx.strokeStyle = tri.fill;
      ctx.stroke();
    }

    ctx.restore();
  }
}
