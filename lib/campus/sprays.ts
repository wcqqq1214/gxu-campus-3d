import * as THREE from 'three';

// A white, two-tone twig mask. Linear RGB modulates each spray's own leaf
// colour. The same generated pixels are packed into the editable scene.
export function sprigTexture() {
  const size = 256;
  const rgba = new Uint8Array(size * size * 4);
  let state = 23;
  const random = () =>
    ((state = Math.imul(state, 1664525) + 1013904223) >>> 0) / 4294967296;
  function stroke(
    x: number,
    y: number,
    dx: number,
    dy: number,
    r: number,
    light: number,
    stem = false,
  ) {
    const length = Math.hypot(dx, dy);
    if (!length) return;
    const x0 = Math.max(0, Math.floor(Math.min(x, x + dx) - r)),
      x1 = Math.min(size - 1, Math.ceil(Math.max(x, x + dx) + r));
    const y0 = Math.max(0, Math.floor(Math.min(y, y + dy) - r)),
      y1 = Math.min(size - 1, Math.ceil(Math.max(y, y + dy) + r));
    for (let j = y0; j <= y1; j++)
      for (let i = x0; i <= x1; i++) {
        const u = ((i - x) * dx + (j - y) * dy) / (length * length);
        const v = ((i - x) * dy - (j - y) * dx) / length;
        if (u < 0 || u > 1 || Math.abs(v) > (stem ? r : r * 4 * u * (1 - u)))
          continue;
        const k = (j * size + i) * 4;
        const tone = Math.min(
          255,
          light * (stem ? 1 : (v > 0 ? 1 : 0.76) * (0.74 + 0.38 * u)),
        );
        rgba[k] = tone;
        rgba[k + 1] = stem ? tone * 0.78 : tone;
        rgba[k + 2] = stem ? tone * 0.46 : tone * 0.93;
        rgba[k + 3] = 255;
      }
  }
  function shoot(x: number, y: number, a: number, size: number) {
    const dx = Math.cos(a),
      dy = Math.sin(a);
    stroke(x, y, dx * size, dy * size, 1.48, 97, true);
    for (let i = 0; i < 11; i++) {
      const t = (i + 1) / 12;
      const r = 17 + random() * 13;
      const b = a + (i % 2 ? 1 : -1) * (0.5 + random() * 0.68) * (1 - 0.37 * t);
      stroke(
        x + dx * size * t,
        y + dy * size * t,
        Math.cos(b) * r,
        Math.sin(b) * r,
        r * (0.18 + random() * 0.14),
        124 + random() * 127,
      );
    }
    stroke(x + dx * size, y + dy * size, dx * 21, dy * 21, 5, 244);
  }
  stroke(128, 0, 0, 216, 2.2, 89, true);
  for (let i = 0; i < 6; i++)
    for (const side of [-1, 1]) {
      const t = i / 6;
      shoot(
        128,
        15 + i * 27 + random() * 9,
        Math.PI / 2 + side * (1.17 - 0.46 * t + random() * 0.13),
        99 - 29 * t,
      );
    }
  shoot(128, 171, Math.PI * 0.51, 61);
  // Avoid dark fringes in the lower mip levels.
  for (let i = 0; i < rgba.length; i += 4)
    if (!rgba[i + 3]) rgba[i] = rgba[i + 1] = rgba[i + 2] = 168;
  const tex = new THREE.DataTexture(rgba, size, size);
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

export interface CrownTuft {
  center: THREE.Vector3;
  radius: THREE.Vector3;
  tint: THREE.Color;
}

/** Per-vertex light and normals approximate the leaves at the outside of a
 * tuft. The anchor at the bottom of each mask meets a real fork or crown. */
export class Sprays {
  private xyz: number[] = [];
  private rgb: number[] = [];
  private normals: number[] = [];
  private tex: number[] = [];
  private index: number[] = [];
  add(
    tint: THREE.Color,
    normal: THREE.Vector3,
    point: (u: number, v: number) => THREE.Vector3,
  ) {
    const { xyz, rgb, normals, tex, index } = this;
    const brightness = 1.18;
    const first = tex.length / 2;
    for (const [u, v] of [
      [0, 0],
      [1, 0],
      [0, 1],
      [1, 1],
    ]) {
      const p = point(u, v);
      xyz.push(p.x, p.y, p.z);
      const light = brightness * (0.55 + 0.86 * v);
      rgb.push(tint.r * light, tint.g * light, tint.b * light);
      normals.push(normal.x, normal.y, normal.z);
      tex.push(u, v);
    }
    index.push(first, first + 2, first + 1, first + 2, first + 3, first + 1);
  }

  geometry() {
    const { xyz, rgb, normals, tex, index } = this;
    const mesh = new THREE.BufferGeometry();
    for (const [name, data] of Object.entries({
      position: xyz,
      color: rgb,
      normal: normals,
      uv: tex,
    })) {
      mesh.setAttribute(
        name,
        new THREE.Float32BufferAttribute(data, name === 'uv' ? 2 : 3),
      );
    }
    mesh.setIndex(index);
    return mesh;
  }
}

export function sprayMaterial() {
  const material = new THREE.MeshStandardMaterial({
    name: 'treeCanopy',
    vertexColors: true,
    roughness: 0.91,
    side: THREE.DoubleSide,
    alphaTest: 0.39,
    map: sprigTexture(),
    alphaToCoverage: true,
  });
  material.forceSinglePass = true;
  return material;
}

/** Short, outward-growing sprigs around the crown, including oblique and
 * down-facing leaves. Never billboard towards the viewer. */
export function sprigMesh(body: THREE.BufferGeometry, name: string) {
  const tufts = body.userData.tufts as CrownTuft[] | undefined;
  if (!tufts?.length) return null;
  const clipped = name === 'shrub';
  const bush = clipped || name === 'hedge' || name === 'bougainvillea';
  const maxRadius = (name === 'shade' ? 0.398 : 0.281) * 9;
  let state = 1928;
  const random = () =>
    ((state = Math.imul(state, 1664525) + 1013904223) >>> 0) / 4294967296;
  const sprays = new Sprays();
  const up = new THREE.Vector3(0, 1, 0);
  for (const { center, radius, tint } of tufts) {
    const petals = tint.r > tint.g;
    const density = clipped
      ? 246
      : petals
        ? 6
        : bush
          ? 59
          : radius.y > 1
            ? 58
            : 27;
    const phase = random() * Math.PI * 2;
    for (let i = 0; i < density; i++) {
      const a = i * 2.39996 + phase,
        y = ((i + 0.5) * 2) / density - 1,
        r = Math.sqrt(1 - y * y);
      if (bush && y < (clipped ? -0.898 : -0.52)) continue;
      const face = new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r);
      const base = center
        .clone()
        .addScaledVector(face.clone().multiply(radius), 0.72 + random() * 0.14);
      if (!bush && base.distanceToSquared(new THREE.Vector3(0, 5.78, 0)) < 3.3)
        continue;
      const size =
        (clipped ? 0.453 : petals ? 0.167 : bush ? 0.38 : 0.91) *
        (0.79 + random() * 0.45);
      const angle = random() * Math.PI * 2;
      const side = face
        .clone()
        .cross(up)
        .normalize()
        .applyAxisAngle(face, angle);
      const rise = new THREE.Vector3().crossVectors(side, face).normalize();
      const dir = face
        .clone()
        .multiplyScalar(0.73)
        .addScaledVector(rise, 0.73)
        .normalize();
      const normal = face
        .clone()
        .addScaledVector(up, 0.26)
        .addScaledVector(rise, 0.29)
        .normalize();
      const brightness = (1.07 + 0.52 * normal.y) * (0.89 + 0.51 * random());
      sprays.add(tint.clone().multiplyScalar(brightness), normal, (u, v) => {
        const p = base
          .clone()
          .addScaledVector(dir, size * v)
          .addScaledVector(side, (u - 0.5) * size);
        if (clipped) {
          const d = p.clone().sub(center).divide(radius);
          d.y = 0.5 * (d.y - face.y) + face.y * 0.78;
          p.copy(d.clampLength(0, 1.17)).multiply(radius).add(center);
          p.y = Math.max(0.042, p.y);
        } else if (!bush) {
          const clip = Math.min(1, maxRadius / Math.hypot(p.x, p.z));
          p.x *= clip;
          p.z *= clip;
          p.y = Math.min(9, p.y);
        } else {
          p.y = Math.max(0.04, p.y);
          p.z = THREE.MathUtils.clamp(p.z, -0.78, 0.78);
          p.x = THREE.MathUtils.clamp(p.x, -1.84, 1.84);
        }
        return p;
      });
    }
  }
  return sprays.geometry();
}
