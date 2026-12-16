import type { CrownTuft } from './sprays.ts';
import * as THREE from 'three';

type V = THREE.Vector3;
const point = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const up = point(0, 1, 0);
const color = (hex: string) => new THREE.Color(hex);
const tau = Math.PI * 2;

function generator(seed: number) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}

// One indexed, vertex-coloured template per species and LOD. Also consumed
// by the editable Blender scene, so coordinates and branch angles match.
export class GardenMesh {
  tufts: CrownTuft[] = [];
  xyz: number[] = [];
  rgb: number[] = [];
  indices: number[] = [];

  vertex(p: V, c: THREE.Color, light = 1) {
    this.xyz.push(p.x, p.y, p.z);
    this.rgb.push(c.r * light, c.g * light, c.b * light);
    return this.xyz.length / 3 - 1;
  }

  stem(a: V, b: V, base: number, tip: number, tint: THREE.Color, sides = 6) {
    const axis = b.clone().sub(a).normalize();
    const u = point(0, 0, 0)
      .crossVectors(axis, Math.abs(axis.y) > 0.96 ? point(1, 0, 0) : up)
      .normalize();
    const v = point(0, 0, 0).crossVectors(axis, u);
    const start = this.xyz.length / 3;
    for (let i = 0; i < sides; i++) {
      const angle = (tau * i) / sides;
      const dir = u
        .clone()
        .multiplyScalar(Math.cos(angle))
        .addScaledVector(v, Math.sin(angle));
      this.vertex(a.clone().addScaledVector(dir, base), tint, 0.86);
      this.vertex(b.clone().addScaledVector(dir, tip), tint);
      const j = start + 2 * i,
        k = start + 2 * ((i + 1) % sides);
      this.indices.push(j, k, j + 1, j + 1, k, k + 1);
    }
  }

  // Staggered, ragged tiers instead of smooth spheres. The crown read
  // from below is darker and sparser than its sunlit upper surface.
  tuft(
    center: V,
    radius: V,
    tint: THREE.Color,
    random: () => number,
    sides: number,
    rings: number,
  ) {
    this.tufts.push({ center, radius, tint });
    let previous = this.vertex(
      center.clone().addScaledVector(up, -radius.y * 0.8),
      tint,
      0.36,
    );
    const phase = random() * tau;
    for (let row = 0; row < rings; row++) {
      const start = this.xyz.length / 3;
      const theta = Math.PI * ((row + 1) / (rings + 1) - 0.5);
      for (let i = 0; i < sides; i++) {
        const a = phase + (tau * (i + (row % 2) * 0.5)) / sides;
        const r = (0.77 + 0.4 * random()) * Math.cos(theta);
        const y = Math.sin(theta) + 0.32 * (random() - 0.5);
        this.vertex(
          point(
            center.x + Math.cos(a) * radius.x * r,
            center.y + radius.y * y,
            center.z + Math.sin(a) * radius.z * r,
          ),
          tint,
          (0.91 + 0.43 * y) * (0.74 + 0.5 * random()),
        );
        const j = (i + 1) % sides;
        if (row === 0) this.indices.push(previous, start + i, start + j);
        else
          this.indices.push(
            previous + i,
            start + i,
            previous + j,
            previous + j,
            start + i,
            start + j,
          );
      }
      previous = start;
    }
    const peak = this.vertex(
      center.clone().addScaledVector(up, radius.y),
      tint,
      1.48,
    );
    for (let i = 0; i < sides; i++)
      this.indices.push(previous + i, peak, previous + ((i + 1) % sides));
  }

  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.xyz, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.rgb, 3));
    g.setIndex(this.indices);
    g.computeVertexNormals();
    g.computeBoundingSphere();
    g.userData.tufts = this.tufts;
    return g;
  }
}

function fronds(mesh: GardenMesh, near: boolean) {
  // A ring of mature, drooping fronds surrounds the upright young leaves.
  // The two LODs share the centreline so the crown stays put when switching.
  const tint = ['#466536', '#538040', '#739043', '#91a951'].map(color);
  const base = point(0.03, 6.66, 0.04);
  mesh.stem(
    point(0.028, 6.05, 0.036),
    base,
    0.116,
    0.165,
    color('#817b49'),
    near ? 9 : 5,
  );
  for (let k = 0; k < 17; k++) {
    const a = k * 2.4,
      phase = k / 17;
    const radial = point(Math.cos(a), 0, Math.sin(a)),
      tangent = point(-radial.z, 0, radial.x);
    const span = 2.14 - 1.53 * phase ** 2;
    const leaf = tint[Math.min(3, Math.floor(phase * 3) + (k % 2))];
    const curve = (t: number) =>
      base
        .clone()
        .addScaledVector(radial, span * t)
        .addScaledVector(
          up,
          (1.15 + phase * 1.38) * Math.sin(t * 1.96) -
            (2.3 - 1.92 * phase) * t * t,
        );
    const width = (t: number) =>
      (0.47 - 0.21 * phase) * Math.sin(0.18 + t * 2.91);
    const wing = (p: V, side: number, w: number, droop: number) =>
      p
        .clone()
        .addScaledVector(tangent, side * w)
        .addScaledVector(radial, w * 0.67)
        .addScaledVector(up, -w * droop);
    if (!near) {
      for (let j = 0; j < 4; j++) {
        const t = j / 4,
          u = t + 0.25;
        for (const side of [-1, 1]) {
          const i = mesh.vertex(curve(t), leaf, 0.91);
          mesh.vertex(curve(u), leaf);
          mesh.vertex(wing(curve(t), side, width(t), 0.76), leaf, 0.78);
          mesh.vertex(wing(curve(u), side, width(u), 0.84), leaf, 1.12);
          mesh.indices.push(i, i + 1, i + 2, i + 1, i + 3, i + 2);
        }
      }
      continue;
    }
    // Each pair of pointed, curved leaflets grows directly from a six-part
    // rachis. Interpolate on its actual chord, including the last segment.
    const rng = generator(563 + k);
    for (let j = 0; j < 6; j++) {
      const p = curve(j / 6),
        q = curve((j + 1) / 6);
      mesh.stem(p, q, 0.035 - 0.005 * j, 0.03 - 0.005 * j, leaf, 3);
      for (const u of [0, 1 / 3, 2 / 3]) {
        const t = (j + u + 1 / 6) / 6;
        for (const side of [-1, 1]) {
          const w = width(t) * (0.84 + 0.29 * rng());
          const drop = 0.61 + 0.64 * rng() - 0.4 * phase;
          const shoulder = (v: number) =>
            wing(p.clone().lerp(q, u + v), side, w * 0.55, drop * 0.69);
          const root = p.clone().lerp(q, u + 0.132);
          const i = mesh.vertex(p.clone().lerp(q, u), leaf, 0.69);
          mesh.vertex(p.clone().lerp(q, u + 0.307), leaf, 0.92);
          mesh.vertex(shoulder(0.036), leaf, 0.81);
          mesh.vertex(shoulder(0.239), leaf, 1.08);
          mesh.vertex(wing(root, side, w, drop), leaf, 0.89 + rng() * 0.23);
          mesh.indices.push(
            i,
            i + 1,
            i + 3,
            i,
            i + 3,
            i + 2,
            i + 2,
            i + 3,
            i + 4,
          );
        }
      }
    }
  }
}

/** A single continuous canopy for trees only a few pixels across. Preserve
 * the same base, irregular outline, crown clearance and tint at a distance. */
export function distantCrown(upright: boolean) {
  const mesh = new GardenMesh();
  const span = upright ? 2.525 : 3.57;
  const rng = generator(upright ? 9207 : 9208);
  const shade = color('#497446'),
    sun = color('#749740');
  mesh.stem(
    point(0, -0.125, 0),
    point(0, 4.3, 0),
    0.19,
    0.14,
    color('#705d49'),
    3,
  );
  let previous = mesh.vertex(point(0, 2.84, 0), shade, 0.41);
  const sides = 7;
  for (const [j, [y, r]] of [
    [3.77, 0.82],
    [5.6, 1],
    [7.48, 0.71],
  ].entries()) {
    const start = mesh.xyz.length / 3;
    for (let i = 0; i < sides; i++) {
      const a = (tau * (i + j * 0.33)) / sides;
      const radius = span * r * (1 - 0.175 * rng());
      const tint = shade.clone().lerp(sun, rng() * 0.73);
      mesh.vertex(
        point(
          radius * Math.cos(a),
          y + 0.75 * (rng() - 0.5),
          radius * Math.sin(a),
        ),
        tint,
        0.6 + 0.27 * j,
      );
      const k = (i + 1) % sides;
      if (!j) mesh.indices.push(previous, start + i, start + k);
      else
        mesh.indices.push(
          previous + i,
          start + i,
          previous + k,
          previous + k,
          start + i,
          start + k,
        );
    }
    previous = start;
  }
  const peak = mesh.vertex(point(0.11, 9, -0.32), sun, 1.28);
  for (let i = 0; i < sides; i++)
    mesh.indices.push(previous + i, peak, previous + ((i + 1) % sides));
  return mesh.geometry();
}

/** Height and maximum radial extent use the same metres as scripts/streetscape.py. */
export function streetTree(kind: number, near: boolean) {
  const m = new GardenMesh(),
    rng = generator(9081 + kind);
  const detailRandom = generator(5356 + kind);
  const palm = kind === 2,
    broad = kind === 0,
    sides = near ? 9 : 5;
  const bark = color(palm ? '#82745f' : '#675441');
  const root = point(0, -0.125, 0),
    white = point(0, 1.12, 0),
    fork = point(0.03, palm ? 6.69 : 2.86, 0.04);
  m.stem(
    root,
    white,
    palm ? 0.186 : 0.24,
    palm ? 0.146 : 0.186,
    color('#e5e3d4'),
    sides,
  );
  m.stem(white, fork, palm ? 0.146 : 0.186, palm ? 0.11 : 0.143, bark, sides);
  if (palm) {
    if (near)
      for (let y = 1.36; y < 6.2; y += 0.29) {
        const r = 0.16 - 0.007 * y;
        m.stem(
          point((0.03 * y) / 6.69, y, (0.04 * y) / 6.69),
          point((0.03 * y) / 6.69, y + 0.037, (0.04 * y) / 6.69),
          r,
          r,
          color('#a49b81'),
          7,
        );
      }
    fronds(m, near);
  } else {
    const leaf = [
      '#507e3c',
      '#497846',
      '#659342',
      '#477343',
      '#6c933c',
      '#577f35',
    ].map(color);
    const span = broad ? 1 : 0.703;
    m.stem(fork, point(-0.23, 6.8, -0.2), 0.143, 0.052, bark, sides);
    for (let i = 0; i < 11; i++) {
      const a = i * 2.4 + rng() * 0.42,
        high = i / 11;
      const outward = point(Math.cos(a), 0, Math.sin(a));
      const reach = span * (1.85 + rng() * 0.46) * (1 - high * 0.63);
      const start = point(0.02, 2.28 + 2.88 * high, 0);
      const joint = outward
        .clone()
        .multiplyScalar(reach * 0.56)
        .addScaledVector(up, 3.46 + high * 2.72);
      const tip = outward
        .clone()
        .multiplyScalar(reach)
        .addScaledVector(up, 4.21 + high * 3.67 + rng() * 0.45);
      const tint = leaf[i % leaf.length];
      if (near) {
        m.stem(start, joint, 0.091, 0.066, bark, 5);
        m.stem(joint, tip, 0.066, 0.024, bark, 4);
        for (const side of [-1, 1]) {
          const spray = tip
            .clone()
            .add(
              point(
                -outward.z * 0.8 * side * span,
                -0.36 + detailRandom() * 0.85,
                outward.x * 0.8 * side * span,
              ),
            );
          m.stem(joint, spray, 0.038, 0.012, bark, 3);
          m.tuft(
            spray,
            point(1.01 * span, 0.95, 1.06 * span),
            leaf[(i + side + 6) % 6],
            detailRandom,
            6,
            2,
          );
        }
      }
      m.tuft(
        tip,
        point(1.68 * span, 1.42, 1.68 * span),
        tint,
        detailRandom,
        near ? 9 : 5,
        near ? 4 : 2,
      );
    }
  }
  const limit = [0.398, 0.281, 0.25][kind] * 9;
  for (let i = 0; i < m.xyz.length; i += 3) {
    const ratio = limit / Math.hypot(m.xyz[i], m.xyz[i + 2]);
    if (ratio < 1) {
      m.xyz[i] *= ratio;
      m.xyz[i + 2] *= ratio;
    }
    m.xyz[i + 1] = Math.min(m.xyz[i + 1], 9);
  }
  return m.geometry();
}

export function flowerBed(flowering: boolean, near: boolean) {
  const m = new GardenMesh(),
    rng = generator(flowering ? 125 : 128);
  const foliage = (
    flowering
      ? ['#537438', '#4b652e', '#6b813c']
      : ['#54752f', '#7d963e', '#617f36']
  ).map(color);
  const flowers = ['#bc225d', '#ed447e', '#f16a94', '#b62c63'].map(color);
  const count = near ? 7 : 4;
  for (let j = 0; j < count; j++) {
    const x = ((j + 0.5) * 3.15) / count - 1.575;
    const y = 0.26 + rng() * 0.1;
    m.tuft(
      point(x, y, 0.11 * (rng() - 0.5)),
      point(near ? 0.52 : 0.77, 0.59, 0.64),
      foliage[j % 3],
      rng,
      near ? 7 : 5,
      near ? 3 : 2,
    );
    if (flowering)
      for (let i = 0; i < (near ? 5 : 1); i++) {
        const r = near ? 0.13 : 0.235;
        m.tuft(
          point(
            x + (rng() - 0.5) * 0.5,
            y + 0.37 + rng() * 0.21,
            (rng() - 0.5) * 0.74,
          ),
          point(r * 1.24, r, r),
          flowers[(i + j) % 4],
          rng,
          5,
          2,
        );
      }
  }
  return m.geometry();
}

export const lampHead = [1.08, 5.86, 0] as const;

export function lampPost(banners = false) {
  const m = new GardenMesh();
  const metal = color(banners ? '#e9e6d9' : '#4c575c'),
    edge = color(banners ? '#bcc0bc' : '#899395');
  const column = (y: number, h: number, r: number, r2 = r, tint = metal) =>
    m.stem(point(0, y, 0), point(0, y + h, 0), r, r2, tint, 8);
  column(-0.16, 0.31, 0.19, 0.19);
  column(0.15, 0.49, 0.137, 0.111);
  column(0.64, 0.06, 0.135, 0.132, edge);
  column(0.7, 4.86, 0.085, 0.056);
  if (banners) {
    // Paired fabric panels visible on the Chongwen Road photographs. Use
    // an original leaf motif, without reproducing historic event text.
    const gold = color('#ffdf98');
    for (const level of [2.32, 4.29])
      m.stem(point(-0.82, level, 0), point(0.82, level, 0), 0.026, 0.026, edge);
    for (const side of [-1, 1]) {
      const cloth = color(side === 1 ? '#675090' : '#bb3949');
      const at = (u: number, v: number, d = 0) =>
        point(
          side * (0.152 + u * 0.615),
          2.33 + v * 1.95,
          -0.042 * Math.sin(Math.PI * u) * Math.sin(Math.PI * v) - d,
        );
      for (let j = 0; j < 8; j++)
        for (let i = 0; i < 4; i++) {
          const u = i / 4,
            v = j / 8;
          const k = m.vertex(at(u, v), cloth, 0.78 + 0.24 * v);
          m.vertex(at(u + 0.25, v), cloth, 0.8 + 0.23 * v);
          m.vertex(at(u + 0.25, v + 0.125), cloth, 0.82 + 0.22 * v);
          m.vertex(at(u, v + 0.125), cloth, 0.81 + 0.23 * v);
          if (side > 0) m.indices.push(k, k + 3, k + 1, k + 1, k + 3, k + 2);
          else m.indices.push(k, k + 1, k + 3, k + 1, k + 2, k + 3);
        }
      for (const outward of [-1, 1]) {
        for (let j = 0; j < 7; j++) {
          const step = j / 7;
          const curve = (v: number) =>
            at(0.53 + 0.11 * Math.sin(v * 7), 0.12 + 0.75 * v, 0.012 * outward);
          m.stem(curve(step), curve(step + 1 / 7), 0.008, 0.008, gold, 4);
          if (j < 1) continue;
          const dx = j % 2 ? 1 : -1;
          const start = curve(step);
          const mid = start.clone().add(point(0.107 * dx, 0.064, 0));
          const end = start.clone().add(point(0.169 * dx, 0.18, 0));
          m.stem(start, mid, 0.004, 0.036, gold, 5);
          m.stem(mid, end, 0.036, 0.002, gold, 5);
        }
      }
    }
    let prev = point(0, 5.11, 0);
    for (let j = 1; j <= 8; j++) {
      const t = (j * Math.PI) / 8;
      const next = point(
        -0.37 * Math.sin(t),
        5.11 + 0.35 * (1 - Math.cos(t)),
        0,
      );
      m.stem(prev, next, 0.031, 0.031, metal);
      prev = next;
    }
    column(5.54, 0.59, 0.042, 0.035);
  }
  m.stem(point(0, 5.52, 0), point(0.46, 5.85, 0), 0.061, 0.048, metal);
  m.stem(point(0.46, 5.85, 0), point(1, 5.93, 0), 0.048, 0.045, metal);
  m.tuft(
    point(1.08, 5.95, 0),
    point(0.41, 0.083, 0.171),
    edge,
    generator(4),
    8,
    3,
  );
  const bulbStart = m.indices.length / 3;
  m.tuft(
    point(...lampHead),
    point(0.31, 0.072, 0.142),
    color('#f4f0d9'),
    generator(96),
    8,
    3,
  );
  const geometry = m.geometry();
  geometry.userData.bulbs = [[bulbStart, m.indices.length / 3]];
  return geometry;
}

// Five-light standards at South Gate and Teaching 10. Glass and
// brackets are part of the model even when the night sprites are off.
export const gateHeads = [
  [0, 6.41, 0],
  [-0.81, 5.64, 0],
  [0.81, 5.64, 0],
  [0, 5.64, -0.81],
  [0, 5.64, 0.81],
] as const;

export function gateStandard() {
  const m = new GardenMesh();
  const bulbs: number[][] = [];
  const iron = color('#49565f'),
    band = color('#9ba4a0'),
    light = color('#f4edda');
  const stem = (h1: number, h2: number, r: number, t: number, c: THREE.Color) =>
    m.stem(point(0, h1, 0), point(0, h2, 0), r, t, c, 12);
  stem(-0.22, 0.21, 0.36, 0.36, iron);
  stem(0.21, 0.32, 0.36, 0.217, band);
  stem(0.32, 1.06, 0.217, 0.158, iron);
  stem(1.06, 1.17, 0.157, 0.118, band);
  stem(1.16, 6.14, 0.123, 0.075, iron);
  for (const h of [4.57, 4.82, 5.87]) stem(h, h + 0.09, 0.171, 0.155, band);
  for (const [x, y, z] of gateHeads) {
    if (x || z) {
      let prev = point(0, 4.67, 0);
      for (let j = 1; j <= 6; j++) {
        const a = (j * Math.PI) / 12;
        const next = point(
          x * Math.sin(a),
          4.67 + 0.69 * (1 - Math.cos(a)),
          z * Math.sin(a),
        );
        m.stem(prev, next, 0.053, 0.055, iron, 8);
        prev = next;
      }
      m.stem(point(x, 5.11, z), point(x, 4.87, z), 0.04, 0.01, iron);
    }
    m.stem(
      point(x, y - 0.34, z),
      point(x, y - 0.203, z),
      0.054,
      0.141,
      iron,
      10,
    );
    m.stem(
      point(x, y - 0.203, z),
      point(x, y - 0.148, z),
      0.141,
      0.149,
      band,
      10,
    );
    const globe = new THREE.SphereGeometry(x || z ? 0.182 : 0.227, 12, 9);
    globe.scale(1, 1.29, 1);
    const pos = globe.getAttribute('position'),
      start = m.xyz.length / 3;
    for (let i = 0; i < pos.count; i++) {
      m.vertex(point(pos.getX(i) + x, pos.getY(i) + y, pos.getZ(i) + z), light);
    }
    const bulbStart = m.indices.length / 3;
    for (const i of globe.index!.array) m.indices.push(i + start);
    bulbs.push([bulbStart, m.indices.length / 3]);
    globe.dispose();
  }
  const geometry = m.geometry();
  geometry.userData.bulbs = bulbs;
  return geometry;
}

// Inset green grate with a clear root aperture, or a cast iron rain inlet.
// Positions, tangent angles and both slopes come from the decoded footway.
export function vergeGrate(pit: boolean) {
  const m = new GardenMesh();
  const iron = color(pit ? '#517b6e' : '#6f726b'),
    edge = color(pit ? '#759587' : '#89897e');
  const base = color(pit ? '#584c3a' : '#282f31');
  function plate(
    x: number,
    z: number,
    dx: number,
    dz: number,
    y: number,
    tint: THREE.Color,
  ) {
    const k = m.vertex(point(x - dx / 2, y, z - dz / 2), tint);
    m.vertex(point(x - dx / 2, y, z + dz / 2), tint);
    m.vertex(point(x + dx / 2, y, z - dz / 2), tint);
    m.vertex(point(x + dx / 2, y, z + dz / 2), tint);
    m.indices.push(k, k + 1, k + 2, k + 2, k + 1, k + 3);
  }
  const width = pit ? 1.13 : 0.38,
    length = pit ? 1.13 : 0.76,
    rim = pit ? 0.054 : 0.023;
  plate(0, 0, width, length, 0.012, base);
  for (const side of [-1, 1]) {
    plate((side * (width - rim)) / 2, 0, rim, length, 0.024, edge);
    plate(0, (side * (length - rim)) / 2, width - 2 * rim, rim, 0.024, edge);
  }
  if (pit) {
    for (const side of [-1, 1])
      for (let j = -5; j <= 5; j++) {
        const d = j * 0.092;
        const gap = Math.sqrt(Math.max(0.008, 0.42 ** 2 - d * d));
        const size = 0.515 - gap;
        plate((side * (0.515 + gap)) / 2, d, size, 0.032, 0.025, iron);
        plate(d, (side * (0.515 + gap)) / 2, 0.032, size, 0.032, iron);
      }
  } else {
    for (let i = -6; i <= 6; i++) plate(0, i * 0.052, 0.338, 0.02, 0.024, iron);
    plate(0, 0, 0.028, length - 2 * rim, 0.028, edge);
  }
  return m.geometry();
}

/** The low hull is already part of its courtyard. Only the fine stems and
 * shoots here are instanced, in units of each clipped shrub's radius/height. */
export function shrubTwigs() {
  const m = new GardenMesh();
  const bark = color('#624d32');
  const pivot = point(0, 0.38, 0);
  for (let i = 0; i < 18; i++) {
    const a = i * 2.39996;
    const y = (i + 0.5) / 18;
    const r = 0.83 * Math.sqrt(1 - y * y);
    const base = point(0, 0.24 + 0.17 * y, 0);
    const tip = point(Math.cos(a) * r, 0.31 + 0.55 * y, Math.sin(a) * r);
    m.stem(base, tip, 0.019, 0.006, bark, 3);
    if (i === 0) m.stem(point(0, 0.011, 0), pivot, 0.089, 0.06, bark, 6);
  }
  m.tufts.push({
    center: point(0, 0.493, 0),
    radius: point(0.94, 0.51, 0.94),
    tint: color('#537939'),
  });
  return m.geometry();
}
