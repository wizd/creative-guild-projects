import { clamp01, type ThrPoint } from './thr.ts';

export type PatternSlug =
  | 'archimedes_spiral'
  | 'golden_mandala'
  | 'lissajous_weave'
  | 'zen_ripples'
  | 'lotus_petals'
  | 'rose_rhodonea'
  | 'fermat_vortex'
  | 'spirograph_epitrochoid'
  | 'star_polygon_twist'
  | 'labyrinth_meander'
  | 'sunburst_rays'
  | 'clear_wipe';

export interface PatternParams {
  turns: number;
  lobes: number;
  amplitude: number;
  innerRho: number;
  outerRho: number;
  twist: number;
  samples: number;
}

export interface PatternDefinition {
  slug: PatternSlug;
  nameEn: string;
  nameZh: string;
  descEn: string;
  descZh: string;
  defaults: PatternParams;
}

const TWO_PI = Math.PI * 2;

function cartesianToUnwrappedThr(pts: Array<[number, number]>): ThrPoint[] {
  const out: ThrPoint[] = [];
  let prevTheta = 0;
  let hasPrev = false;

  for (const [x, y] of pts) {
    const r = clamp01(Math.hypot(x, y));
    let th = r > 1e-6 ? Math.atan2(y, x) : prevTheta;
    if (hasPrev) {
      let d = th - (prevTheta % TWO_PI);
      while (d > Math.PI) d -= TWO_PI;
      while (d < -Math.PI) d += TWO_PI;
      th = prevTheta + d;
    }
    out.push({ theta: th, rho: r });
    prevTheta = th;
    hasPrev = true;
  }
  return out;
}

export const BUILTIN_PATTERNS: PatternDefinition[] = [
  {
    slug: 'archimedes_spiral',
    nameEn: 'Archimedes Spiral',
    nameZh: '阿基米德等距螺旋',
    descEn: 'Constant-pitch meditative spiral expanding smoothly from center to rim.',
    descZh: '经典等距禅意螺旋，自圆心平稳舒展至沙盘外缘。',
    defaults: { turns: 14, lobes: 1, amplitude: 0.0, innerRho: 0.04, outerRho: 0.96, twist: 0.0, samples: 1400 },
  },
  {
    slug: 'golden_mandala',
    nameEn: 'Golden-Angle Mandala',
    nameZh: '黄金角曼陀罗',
    descEn: 'Phyllotaxis-inspired mandala modulated by golden-ratio angular spacing.',
    descZh: '汲取自然叶序黄金角灵感的多层曼陀罗莲纹。',
    defaults: { turns: 16, lobes: 13, amplitude: 0.16, innerRho: 0.08, outerRho: 0.95, twist: 0.618, samples: 2200 },
  },
  {
    slug: 'lissajous_weave',
    nameEn: 'Polar Lissajous Weave',
    nameZh: '极坐标利萨如编织',
    descEn: 'Harmonic Lissajous figures projected cleanly onto continuous polar trajectories.',
    descZh: '谐波利萨如曲线平滑映射为连续极坐标编织轨迹。',
    defaults: { turns: 10, lobes: 5, amplitude: 0.42, innerRho: 0.05, outerRho: 0.94, twist: 0.25, samples: 2000 },
  },
  {
    slug: 'zen_ripples',
    nameEn: 'Zen Ripples',
    nameZh: '禅意涟漪波纹',
    descEn: 'Soft sinusoidal water-drop ripples radiating across concentric sand rings.',
    descZh: '同心水滴涟漪波纹，在暖白侧光下呈现柔和明暗起伏。',
    defaults: { turns: 15, lobes: 6, amplitude: 0.09, innerRho: 0.05, outerRho: 0.96, twist: 0.2, samples: 1800 },
  },
  {
    slug: 'lotus_petals',
    nameEn: '12-Petal Lotus',
    nameZh: '十二瓣莲花纹',
    descEn: 'Signature 12-lobed ZenSand lotus echoing the Phase 1 decorative sand medallion.',
    descZh: '致敬 Phase 1 经典十二瓣沙盘造型的连续莲花轨迹。',
    defaults: { turns: 10, lobes: 12, amplitude: 0.11, innerRho: 0.32, outerRho: 0.95, twist: 0.0, samples: 2000 },
  },
  {
    slug: 'rose_rhodonea',
    nameEn: 'Rhodonea Rose',
    nameZh: '玫瑰曲线',
    descEn: 'Multi-leaf mathematical rhodonea rose rotating gradually with phase twist.',
    descZh: '渐进旋扭的多叶数学玫瑰曲线。',
    defaults: { turns: 12, lobes: 7, amplitude: 0.35, innerRho: 0.08, outerRho: 0.94, twist: 0.3, samples: 1800 },
  },
  {
    slug: 'fermat_vortex',
    nameEn: 'Fermat Vortex',
    nameZh: '费马双臂漩涡',
    descEn: 'Parabolic r = sqrt(theta) dual-arm vortex with dense outer spacing.',
    descZh: '外密内疏的费马抛物线双臂漩涡。',
    defaults: { turns: 16, lobes: 2, amplitude: 0.0, innerRho: 0.03, outerRho: 0.96, twist: 0.0, samples: 1600 },
  },
  {
    slug: 'spirograph_epitrochoid',
    nameEn: 'Epitrochoid Spirograph',
    nameZh: '万花尺外摆线',
    descEn: 'Precision gear-ratio epitrochoid rosette inspired by classic drafting toys.',
    descZh: '经典机械齿轮外摆线万花尺几何花环。',
    defaults: { turns: 11, lobes: 7, amplitude: 0.28, innerRho: 0.1, outerRho: 0.95, twist: 0.15, samples: 2000 },
  },
  {
    slug: 'star_polygon_twist',
    nameEn: 'Twisted Star Polygon',
    nameZh: '旋扭星形多边形',
    descEn: 'Nested regular polygons rotating progressively into a hypnotic geometric tunnel.',
    descZh: '层层嵌套并渐进旋转的星形多边形隧道。',
    defaults: { turns: 14, lobes: 6, amplitude: 0.18, innerRho: 0.1, outerRho: 0.95, twist: 0.45, samples: 1600 },
  },
  {
    slug: 'labyrinth_meander',
    nameEn: 'Polar Labyrinth',
    nameZh: '极坐标回字迷宫',
    descEn: 'Alternating clockwise and counter-clockwise concentric meander arcs.',
    descZh: '正反转交替推进的极坐标回字迷宫纹样。',
    defaults: { turns: 10, lobes: 8, amplitude: 0.08, innerRho: 0.12, outerRho: 0.94, twist: 0.0, samples: 1600 },
  },
  {
    slug: 'sunburst_rays',
    nameEn: 'Sunburst Rays',
    nameZh: '日出放射线',
    descEn: 'Radial sunbeams sweeping cleanly between inner ring and outer sand rim.',
    descZh: '由中心圆环向外缘辐射的日出光芒线条。',
    defaults: { turns: 1, lobes: 24, amplitude: 0.0, innerRho: 0.14, outerRho: 0.95, twist: 0.1, samples: 1200 },
  },
  {
    slug: 'clear_wipe',
    nameEn: 'Sand Bed Clear Wipe',
    nameZh: '全盘清沙抚平',
    descEn: 'Tight overlapping spiral from rim to center that erases previous tracks cleanly.',
    descZh: '高密度由外向内收口螺旋，彻底抚平上一幅沙画准备下一幅。',
    defaults: { turns: 20, lobes: 1, amplitude: 0.0, innerRho: 0.0, outerRho: 0.98, twist: 0.0, samples: 1800 },
  },
];

export function generatePattern(slug: PatternSlug, raw: PatternParams): ThrPoint[] {
  const n = Math.max(64, Math.min(12000, Math.round(raw.samples)));
  const turns = Math.max(1, Math.min(48, raw.turns));
  const lobes = Math.max(1, Math.min(48, raw.lobes));
  const amp = Math.max(0, Math.min(0.48, raw.amplitude));
  const rIn = clamp01(raw.innerRho);
  const rOut = Math.max(rIn + 0.02, clamp01(raw.outerRho));
  const twist = raw.twist;

  const pts: ThrPoint[] = [];

  switch (slug) {
    case 'archimedes_spiral':
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        pts.push({ theta: u * turns * TWO_PI, rho: clamp01(rIn + (rOut - rIn) * u) });
      }
      return pts;

    case 'golden_mandala': {
      const goldenShift = 2.3999632297286533;
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const th = u * turns * TWO_PI;
        const baseR = rIn + (rOut - rIn) * u;
        const mod = amp * Math.sin(lobes * th + twist * goldenShift * u * turns) * Math.sin(Math.PI * u);
        pts.push({ theta: th, rho: clamp01(baseR + mod) });
      }
      return pts;
    }

    case 'lissajous_weave': {
      const fx = Math.max(2, Math.round(lobes));
      const fy = fx + 1;
      const xy: Array<[number, number]> = [];
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const t = u * TWO_PI * Math.max(2, turns * 0.4);
        const env = rIn + (rOut - rIn) * (0.25 + 0.75 * u);
        const phase = twist * Math.PI * u * 4.0;
        xy.push([env * Math.sin(fx * t * 0.25 + phase) * 0.707, env * Math.sin(fy * t * 0.25) * 0.707]);
      }
      return cartesianToUnwrappedThr(xy);
    }

    case 'zen_ripples':
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const th = u * turns * TWO_PI;
        const baseR = rIn + (rOut - rIn) * u;
        const ripple = amp * Math.sin(lobes * th) * Math.cos(TWO_PI * u * 3.0 + twist);
        pts.push({ theta: th, rho: clamp01(baseR + ripple) });
      }
      return pts;

    case 'lotus_petals':
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const th = u * turns * TWO_PI;
        const baseR = rIn + (rOut - rIn) * u;
        const wave = amp * Math.sin(lobes * th + twist * u * TWO_PI);
        pts.push({ theta: th, rho: clamp01(baseR + wave) });
      }
      return pts;

    case 'rose_rhodonea': {
      const k = Math.max(2, Math.round(lobes));
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const th = u * turns * TWO_PI;
        const env = rIn + (rOut - rIn) * (0.35 + 0.65 * u);
        const rose = 0.5 * (1 + Math.cos(k * th + twist * u * TWO_PI));
        pts.push({ theta: th, rho: clamp01(rIn + (env - rIn) * ((1 - amp) + amp * rose)) });
      }
      return pts;
    }

    case 'fermat_vortex': {
      const half = Math.floor(n / 2);
      for (let i = 0; i <= half; i++) {
        const u = i / half;
        pts.push({ theta: u * turns * TWO_PI, rho: clamp01(rIn + (rOut - rIn) * Math.sqrt(u)) });
      }
      const thEnd = turns * TWO_PI;
      for (let i = 1; i <= n - half; i++) {
        const u = i / (n - half);
        pts.push({ theta: thEnd + Math.PI + u * turns * TWO_PI, rho: clamp01(rIn + (rOut - rIn) * Math.sqrt(1 - u)) });
      }
      return pts;
    }

    case 'spirograph_epitrochoid': {
      const R = 0.58;
      const rSmall = R / Math.max(3, Math.round(lobes));
      const d = Math.max(0.08, amp);
      const xy: Array<[number, number]> = [];
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const t = u * turns * TWO_PI;
        const scale = (rOut / (R + rSmall + d)) * (0.35 + 0.65 * u);
        const rot = twist * u * TWO_PI;
        const x0 = (R + rSmall) * Math.cos(t) - d * Math.cos(((R + rSmall) / rSmall) * t);
        const y0 = (R + rSmall) * Math.sin(t) - d * Math.sin(((R + rSmall) / rSmall) * t);
        xy.push([
          scale * (x0 * Math.cos(rot) - y0 * Math.sin(rot)),
          scale * (x0 * Math.sin(rot) + y0 * Math.cos(rot)),
        ]);
      }
      return cartesianToUnwrappedThr(xy);
    }

    case 'star_polygon_twist': {
      const sides = Math.max(3, Math.round(lobes));
      const sector = TWO_PI / sides;
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        const th = u * turns * TWO_PI;
        const localAng = (((th + twist * u * TWO_PI) % sector) + sector) % sector - 0.5 * sector;
        const polyR = Math.cos(0.5 * sector) / Math.max(0.35, Math.cos(localAng));
        const starMod = 1 - amp + amp * polyR;
        pts.push({ theta: th, rho: clamp01((rIn + (rOut - rIn) * u) * Math.min(1.15, starMod)) });
      }
      return pts;
    }

    case 'labyrinth_meander': {
      const rings = Math.max(4, Math.round(turns));
      const ptsPerRing = Math.max(24, Math.floor(n / rings));
      let curTheta = 0;
      for (let ring = 0; ring < rings; ring++) {
        const r0 = rIn + (rOut - rIn) * (ring / rings);
        const r1 = rIn + (rOut - rIn) * ((ring + 1) / rings);
        const dir = ring % 2 === 0 ? 1 : -1;
        const sweep = (TWO_PI - 0.35) * dir;
        for (let j = 0; j < ptsPerRing; j++) {
          pts.push({ theta: curTheta + sweep * (j / ptsPerRing), rho: clamp01(r0) });
        }
        curTheta += sweep;
        for (let j = 1; j <= 4; j++) {
          pts.push({ theta: curTheta, rho: clamp01(r0 + (r1 - r0) * (j / 4)) });
        }
      }
      return pts;
    }

    case 'sunburst_rays': {
      const rays = Math.max(6, Math.round(lobes));
      const ptsPerRay = Math.max(12, Math.floor(n / (rays * 2)));
      for (let ray = 0; ray < rays; ray++) {
        const thA = (ray / rays) * TWO_PI;
        const thB = ((ray + 0.5) / rays) * TWO_PI;
        for (let j = 0; j <= ptsPerRay; j++) {
          const u = j / ptsPerRay;
          pts.push({ theta: thA + twist * 0.25 * u, rho: clamp01(rIn + (rOut - rIn) * u) });
        }
        for (let j = 1; j <= ptsPerRay; j++) {
          const u = j / ptsPerRay;
          pts.push({ theta: thB + twist * 0.25 * (1 - u), rho: clamp01(rOut - (rOut - rIn) * u) });
        }
      }
      return pts;
    }

    case 'clear_wipe':
      for (let i = 0; i <= n; i++) {
        const u = i / n;
        pts.push({ theta: u * turns * TWO_PI, rho: clamp01(rOut * (1 - u)) });
      }
      return pts;
  }
}

export function getPatternDefinition(slug: string): PatternDefinition | undefined {
  return BUILTIN_PATTERNS.find((p) => p.slug === slug);
}
