import { LIGHTING } from './lighting.ts';
import type { Preset } from './types';

const TAU = 2 * Math.PI;
const clamp = (n: number) => Math.max(0, Math.min(1, n));

// A wraparound field shared by the four times of day. Interpolate each octave
// on a circle so a west-facing camera never sees the panorama's join.
export function cloudField(width: number, height: number) {
  const field = new Float32Array(width * height);
  const a0 = new Int32Array(width);
  const b0 = new Int32Array(width);
  const fxArr = new Float32Array(width);
  let seed = 8919;
  for (let cells = 12, weight = 1; cells <= width; cells *= 2, weight *= 0.57) {
    const rows = Math.ceil((height / width) * cells * 1.8) + 1;
    const gridLen = cells * rows;
    const grid = new Float32Array(gridLen);
    for (let i = 0; i < gridLen; i++) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      grid[i] = seed / 4294967296 - 0.5;
    }
    for (let x = 0; x < width; x++) {
      const u = (x / width) * cells;
      const iu = Math.floor(u);
      a0[x] = iu;
      b0[x] = (iu + 1) % cells;
      const s = u % 1;
      fxArr[x] = s * s * (3 - 2 * s);
    }
    const yScale = (cells * 1.8) / width;
    for (let y = 0; y < height; y++) {
      const v = y * yScale;
      const row = Math.floor(v) * cells;
      const t = v % 1;
      const fy = t * t * (3 - 2 * t);
      const yOff = y * width;
      for (let x = 0; x < width; x++) {
        const a = row + a0[x];
        const b = row + b0[x];
        const fx = fxArr[x];
        const top = grid[a] + fx * (grid[b] - grid[a]);
        const bottom =
          grid[a + cells] + fx * (grid[b + cells] - grid[a + cells]);
        field[yOff + x] += weight * (top + fy * (bottom - top));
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
  const sinElev = Math.sin(elevation);
  const cosElev = Math.cos(elevation);
  const dusk = preset === 'evening';
  const night = preset === 'night';
  const c0 = night ? 90 : dusk ? 241 : 255;
  const c1 = night ? 105 : dusk ? 171 : 254;
  const c2 = night ? 131 : dusk ? 131 : 250;
  const g0 = dusk ? 245 : 255;
  const g1 = dusk ? 141 : 233;
  const g2 = dusk ? 88 : 186;
  const shadeScale = dusk ? 115 : 62;
  const coverScale = night ? 0.28 : 0.87;
  const haloWeight = dusk ? 0.32 : 0.26;
  const cosAz = new Float32Array(width);
  if (!night) {
    for (let x = 0; x < width; x++) {
      cosAz[x] = Math.cos(TAU * ((x + 0.5) / width - 0.5) - azimuth);
    }
  }
  const halfH = height / 2;
  for (let y = 0; y < halfH; y++) {
    const angle = Math.PI * (0.5 - (y + 0.5) / height);
    const band = clamp((angle - 0.025) * 8) * clamp((1.46 - angle) * 2);
    const vertical = Math.sin(angle) * sinElev;
    const horizontal = Math.cos(angle) * cosElev;
    const rowOff = y * width;
    if (night) {
      for (let x = 0; x < width; x++) {
        const index = rowOff + x;
        const density = field[index];
        const cover = band * clamp((density + 0.045) * 2.4) * coverScale;
        const shade = clamp(density - 0.23) * shadeScale;
        const p = 4 * index;
        data[p] += cover * (c0 - shade - data[p]);
        data[p + 1] += cover * (c1 - shade - data[p + 1]);
        data[p + 2] += cover * (c2 - shade - data[p + 2]);
      }
    } else {
      for (let x = 0; x < width; x++) {
        const index = rowOff + x;
        const density = field[index];
        const cover = band * clamp((density + 0.045) * 2.4) * coverScale;
        const shade = clamp(density - 0.23) * shadeScale;
        const rawD = 1 - vertical - horizontal * cosAz[x];
        const d = rawD > 0 ? rawD : 0;
        const halo =
          haloWeight * Math.exp(-d * 12) + 0.32 * Math.exp(-d * 255);
        const disk = clamp((0.00012 - d) * 13000) * (1 - cover * 0.6);
        const p = 4 * index;
        const b0 = data[p];
        const b1 = data[p + 1];
        const b2 = data[p + 2];
        const l0 = b0 + cover * (c0 - shade - b0) + halo * g0;
        const l1 = b1 + cover * (c1 - shade - b1) + halo * g1;
        const l2 = b2 + cover * (c2 - shade - b2) + halo * g2;
        data[p] = l0 + disk * (255 - l0);
        data[p + 1] = l1 + disk * (255 - l1);
        data[p + 2] = l2 + disk * (255 - l2);
      }
    }
  }
}
