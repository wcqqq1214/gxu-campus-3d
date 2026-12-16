import { LIGHTING } from './lighting.ts';
import type { Preset } from './types';

const TAU = 2 * Math.PI;
const clamp = (n: number) => Math.max(0, Math.min(1, n));

// A wraparound field shared by the four times of day. Interpolate each octave
// on a circle so a west-facing camera never sees the panorama's join.
export function cloudField(width: number, height: number) {
  const field = new Float32Array(width * height);
  let seed = 8919;
  for (let cells = 12, weight = 1; cells <= width; cells *= 2, weight *= 0.57) {
    const rows = Math.ceil((height / width) * cells * 1.8) + 1;
    const grid = Float32Array.from({ length: cells * rows }, () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296 - 0.5;
    });
    for (let y = 0; y < height; y++) {
      const v = (y / width) * cells * 1.8;
      const row = Math.floor(v) * cells;
      const t = v % 1;
      const fy = t * t * (3 - 2 * t);
      for (let x = 0; x < width; x++) {
        const u = (x / width) * cells;
        const a = row + Math.floor(u);
        const b = row + ((Math.floor(u) + 1) % cells);
        const s = u % 1;
        const fx = s * s * (3 - 2 * s);
        const top = grid[a] + fx * (grid[b] - grid[a]);
        const bottom =
          grid[a + cells] + fx * (grid[b + cells] - grid[a + cells]);
        field[y * width + x] += weight * (top + fy * (bottom - top));
      }
    }
  }
  return field;
}

export function paintClouds(
  ctx: CanvasRenderingContext2D,
  field: Float32Array,
  preset: Preset,
) {
  const { width, height } = ctx.canvas;
  const image = ctx.getImageData(0, 0, width, height / 2);
  compositeClouds(image.data, width, height, field, preset);
  ctx.putImageData(image, 0, 0);
}

export function compositeClouds(
  data: Uint8ClampedArray,
  width: number,
  height: number,
  field: Float32Array,
  preset: Preset,
) {
  const [sx, sy, sz] = LIGHTING[preset].direction;
  const azimuth = Math.atan2(sz, sx);
  const elevation = Math.atan2(sy, Math.hypot(sx, sz));
  const dusk = preset === 'evening';
  const night = preset === 'night';
  const cloud = night
    ? [90, 105, 131]
    : dusk
      ? [241, 171, 131]
      : [255, 254, 250];
  const glow = dusk ? [245, 141, 88] : [255, 233, 186];
  for (let y = 0; y < height / 2; y++) {
    const angle = Math.PI * (0.5 - (y + 0.5) / height);
    const band = clamp((angle - 0.025) * 8) * clamp((1.46 - angle) * 2);
    const vertical = Math.sin(angle) * Math.sin(elevation);
    const horizontal = Math.cos(angle) * Math.cos(elevation);
    for (let x = 0; x < width; x++) {
      const index = y * width + x;
      const density = field[index];
      const cover =
        band * clamp((density + 0.045) * 2.4) * (night ? 0.28 : 0.87);
      const shade = clamp(density - 0.23) * (dusk ? 115 : 62);
      const d = Math.max(
        0,
        1 -
          vertical -
          horizontal * Math.cos(TAU * ((x + 0.5) / width - 0.5) - azimuth),
      );
      const halo = night
        ? 0
        : (dusk ? 0.32 : 0.26) * Math.exp(-d * 12) + 0.32 * Math.exp(-d * 255);
      const disk = night ? 0 : clamp((0.00012 - d) * 13000) * (1 - cover * 0.6);
      for (let c = 0; c < 3; c++) {
        const base = data[4 * index + c];
        const lit = base + cover * (cloud[c] - shade - base) + halo * glow[c];
        data[4 * index + c] = lit + disk * (255 - lit);
      }
    }
  }
}
