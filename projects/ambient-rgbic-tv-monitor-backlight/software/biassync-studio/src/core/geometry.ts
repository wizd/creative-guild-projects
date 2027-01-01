import type { EdgeLayout, LedNode } from './types.ts';

export const MAX_TOTAL_LEDS = 300;
export const MAX_CHANNEL_LEDS = 150;

export function clampEdgeCount(n: number): number {
  if (!Number.isFinite(n)) return 0;
  return Math.max(0, Math.min(100, Math.round(n)));
}

export function normalizeLayout(layout: EdgeLayout): EdgeLayout {
  let top = clampEdgeCount(layout.top);
  let right = clampEdgeCount(layout.right);
  let bottom = clampEdgeCount(layout.bottom);
  let left = clampEdgeCount(layout.left);

  const total = top + right + bottom + left;
  if (total === 0) {
    return { top: 20, right: 12, bottom: 20, left: 12 };
  }
  if (total > MAX_TOTAL_LEDS) {
    const ratio = MAX_TOTAL_LEDS / total;
    top = Math.floor(top * ratio);
    right = Math.floor(right * ratio);
    bottom = Math.floor(bottom * ratio);
    left = Math.max(0, MAX_TOTAL_LEDS - top - right - bottom);
  }
  return { top, right, bottom, left };
}

/**
 * Generates clockwise perimeter LED positions starting from bottom-left -> left -> top -> right -> bottom,
 * splitting evenly across hardware CH_A and CH_B (matching Phase 1 twin JST-SM output tails).
 */
export function buildPerimeterNodes(rawLayout: EdgeLayout): {
  layout: EdgeLayout;
  nodes: LedNode[];
  chACount: number;
  chBCount: number;
} {
  const layout = normalizeLayout(rawLayout);
  const total = layout.top + layout.right + layout.bottom + layout.left;
  const chACount = Math.min(MAX_CHANNEL_LEDS, Math.ceil(total / 2));
  const chBCount = total - chACount;

  const nodes: LedNode[] = [];
  let idx = 0;

  const pushNode = (
    edge: LedNode['edge'],
    nx: number,
    ny: number,
    dx: number,
    dy: number,
  ) => {
    nodes.push({
      index: idx,
      edge,
      channel: idx < chACount ? 'A' : 'B',
      nx,
      ny,
      dx,
      dy,
    });
    idx++;
  };

  // Left edge: bottom -> top
  for (let i = 0; i < layout.left; i++) {
    const t = (i + 0.5) / layout.left;
    pushNode('left', 0, 1 - t, -1, 0);
  }
  // Top edge: left -> right
  for (let i = 0; i < layout.top; i++) {
    const t = (i + 0.5) / layout.top;
    pushNode('top', t, 0, 0, -1);
  }
  // Right edge: top -> bottom
  for (let i = 0; i < layout.right; i++) {
    const t = (i + 0.5) / layout.right;
    pushNode('right', 1, t, 1, 0);
  }
  // Bottom edge: right -> left
  for (let i = 0; i < layout.bottom; i++) {
    const t = (i + 0.5) / layout.bottom;
    pushNode('bottom', 1 - t, 1, 0, 1);
  }

  return { layout, nodes, chACount, chBCount };
}
