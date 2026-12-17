import * as THREE from 'three';
import { GardenMesh } from './garden-geometry.ts';
import { scooter } from './scooters.ts';

const rubber = new THREE.Color('#292b30');
const chrome = new THREE.Color('#bbc2bd');
const hardware = new THREE.Color('#616568');
const v = (x: number, y: number, z = 0) => new THREE.Vector3(x, y, z);
const tau = Math.PI * 2;
type P = [number, number, number?];

// A city step-through, a silver diamond frame and a smaller upright roadster.
// Origin on the contact plane. Local X follows the wheelbase.
export function bicycle(kind: number, near: boolean) {
  const m = new GardenMesh();
  const powered = kind >= 3;
  const paint = new THREE.Color(['#258b9a', '#8a979c', '#ad4c40'][kind % 3]);
  const radius = powered ? 0.223 : kind === 2 ? 0.303 : 0.323;
  const tube = (a: P, b: P, r: number, c = paint) =>
    m.stem(v(...a), v(...b), r, r, c, near ? 5 : 3);

  function hoop(x: number, R: number, r: number, c: THREE.Color) {
    const steps = near ? 24 : 12,
      profile = near ? 6 : 4;
    const start = m.xyz.length / 3;
    for (let i = 0; i < steps; i++) {
      const angle = (i * tau) / steps;
      for (let j = 0; j < profile; j++) {
        const phi = (tau * j) / profile,
          u = R + r * Math.cos(phi);
        m.vertex(
          v(
            x + u * Math.cos(angle),
            radius + u * Math.sin(angle),
            r * Math.sin(phi),
          ),
          c,
        );
        const a = start + i * profile + j,
          b = start + ((i + 1) % steps) * profile + j,
          k = ((j + 1) % profile) - j;
        m.indices.push(a, b, a + k, b, b + k, a + k);
      }
    }
  }

  for (const x of [-0.51, 0.51]) {
    if (powered) {
      hoop(x, 0.179, 0.044, rubber);
      hoop(x, 0.139, 0.019, chrome);
      continue;
    }
    hoop(x, radius - 0.026, 0.026, rubber);
    if (near) {
      hoop(x, radius - 0.06, 0.013, chrome);
      tube([x, radius, -0.065], [x, radius, 0.065], 0.023, hardware);
      for (let i = 0; i < 14; i++) {
        const angle = (tau * i) / 14;
        const outer = radius - 0.062;
        tube(
          [x, radius, i % 2 ? 0.021 : -0.021],
          [x + outer * Math.cos(angle), radius + outer * Math.sin(angle)],
          0.0034,
          chrome,
        );
      }
    }
  }

  if (powered) {
    scooter(m, near, kind === 4);
    return m.geometry();
  }
  const saddle: P = [-0.152, 0.779],
    fork: P = [0.353, 0.756],
    crank: P = [-0.034, 0.302];
  tube(crank, saddle, 0.025);
  tube(crank, [0.406, 0.609], 0.028);
  tube([0.406, 0.609], fork, 0.031);
  if (kind === 1) tube([-0.141, 0.733], fork, 0.023);
  else tube([-0.067, 0.421], [0.377, 0.701], 0.015);
  for (const side of near ? [-1, 1] : [0]) {
    const axle = 0.048 * side;
    tube([-0.51, radius, axle], crank, 0.014);
    tube([-0.51, radius, axle], saddle, 0.014);
    tube([0.51, radius, axle], [0.406, 0.609], 0.02);
  }

  const height = kind === 1 ? 0.944 : 0.886;
  tube(saddle, [-0.18, height], 0.017, chrome);
  tube([-0.254, height], [-0.091, height - 0.009], 0.039, rubber);
  tube(fork, [0.329, 0.978], 0.019, chrome);
  tube([0.329, 0.978], [0.406, 0.996], 0.018, chrome);
  for (const side of [-1, 1]) {
    tube([0.406, 0.996], [0.364, 1.018, 0.154 * side], 0.014, chrome);
    tube(
      [0.364, 1.018, 0.154 * side],
      [0.298, 1.019, 0.284 * side],
      0.022,
      rubber,
    );
    if (!near) continue;
    tube(
      [-0.227, height, 0.061 * side],
      [-0.099, height - 0.01, 0.023 * side],
      0.031,
      rubber,
    );
    tube(crank, [crank[0], crank[1], 0.092 * side], 0.037, hardware);
    tube(
      [crank[0], crank[1], 0.092 * side],
      [0.1 * side, 0.302 + 0.08 * side, 0.092 * side],
      0.015,
      chrome,
    );
    tube(
      [0.1 * side, 0.302 + 0.08 * side, 0.092 * side],
      [0.1 * side, 0.302 + 0.08 * side, 0.177 * side],
      0.026,
      rubber,
    );
    tube(
      [-0.51, radius + 0.022 * side, 0.055],
      [-0.034, 0.302 + 0.07 * side, 0.055],
      0.007,
      hardware,
    );

    if (kind === 1) {
      // Rear carrier.
      tube(
        [-0.51, radius, side * 0.051],
        [-0.592, 0.704, side * 0.069],
        0.008,
        chrome,
      );
      tube(
        [-0.687, 0.704, side * 0.069],
        [-0.168, 0.704, side * 0.069],
        0.01,
        chrome,
      );
    } else {
      // Tapered wire basket, kept open at the top.
      for (const t of [0, 1]) {
        const dx = 0.102 + t * 0.027,
          dz = 0.13 + t * 0.048,
          y = 0.78 + t * 0.185;
        tube(
          [0.57 - dx, y, dz * side],
          [0.57 + dx, y, dz * side],
          0.01,
          hardware,
        );
        tube(
          [0.57 + dx * side, y, -dz],
          [0.57 + dx * side, y, dz],
          0.01,
          hardware,
        );
      }
      for (let i = -2; i <= 2; i++) {
        tube(
          [0.57 + i * 0.051, 0.78, 0.13 * side],
          [0.57 + i * 0.0645, 0.965, 0.178 * side],
          0.005,
          hardware,
        );
        tube(
          [0.57 + 0.102 * side, 0.78, 0.065 * i],
          [0.57 + 0.129 * side, 0.965, 0.089 * i],
          0.005,
          hardware,
        );
      }
      tube([0.38, 0.752], [0.57, 0.78, side * 0.12], 0.013, hardware);
    }
  }
  if (near) {
    tube([-0.244, height, -0.06], [-0.244, height, 0.06], 0.037, rubber);
    tube([-0.196, 0.311, 0.048], [-0.29, 0.006, 0.194], 0.011, hardware);
    if (kind === 1)
      for (const x of [-0.677, -0.514, -0.381, -0.241])
        tube([x, 0.704, -0.069], [x, 0.704, 0.069], 0.008, chrome);
  }
  return m.geometry();
}
