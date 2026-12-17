import * as THREE from 'three';
import type { GardenMesh } from './garden-geometry.ts';

type Section = [number, number, number, number];
type P = [number, number, number];
const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const dark = new THREE.Color('#292c32');
const alloy = new THREE.Color('#aab3b2');
const lamp = new THREE.Color('#faf0cc');

// Revolve rounded sections along the centreline of each body panel.
// Each row describes x, height, vertical radius and half width in metres.
export function scooter(m: GardenMesh, near: boolean, light: boolean) {
  const paint = new THREE.Color(light ? '#e4c389' : '#344458');
  const n = near ? 12 : 6;
  function body(tint: THREE.Color, shape: Section[]) {
    const start = m.xyz.length / 3;
    for (let s = 0; s < shape.length; s++) {
      const [x, y, h, w] = shape[s];
      for (let i = 0; i < n; i++) {
        const a = (i * 2 * Math.PI) / n;
        m.vertex(
          v(x, y + h * Math.cos(a), w * Math.sin(a)),
          tint,
          0.93 + 0.07 * Math.cos(a),
        );
        if (s) {
          const k = start + (s - 1) * n + i,
            r = k + ((i + 1) % n) - i;
          m.indices.push(k, r, k + n, k + n, r, r + n);
        }
      }
    }
    const end = start + n * (shape.length - 1);
    for (let j = 1; j < n - 1; j++)
      m.indices.push(
        start,
        start + j + 1,
        start + j,
        end,
        end + j,
        end + j + 1,
      );
  }
  function rod(a: P, b: P, r: number, c = alloy) {
    m.stem(v(...a), v(...b), r, r, c, near ? 6 : 4);
  }
  for (const x of [-0.51, 0.51]) {
    rod([x, 0.223, -0.049], [x, 0.223, 0.049], 0.082, alloy);
    if (near) {
      for (let i = 0; i < 8; i++) {
        const a = (i * Math.PI) / 4;
        rod(
          [x, 0.223, 0.006],
          [x + 0.155 * Math.cos(a), 0.223 + 0.155 * Math.sin(a), 0],
          0.012,
          alloy,
        );
      }
    }
  }
  // Rear fairing, saddle and low step board.
  body(paint, [
    [-0.771, 0.55, 0.058, 0.049],
    [-0.67, 0.548, 0.095, 0.154],
    [-0.42, 0.496, 0.166, 0.196],
    [-0.153, 0.425, 0.205, 0.173],
    [-0.056, 0.455, 0.163, 0.1],
  ]);
  body(dark, [
    [-0.7, 0.674, 0.034, 0.081],
    [-0.57, 0.677, 0.065, 0.163],
    [-0.254, 0.653, 0.069, 0.172],
    [-0.097, 0.635, 0.046, 0.084],
  ]);
  body(dark, [
    [-0.28, 0.212, 0.047, 0.14],
    [0.01, 0.206, 0.051, 0.172],
    [0.235, 0.22, 0.055, 0.15],
  ]);
  body(paint, [
    [0.115, 0.504, 0.105, 0.126],
    [0.213, 0.544, 0.33, 0.19],
    [0.347, 0.619, 0.228, 0.149],
    [0.399, 0.657, 0.07, 0.073],
  ]);
  body(paint, [
    [0.191, 0.911, 0.058, 0.15],
    [0.302, 0.922, 0.096, 0.173],
    [0.401, 0.912, 0.079, 0.115],
  ]);
  body(lamp, [
    [0.391, 0.919, 0.055, 0.094],
    [0.425, 0.922, 0.034, 0.08],
  ]);
  for (const side of [-1, 1]) {
    const z = side * 0.071;
    rod([-0.51, 0.223, z], [-0.128, 0.286, z], 0.041, dark);
    rod([0.51, 0.223, z], [0.309, 0.696, z], 0.022, alloy);
    rod(
      [0.252, 0.91, side * 0.097],
      [0.195, 0.929, side * 0.284],
      0.018,
      alloy,
    );
    rod([0.195, 0.929, side * 0.23], [0.171, 0.935, side * 0.344], 0.024, dark);
    if (!near) continue;
    rod([-0.55, 0.23, z], [-0.471, 0.518, z * 1.81], 0.024, alloy);
    rod([0.22, 0.94, side * 0.221], [0.234, 1.106, side * 0.294], 0.008, dark);
    rod([0.23, 1.113, side * 0.262], [0.233, 1.119, side * 0.319], 0.038, dark);
    rod(
      [-0.58, 0.678, side * 0.171],
      [-0.704, 0.8, side * 0.127],
      0.014,
      alloy,
    );
    rod([-0.51, 0.223, side * 0.05], [-0.51, 0.223, side * 0.07], 0.055, dark);
  }
  if (near) {
    body(new THREE.Color('#982c23'), [
      [-0.783, 0.577, 0.031, 0.063],
      [-0.738, 0.573, 0.033, 0.077],
    ]);
    rod([-0.704, 0.8, -0.127], [-0.704, 0.8, 0.127], 0.016, alloy);
    rod([-0.123, 0.215, 0.092], [-0.258, 0.009, 0.204], 0.012, dark);
    for (let i = 0; i < 10; i++) {
      const at = (t: number): P => [
        0.51 + 0.255 * Math.cos(0.58 + t * 0.202),
        0.223 + 0.255 * Math.sin(0.58 + t * 0.202),
        0,
      ];
      rod(at(i), at(i + 1), 0.037, paint);
    }
  }
}
