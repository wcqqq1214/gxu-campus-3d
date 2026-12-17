import { Color, Vector3 } from 'three';
import { GardenMesh } from './garden-geometry.ts';

type P = [number, number, number];
type Ring = [number, number, number, number, number];
const v = (x: number, y: number, z: number) => new Vector3(x, y, z);
const paint = (s: string) => new Color(s);
const rubber = paint('#262831');
const rim = paint('#d2d2bf');
const rail = paint('#9ca7aa');
const steel = paint('#46535c');
const cream = paint('#efe1b8');
const blue = paint('#428cb9');
const amber = paint('#d79b40');
const sign = paint('#2067a7');
const tail = paint('#a6342d');

// Yucai's open-sided campus shuttles. +X is forward. The wheel contacts,
// outline and roofline are shared with the distant and Blender models.
export function shuttle(kind: number, near: boolean) {
  const m = new GardenMesh();
  const coach = kind ? blue : cream;
  const cap = kind === 1 ? blue : cream;
  const trim = kind ? steel : amber;
  const upholstery = paint(kind ? '#334563' : '#6a4432');
  const vinyl = paint(kind ? '#465f82' : '#845c45');
  const rod = (a: P, b: P, r: number, c = rail) =>
    m.stem(v(...a), v(...b), r, r, c, near ? 6 : 4);

  // A stack of horizontal rings [height, back, front, half-width, radius].
  function panel(c: Color, rings: Ring[], offset = 0) {
    const count = rings[0][4] > 0 ? 8 : 4;
    const first = m.xyz.length / 3;
    for (const [y, a, b, w, r] of rings) {
      const points =
        count === 4
          ? [
              [a, -w],
              [b, -w],
              [b, w],
              [a, w],
            ]
          : [
              [a + r, -w],
              [b - r, -w],
              [b, r - w],
              [b, w - r],
              [b - r, w],
              [a + r, w],
              [a, w - r],
              [a, r - w],
            ];
      const start = m.xyz.length / 3;
      for (const [x, z] of points)
        m.vertex(v(x, y, z + offset), c, start === first ? 0.81 : 1);
      if (start === first) continue;
      for (let i = 0; i < count; i++) {
        const j = start + i,
          k = start + ((i + 1) % count);
        m.indices.push(j - count, j, k - count, k - count, j, k);
      }
    }
    const last = first + (rings.length - 1) * count;
    for (let i = 1; i < count - 1; i++)
      m.indices.push(
        first,
        first + i,
        first + i + 1,
        last,
        last + i + 1,
        last + i,
      );
  }
  const slab = (
    x: number,
    y: number,
    z: number,
    l: number,
    h: number,
    w: number,
    c: Color,
    r = 0,
  ) =>
    panel(
      c,
      [
        [y - h / 2, x - l / 2, x + l / 2, w / 2, r],
        [y + h / 2, x - l / 2, x + l / 2, w / 2, r],
      ],
      z,
    );

  function wheel(x: number, side: number) {
    // Rings along the axle, including a short flat tread for reliable
    // ground contact when a vehicle sits across the grade of the lawn.
    const segments = near ? 16 : 8;
    const rings: [number, number, Color][] = near
      ? [
          [-0.083, 0.244, rubber],
          [-0.066, 0.287, rubber],
          [0.066, 0.287, rubber],
          [0.092, 0.25, rubber],
          [0.093, 0.17, rubber],
          [0.096, 0.166, rim],
          [0.102, 0.124, steel],
          [0.115, 0.089, rim],
        ]
      : [
          [-0.08, 0.287, rubber],
          [0.09, 0.287, rubber],
          [0.095, 0.146, steel],
        ];
    for (const [i, [d, r, c]] of rings.entries()) {
      const start = m.xyz.length / 3;
      for (let k = 0; k < segments; k++) {
        const a = (k * Math.PI * 2) / segments;
        m.vertex(
          v(
            x + side * r * Math.cos(a),
            0.287 + r * Math.sin(a),
            side * (0.681 + d),
          ),
          c,
        );
        if (!i) continue;
        const j = start + k,
          b = start + ((k + 1) % segments);
        m.indices.push(j - segments, b - segments, j, j, b - segments, b);
      }
      if (i === rings.length - 1) {
        const center = m.vertex(v(x, 0.287, side * (0.686 + d)), rim);
        for (let j = 0; j < segments; j++)
          m.indices.push(center, start + j, start + ((j + 1) % segments));
      }
    }
  }

  slab(-0.01, 0.325, 0, 4.25, 0.218, 1.1, rubber);
  slab(0.01, 0.517, 0, 4.46, 0.164, 1.595, coach, near ? 0.087 : 0);
  slab(-0.05, 0.615, 0, 4.26, 0.037, 1.52, steel);
  // Pitched rain canopy with a raised central moulding and overhanging lip.
  panel(
    cap,
    near
      ? [
          [1.965, -2.231, 2.071, 0.842, 0.133],
          [2.048, -2.242, 2.073, 0.852, 0.135],
          [2.098, -2.189, 2.02, 0.777, 0.174],
          [2.109, -2.066, 1.931, 0.567, 0.138],
          [2.16, -2.021, 1.868, 0.515, 0.123],
        ]
      : [
          [1.965, -2.23, 2.07, 0.846, 0.127],
          [2.145, -2.099, 1.95, 0.711, 0.138],
        ],
  );
  panel(coach, [
    [0.436, 1.518, 2.281, 0.769, 0.147],
    [0.732, 1.545, 2.315, 0.813, 0.116],
    [0.973, 1.599, 2.157, 0.79, 0.136],
    [1.061, 1.62, 1.988, 0.749, 0.174],
  ]);
  const shield = m.xyz.length / 3;
  panel(paint('#698893'), [
    [1.038, 1.836, 1.922, 0.745, 0.026],
    [1.965, 1.569, 1.624, 0.713, 0.023],
  ]);
  if (near) {
    // Soft sky at the top and a dashboard reflected along the bottom.
    for (let i = 0; i < 16; i++) {
      const c = i < 8 ? paint('#263d4b') : paint('#93adb1');
      c.multiplyScalar(i % 8 === 2 || i % 8 === 3 ? 1 : 0.74);
      c.toArray(m.rgb, (shield + i) * 3);
    }
    slab(2.202, 0.409, 0, 0.285, 0.114, 1.492, rubber, 0.092);
    slab(2.233, 0.444, 0, 0.233, 0.042, 1.472, rail, 0.088);
    slab(2.289, 0.712, 0, 0.068, 0.156, 0.492, trim, 0.034);
    for (const h of [0.676, 0.725, 0.773])
      slab(2.326, h, 0, 0.015, 0.026, 0.419, steel);
    slab(1.664, 1.021, 0, 0.237, 0.129, 1.468, steel, 0.037);
    rod([1.945, 1.059, -0.747], [1.945, 1.059, 0.747], 0.029, steel);
    rod([1.669, 1.931, -0.718], [1.669, 1.931, 0.718], 0.046, rubber);
    slab(0.92, 1.962, 0, 2.238, 0.066, 0.873, paint('#cdcfc0'), 0.024);
  }
  // Rear footboard and three forward benches sharing a back with the
  // rear-facing seat. Keep a real opening between all the outer uprights.
  slab(-2.115, 0.311, 0, 0.481, 0.107, 1.61, trim, near ? 0.042 : 0);
  for (const side of [-1, 1]) {
    const s = side;
    for (const x of [-1.43, 1.43]) wheel(x, s);
    for (const x of [kind ? -2.054 : -1.328, -0.453, 0.451])
      rod(
        [x, 0.576, s * 0.773],
        [x, 2.014, s * 0.768],
        0.029,
        kind ? coach : steel,
      );
    rod([1.936, 1.02, s * 0.746], [1.635, 1.999, s * 0.723], 0.039, coach);
    if (near) {
      for (const x of [-1.43, 1.43]) {
        const arch = (i: number): P => [
          x + 0.349 * Math.cos((i * Math.PI) / 8),
          0.287 + 0.348 * Math.sin((i * Math.PI) / 8),
          0.805 * s,
        ];
        for (let i = 1; i < 7; i++) rod(arch(i), arch(i + 1), 0.031, trim);
      }
      slab(2.277, 0.74, s * 0.523, 0.069, 0.173, 0.334, steel, 0.024);
      slab(-0.033, 0.378, s * 0.804, 2.007, 0.069, 0.193, steel, 0.028);
      slab(0.023, 0.49, s * 0.804, 4.277, 0.033, 0.019, trim);
      rod([1.781, 1.418, s * 0.745], [1.751, 1.47, s * 0.925], 0.016, steel);
      slab(1.751, 1.524, s * 0.929, 0.067, 0.177, 0.114, rubber, 0.021);
      slab(1.715, 1.526, s * 0.929, 0.009, 0.149, 0.092, rail);
      slab(
        2.306,
        0.751,
        s * 0.514,
        0.054,
        0.13,
        0.286,
        paint('#eef1d7'),
        0.018,
      );
      slab(2.301, 0.637, s * 0.584, 0.043, 0.049, 0.118, amber);
      slab(-2.222, 0.529, s * 0.629, 0.049, 0.105, 0.122, tail);
      slab(-2.348, 0.313, s * 0.668, 0.022, 0.062, 0.158, tail);
    }
  }
  for (const x of [-1.351, -0.449, 0.451]) {
    const rear = x < -1,
      width = rear ? 0.958 : 0.486;
    const cx = rear ? x : x + 0.208;
    slab(cx, 0.731, 0, width - 0.073, 0.245, 1.335, coach);
    slab(cx, 0.867, 0, width, 0.109, 1.427, vinyl, near ? 0.041 : 0);
    panel(upholstery, [
      [0.88, x - 0.045, x + 0.084, 0.707, 0],
      [1.238, x - 0.107, x + 0.018, 0.688, 0],
    ]);
    if (!near) continue;
    for (const s of [-1, 1]) {
      const z = s * 0.732;
      rod([x - 0.039, 1.13, z], [x + 0.285, 1.104, z], 0.023);
      rod([x + 0.285, 1.104, z], [x + 0.333, 0.807, z], 0.024);
      rod([x - 0.039, 1.13, z], [x - 0.039, 0.81, z], 0.023);
      if (rear) {
        rod([x - 0.039, 1.13, z], [x - 0.387, 1.077, z], 0.023);
        rod([x - 0.387, 1.077, z], [x - 0.428, 0.815, z], 0.024);
      }
      for (const h of [0.98, 1.095, 1.192])
        slab(
          x + 0.078 - (h - 0.88) * 0.185,
          h,
          s * 0.35,
          0.019,
          0.009,
          0.66,
          vinyl,
        );
    }
    rod([x - 0.104, 1.239, -0.642], [x - 0.104, 1.239, 0.642], 0.021);
  }
  if (kind) {
    rod([-2.055, 0.835, -0.787], [-2.055, 0.835, 0.787], 0.029);
    slab(-2.076, 0.897, 0, 0.036, 0.247, 1.014, sign);
  } else {
    for (const s of [-1, 1]) {
      slab(
        -1.671,
        0.813,
        0.754 * s,
        0.572,
        0.409,
        0.096,
        cream,
        near ? 0.04 : 0,
      );
      slab(-1.935, 0.797, 0.754 * s, 0.057, 0.074, 0.058, tail);
    }
    slab(-2.358, 0.419, 0, 0.044, 0.467, 0.866, sign);
    if (near) {
      for (const s of [-1, 1])
        rod([-2.333, 0.584, 0.35 * s], [-2.137, 0.513, 0.35 * s], 0.023, steel);
    }
  }
  if (near) {
    // Abstract rear placard and small route marker visible under the eave.
    const x = kind ? -2.099 : -2.385,
      y = kind ? 0.898 : 0.432;
    if (kind) {
      slab(x, y, 0, 0.013, 0.199, 0.981, paint('#b2cad8'));
      for (const s of [-1, 1]) {
        slab(x - 0.012, y, 0.374 * s, 0.014, 0.161, 0.174, paint('#bf506a'));
        slab(
          x - 0.012,
          y - 0.022,
          0.151 * s,
          0.012,
          0.074,
          0.219,
          paint(s > 0 ? '#e5b942' : '#b22653'),
        );
      }
    } else {
      for (const z of [-0.3, -0.18, -0.06, 0.06, 0.18, 0.3])
        slab(x, y + 0.04, z, 0.014, 0.092, 0.062, rim);
      slab(x, y - 0.098, 0, 0.014, 0.018, 0.629, cream);
    }
    slab(-2.242, 2.017, 0, 0.018, 0.108, 0.139, kind ? sign : trim);
    if (kind === 2) {
      for (const h of [1.983, 2.017, 2.051])
        slab(-2.255, h, 0, 0.009, 0.009, 0.048, cream);
      slab(-2.255, 2.017, 0.023, 0.009, 0.073, 0.009, cream);
    }
    slab(2.296, 0.513, 0, 0.042, 0.116, 0.648, rubber);
    slab(2.326, 0.498, 0, 0.026, 0.092, 0.288, sign);
    rod([1.927, 1.098, 0.514], [1.813, 1.448, -0.177], 0.012, rubber);
    rod([1.932, 1.062, -0.129], [1.827, 1.39, -0.615], 0.012, rubber);
    rod([1.58, 0.762, -0.32], [1.342, 1.091, -0.32], 0.026, steel);
    for (let i = 0; i < 12; i++) {
      const ring = (j: number): P => [
        1.342 + 0.111 * Math.cos((j * Math.PI) / 6),
        1.091 + 0.084 * Math.cos((j * Math.PI) / 6),
        -0.32 + 0.142 * Math.sin((j * Math.PI) / 6),
      ];
      rod(ring(i), ring(i + 1), 0.012, rubber);
    }
  }
  return m.geometry();
}
