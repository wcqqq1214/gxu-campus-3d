import crownWidths from '../../data/west-dorm-crown-widths.json' with { type: 'json' };
import stadiumWidths from '../../data/stadium-crown-widths.json' with { type: 'json' };

const crownWidthByPosition = new Map(
  [...crownWidths, ...stadiumWidths].map(([x, y, width]) => [
    `${x},${y}`,
    width,
  ]),
);

export function treeCrownWidthFactor(x: number, y: number): number {
  return crownWidthByPosition.get(`${x},${y}`) ?? 1;
}

/** Stable schematic orientation; matches scripts/vegetation_layout.py.
 * Stored positions have decimetre precision. Order, type and sector do not
 * change the orientation of a surviving tree.
 */
export function treeRotation(x: number, y: number): number {
  const key = `${Math.round(x * 10)},${Math.round(y * 10)}`;
  let value = 2166136261;
  for (let i = 0; i < key.length; i++) {
    value = Math.imul(value ^ key.charCodeAt(i), 16777619) >>> 0;
  }
  return (value / 4294967296) * Math.PI * 2;
}

export interface TreeTerrain {
  bounds: number[];
  cols: number;
  rows: number;
  heights: number[];
}

/** Legacy four-column fallback; current rows carry final terrain triangle heights. */
export function treeGroundHeight(
  terrain: TreeTerrain,
  x: number,
  y: number,
): number {
  const {
    bounds: [x0, y0, x1, y1],
    cols,
    rows,
    heights,
  } = terrain;
  const u = Math.max(
    0,
    Math.min(cols - 1.001, ((x - x0) / (x1 - x0)) * (cols - 1)),
  );
  const v = Math.max(
    0,
    Math.min(rows - 1.001, ((y - y0) / (y1 - y0)) * (rows - 1)),
  );
  const i = Math.floor(u),
    j = Math.floor(v),
    a = u - i,
    b = v - j;
  return (
    (heights[j * cols + i] * (1 - a) + heights[j * cols + i + 1] * a) *
      (1 - b) +
    (heights[(j + 1) * cols + i] * (1 - a) +
      heights[(j + 1) * cols + i + 1] * a) *
      b
  );
}

export function treeElevation(
  row: number[],
  terrain?: TreeTerrain | null,
): number {
  return Number.isFinite(row[4])
    ? row[4]
    : treeGroundHeight(terrain!, row[0], row[1]);
}

/** Stable partition inside each existing template/sector budget. Sourced groups
 * must not vanish merely because preparation appends them after background trees.
 * Counts, transforms and the background's relative order stay unchanged.
 */
export function orderTreeGroup(
  rows: number[][],
  priorityKeys: ReadonlySet<string>,
) {
  if (!priorityKeys.size) return { rows, priorityCount: 0 };
  const priority: number[][] = [],
    background: number[][] = [];
  for (const row of rows) {
    (priorityKeys.has(`${row[0]},${row[1]}`) ? priority : background).push(row);
  }
  return { rows: [...priority, ...background], priorityCount: priority.length };
}

/** Share a sector's density budget across species when a small planting is all priority trees. */
export function treeInstanceCounts(
  groups: { total: number; priority: number }[],
  density: number,
): number[] {
  const counts = groups.map(({ total }) => Math.ceil(total * density));
  let available = groups.reduce(
    (sum, { priority }, i) => sum + Math.max(0, counts[i] - priority),
    0,
  );
  let transferred = 0;
  for (const [i, { priority }] of groups.entries()) {
    const extra = Math.min(available, Math.max(0, priority - counts[i]));
    counts[i] += extra;
    transferred += extra;
    available -= extra;
  }
  for (const [i, { priority }] of groups.entries()) {
    const give = Math.min(transferred, Math.max(0, counts[i] - priority));
    counts[i] -= give;
    transferred -= give;
  }
  return counts;
}

/** Coordinates, not instance order, seed both LOD templates identically. */
export function treeAppearance(x: number, y: number) {
  const seed = treeRotation(x + 173.7, y - 291.3) / (Math.PI * 2);
  const hue = Math.floor(seed * 3);
  const brightness =
    0.92 + (treeRotation(x - 41.2, y + 18.9) / (Math.PI * 2)) * 0.16;
  const palettes = [
    [1.04, 1.0, 0.87],
    [0.9, 0.98, 0.94],
    [1.02, 1.03, 0.94],
  ];
  return {
    // Keep the three entrance trees at their authored widths in both LODs.
    width: treeCrownWidthFactor(x, y) > 1 ? 1 : 0.75 + seed * 0.5,
    height: 0.8 + (treeRotation(x + 19.1, y + 91.4) / (Math.PI * 2)) * 0.4,
    tint: palettes[hue].map((v) => v * brightness) as [number, number, number],
  };
}
