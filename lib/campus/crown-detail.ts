import * as THREE from 'three';
import clusters from '../../data/crown-clusters.json' with { type: 'json' };
import { GardenMesh } from './garden-geometry.ts';
import { Sprays } from './sprays.ts';

export function crownLobes(type: number) {
  return clusters[type].map(([x, n, h, rx, rn, rh]) => ({
    center: new THREE.Vector3(x, h, -n),
    radius: new THREE.Vector3(rx, rh, rn),
  }));
}

/** Short forked twigs fan out from each existing scaffold branch. Work in
 * unit-lobe coordinates so every card fits inside the original 12x8 mesh. */
export function branchDetail(type: number) {
  const lobes = crownLobes(type);
  const bark = new THREE.Color('#6d5d48');
  const wood = new GardenMesh(),
    foliage = new Sprays();
  const up = new THREE.Vector3(0, 1, 0);
  const colours = [
    '#5d8641',
    '#749347',
    '#527c38',
    '#829c4e',
    '#73924a',
    '#4f7941',
  ].map((v) => new THREE.Color(v));
  const tau = Math.PI * 2;
  let seed = 4314 + type;
  const random = () =>
    ((seed = Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  for (const [index, lobe] of lobes.entries()) {
    const { center, radius } = lobe;
    const phase = random() * tau;
    const count = type === 0 ? 21 : 30;
    // The minimum support radius of the triangulated unit sphere exceeds
    // cos(pi/12)*cos(pi/16). Keep a further margin for compressed GLBs.
    const project = (p: THREE.Vector3) =>
      p.clampLength(0, 0.935).multiply(radius).add(center);
    for (let k = 0; k < count; k++) {
      const a = phase + k * 2.39996;
      const y = ((k + 0.5) * 2) / count - 1;
      const ring = Math.sqrt(1 - y * y);
      const direction = new THREE.Vector3(
        Math.cos(a) * ring,
        y,
        Math.sin(a) * ring,
      );
      const end = project(direction.clone().multiplyScalar(0.85));
      // Suppress buried sprays, including those pointing into the next lobe.
      if (
        lobes.some(
          (other, i) =>
            i !== index &&
            end.clone().sub(other.center).divide(other.radius).lengthSq() <
              0.36,
        )
      )
        continue;
      const tangent = direction.clone().cross(up).normalize();
      const node = project(
        direction
          .clone()
          .multiplyScalar(0.38)
          .addScaledVector(tangent, 0.1 * (random() - 0.5)),
      );
      wood.stem(center, node, 0.032, 0.016, bark, 4);
      const tint = colours[(index + k) % colours.length];
      for (let j = 0; j < 3; j++) {
        const t = tangent
          .clone()
          .applyAxisAngle(direction, phase + (tau * j) / 3);
        const face = direction.clone().addScaledVector(t, 0.32).normalize();
        const base = face.clone().multiplyScalar(0.49 + random() * 0.104);
        const anchor = project(base.clone());
        wood.stem(node, anchor, 0.017, 0.006, bark, 3);
        const azimuth = random() * tau;
        const width = 0.31 + 0.14 * random();
        const tone = tint
          .clone()
          .multiplyScalar((0.83 + random() * 0.53) * (0.95 + face.y * 0.37));
        for (let b = 0; b < 4; b++) {
          const axis = t.clone().applyAxisAngle(face, azimuth + (tau * b) / 4);
          const side = face.clone().cross(axis).normalize();
          const tip = base
            .clone()
            .addScaledVector(face, 0.19 + random() * 0.21)
            .addScaledVector(axis, 0.29 + random() * 0.12);
          const normal = face
            .clone()
            .addScaledVector(axis, 0.52)
            .addScaledVector(up, 0.32)
            .normalize();
          foliage.add(tone, normal, (u, v) =>
            project(
              (v ? tip : base).clone().addScaledVector(side, width * (u - 0.5)),
            ),
          );
        }
      }
    }
  }
  return { body: wood.geometry(), shoots: foliage.geometry() };
}
