import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import {
  DoubleSide,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  Raycaster,
  Vector3,
} from 'three';

import { createPrimitiveDecoder } from './draco-geometry.mjs';

// Candidate model sets stay under work/ until they are published.
const MODELS = new URL(
  `../${process.env.CAMPUS_MODELS_DIR ?? 'public/models'}/`,
  import.meta.url,
);

// World-space probes from the two zoom-dependent flicker reproductions.
const sites = [
  {
    node: 'chunk-n2-n3',
    exposed: ['entryGrassPaver'],
    materials: ['entryGrassPaver', 'green', 'path'],
    points: [[-491.40725, 2.16, 916.59675]],
  },
  {
    node: 'chunk-p0-n1',
    exposed: ['paleRoof', 'Office animalWest'],
    materials: ['paleRoof', 'Office animalWest'],
    points: [
      [236.09275, 24.98, 250.09675],
      [237.34275, 24.98, 249.84675],
      [238.59275, 24.98, 249.59675],
    ],
  },
];

// Far-view flicker reproductions of stacked finishes: the dark waterproof
// layer of the agriculture west roof over its slab, and the slate cores of
// the faculty towers over their walls. Boxes are [x0, y0, z0, x1, y1, z1].
const stacks = [
  {
    node: 'chunk-p0-n1',
    box: [236, 18.5, 277, 367, 19.2, 357],
    materials: ['dark', 'paleRoof'],
  },
  ...['chunk-p0-p2', 'chunk-p1-p2'].map((node) => ({
    node,
    // The seven towers, from their footprints up to the roof cap.
    box: [325, -5, -946, 422, 105, -722],
    materials: ['red', 'white', 'slate', 'stone', 'glass'],
  })),
];

// Two finishes drawn in parallel planes this close z-fight as soon as the far
// view can no longer resolve the depth between them.
const REACH = 0.2;
const CELL = 8;
// Each material is quantized on its own, so neighbours that share a plane can
// lap over each other by a millimetre or two. A stack covers more than that.
const OVERLAP = 0.02;

// The glazing above the agriculture south portico. Its panes lie on a solid
// wall, and the depth buffer resolves centimetres from a kilometre away, so a
// pane closer to the wall than this fights it. The windows of ordinary
// facades keep the same distance.
const porticoPanes = {
  node: 'chunk-p0-n1',
  box: [294, 9.7, 337, 316, 22.2, 347],
  wall: 'pink',
  pane: 'glass',
  relief: 0.07,
};

async function readModel(name) {
  const raw = await readFile(new URL(`${name}.glb`, MODELS));
  const end = 20 + raw.readUInt32LE(12);
  const doc = JSON.parse(raw.subarray(20, end));
  return {
    doc,
    decode: await createPrimitiveDecoder(doc, raw.subarray(end + 8)),
  };
}

function finishMeshes(doc, decode, nodeName, materials) {
  const node = doc.nodes.find((n) => n.name === nodeName);
  return doc.meshes[node.mesh].primitives.flatMap((primitive) => {
    const name = doc.materials[primitive.material].name;
    if (!materials.includes(name)) return [];
    const mesh = new Mesh(
      decode(primitive),
      new MeshBasicMaterial({ side: DoubleSide }),
    );
    mesh.name = name;
    return [mesh];
  });
}

function dispose(meshes) {
  for (const mesh of meshes) {
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
}

function overlaps(a, b) {
  for (const triangle of [a, b]) {
    for (let i = 0; i < 3; i++) {
      const p = triangle[i];
      const q = triangle[(i + 1) % 3];
      const length = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (length < 1e-9) continue;
      const axis = [-(q[1] - p[1]) / length, (q[0] - p[0]) / length];
      const project = (t) => t.map(([x, y]) => x * axis[0] + y * axis[1]);
      const pa = project(a);
      const pb = project(b);
      if (
        Math.max(...pa) <= Math.min(...pb) + OVERLAP ||
        Math.max(...pb) <= Math.min(...pa) + OVERLAP
      ) {
        return false;
      }
    }
  }
  return true;
}

// Flattened onto the plane with the given normal, as seen from the world origin.
function flatten(points, normal) {
  const up =
    Math.abs(normal.y) < 0.9 ? new Vector3(0, 1, 0) : new Vector3(1, 0, 0);
  const ex = up.clone().cross(normal).normalize();
  const ey = normal.clone().cross(ex);
  return points.map((p) => [p.dot(ex), p.dot(ey)]);
}

// Overlapping faces of different finishes that lie in parallel planes no
// further apart than REACH, as `material | material gap` strings.
function stackedFinishes(meshes, box) {
  const cells = new Map();
  const finishes = new Set();
  for (const mesh of meshes) {
    const position = mesh.geometry.getAttribute('position');
    const index = mesh.geometry.getIndex();
    for (let i = 0; i < index.count; i += 3) {
      const points = [0, 1, 2].map((k) =>
        new Vector3().fromBufferAttribute(position, index.getX(i + k)),
      );
      if (
        points.some(
          (p) =>
            p.x < box[0] ||
            p.x > box[3] ||
            p.y < box[1] ||
            p.y > box[4] ||
            p.z < box[2] ||
            p.z > box[5],
        )
      ) {
        continue;
      }
      const normal = points[1]
        .clone()
        .sub(points[0])
        .cross(points[2].clone().sub(points[0]));
      if (normal.length() < 1e-9) continue;
      normal.normalize();
      finishes.add(mesh.name);
      // Sweep up each tower instead of comparing every floor to every
      // other floor. With n1·n2 >= .999, neither face tilts by more than
      // .023 radians from the shared plane. Pad each range accordingly.
      const ys = points.map((p) => p.y);
      const pad =
        0.023 *
        Math.max(
          points[0].distanceTo(points[1]),
          points[0].distanceTo(points[2]),
          points[1].distanceTo(points[2]),
        );
      const face = {
        low: Math.min(...ys) - pad,
        high: Math.max(...ys) + pad,
        material: mesh.name,
        normal,
        points,
        centre: points
          .reduce((sum, p) => sum.add(p), new Vector3())
          .divideScalar(3),
      };
      const xs = points.map((p) => p.x);
      const zs = points.map((p) => p.z);
      for (
        let cx = Math.floor(Math.min(...xs) / CELL);
        cx <= Math.floor(Math.max(...xs) / CELL);
        cx++
      ) {
        for (
          let cz = Math.floor(Math.min(...zs) / CELL);
          cz <= Math.floor(Math.max(...zs) / CELL);
          cz++
        ) {
          const key = `${cx},${cz}`;
          if (!cells.has(key)) cells.set(key, []);
          cells.get(key).push(face);
        }
      }
    }
  }
  assert.ok(finishes.size > 1, `no pair of finishes in ${box}`);
  const found = new Map();
  for (const faces of cells.values()) {
    faces.sort((a, b) => a.low - b.low);
    for (let i = 0; i < faces.length; i++) {
      for (let j = i + 1; j < faces.length; j++) {
        const a = faces[i];
        const b = faces[j];
        if (b.low > a.high + REACH) break;
        if (a.material === b.material || a.normal.dot(b.normal) < 0.999) {
          continue;
        }
        // Both faces are measured in the frame of their mean normal. Each
        // face's own frame is a hair off at this distance from the origin,
        // which moves neighbours of one plane centimetres against each other
        // and their offsets from the origin by more.
        const normal = a.normal.clone().add(b.normal).normalize();
        const gap = Math.abs(normal.dot(a.centre.clone().sub(b.centre)));
        if (
          gap > REACH ||
          !overlaps(flatten(a.points, normal), flatten(b.points, normal))
        ) {
          continue;
        }
        const pair =
          a.material < b.material
            ? `${a.material} | ${b.material}`
            : `${b.material} | ${a.material}`;
        found.set(pair, Math.min(gap, found.get(pair) ?? Infinity));
      }
    }
  }
  return [...found].map(
    ([pair, gap]) => `${pair} ${(gap * 100).toFixed(1)} cm`,
  );
}

test('饰面探针能检出近乎平行的叠层，排除上下楼层与相邻板材', () => {
  const panel = (name, x, y, z, tilt = 0) => {
    const mesh = new Mesh(
      new PlaneGeometry(1, 1).rotateX(tilt).translate(x, y, z),
    );
    mesh.name = name;
    return mesh;
  };
  const meshes = [
    panel('wall', 0, 0, 0),
    panel('glass', 0, 0, 0.05, 0.02),
    panel('sill', 0, 4, 0.05),
    panel('stone', 1, 0, 0),
  ];
  // The nearer triangle's centroid is 1/6 m below the rotation axis.
  assert.deepEqual(stackedFinishes(meshes, [-2, -1, -1, 2, 5, 1]), [
    'glass | wall 4.7 cm',
  ]);
  dispose(meshes);
});

for (const lod of ['base', 'near']) {
  test(`${lod} 导出模型的植草铺装和动科学院西翼屋面各只有一层可见饰面`, async () => {
    const base = lod === 'base' ? await readModel('base') : null;
    for (const site of sites) {
      const { doc, decode } = base ?? (await readModel(site.node));
      const meshes = finishMeshes(doc, decode, site.node, site.materials);
      for (const [x, y, z] of site.points) {
        // The mapped probes lie on the eave. Quantization can put the ray on
        // either side. The exposed finish must still have clear depth behind it.
        const ray = new Raycaster(
          new Vector3(x, y + 0.03, z),
          new Vector3(0, -1, 0),
          0,
          0.15,
        );
        const [top, ...below] = ray.intersectObjects(meshes);
        const where = `${site.node} at ${[x, y, z].join(',')}`;
        assert.ok(top && site.exposed.includes(top.object.name), where);
        assert.ok(
          below.every(
            (hit) =>
              hit.object.name === top.object.name ||
              hit.distance - top.distance > 0.03,
          ),
          `stacked finishes at ${where}`,
        );
      }
      dispose(meshes);
    }
  });

  test(`${lod} 导出模型的农学院西段屋面与教师公寓墙面各只有一层可见饰面`, async () => {
    const base = lod === 'base' ? await readModel('base') : null;
    const found = [];
    for (const site of stacks) {
      const { doc, decode } = base ?? (await readModel(site.node));
      const meshes = finishMeshes(doc, decode, site.node, site.materials);
      for (const stack of stackedFinishes(meshes, site.box)) {
        found.push(`${site.node}: ${stack}`);
      }
      dispose(meshes);
    }
    assert.deepEqual(found, [], 'stacked finishes');
  });

  test(`${lod} 导出模型的农学院门廊上方窗格与墙面保持净距`, async () => {
    const base = lod === 'base' ? await readModel('base') : null;
    const { doc, decode } = base ?? (await readModel(porticoPanes.node));
    const meshes = finishMeshes(doc, decode, porticoPanes.node, [
      porticoPanes.wall,
      porticoPanes.pane,
    ]);
    const box = porticoPanes.box;
    const faces = { [porticoPanes.wall]: [], [porticoPanes.pane]: [] };
    for (const mesh of meshes) {
      const position = mesh.geometry.getAttribute('position');
      const index = mesh.geometry.getIndex();
      for (let i = 0; i < index.count; i += 3) {
        const points = [0, 1, 2].map((k) =>
          new Vector3().fromBufferAttribute(position, index.getX(i + k)),
        );
        const centre = points
          .reduce((sum, p) => sum.add(p), new Vector3())
          .divideScalar(3);
        if (
          centre.x < box[0] ||
          centre.x > box[3] ||
          centre.y < box[1] ||
          centre.y > box[4] ||
          centre.z < box[2] ||
          centre.z > box[5]
        ) {
          continue;
        }
        const normal = points[1]
          .clone()
          .sub(points[0])
          .cross(points[2].clone().sub(points[0]));
        if (normal.length() < 1e-9) continue;
        faces[mesh.name].push({ normal: normal.normalize(), centre });
      }
    }
    dispose(meshes);
    const wall = faces[porticoPanes.wall];
    const panes = faces[porticoPanes.pane];
    assert.ok(wall.length > 0 && panes.length > 0, 'panes above the portico');
    // The wall is one plane however its faces are wound, so the panes are
    // measured from it without regard to which way either one faces.
    const normal = wall
      .reduce((sum, face) => sum.add(face.normal), new Vector3())
      .normalize();
    const origin = wall
      .reduce((sum, face) => sum.add(face.centre), new Vector3())
      .divideScalar(wall.length);
    const parallel = panes.filter(
      (face) => Math.abs(face.normal.dot(normal)) > 0.99,
    );
    assert.ok(parallel.length > 0, 'panes parallel to the wall');
    const closest = Math.min(
      ...parallel.map((face) =>
        Math.abs(normal.dot(face.centre.clone().sub(origin))),
      ),
    );
    assert.ok(
      closest >= porticoPanes.relief - 0.01,
      `pane ${(closest * 100).toFixed(1)} cm from the wall`,
    );
  });
}
