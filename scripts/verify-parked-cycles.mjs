// Independently query the *shipped* Draco slabs with the shared wheel meshes.
// Run with node --experimental-strip-types scripts/verify-parked-cycles.mjs.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DoubleSide, Matrix4, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { streetTemplates } from '../lib/campus/streetscape.ts';
import { createPrimitiveDecoder } from './draco-geometry.mjs';
import { parkingContacts } from '../lib/campus/parking-contacts.ts';
const maskBytes = { old: 0, current: 0, marks: 0, max: 0 };
function verifyMask(g, guides, key) {
  g.computeBoundingBox();
  const { min, max } = g.boundingBox;
  const before =
    Math.ceil((max.x - min.x) * 40) * Math.ceil((max.z - min.z) * 40);
  const map = parkingContacts(g, guides);
  if (!map) return;
  // Test the UVs generated from the actual decoded slab, then check
  // wheel contacts in texture space independently of the geometry rays.
  const { width: w, height: h, data } = map.image;
  maskBytes.old += before * 4;
  maskBytes.current += data.byteLength;
  maskBytes.marks++;
  maskBytes.max = Math.max(maskBytes.max, w, h);
  assert.ok(data.length === w * h && map.generateMipmaps);
  const { position: p, uv } = g.attributes;
  const dx = p.getX(0) * 40 - uv.getX(0) * w;
  const dz = p.getZ(0) * 40 - uv.getY(0) * h;
  for (let i = 1; i < p.count; i++) {
    assert.ok(Math.abs(p.getX(i) * 40 - uv.getX(i) * w - dx) < 0.002);
    assert.ok(Math.abs(p.getZ(i) * 40 - uv.getY(i) * h - dz) < 0.002);
  }
  for (const [rows, xs, zs] of [
    [guides.cycles, [-0.51, 0.51], [0]],
    [guides.shuttles ?? [], [-1.43, 1.43], [-0.681, 0.681]],
  ]) {
    for (const [x, n, , a] of rows)
      for (const u of xs)
        for (const v of zs) {
          const i = Math.floor(
            (x + u * Math.cos(a) + v * Math.sin(a)) * 40 - dx,
          );
          const j = Math.floor(
            (-n - u * Math.sin(a) + v * Math.cos(a)) * 40 - dz,
          );
          assert.ok(
            i > 0 && i < w - 1 && j > 0 && j < h - 1 && data[j * w + i] > 148,
            key + ' missing wheel shadow ' + [x, n, i, j, data[j * w + i]],
          );
        }
  }
  for (let k = 0; k < Math.max(w, h); k++) {
    if (k < w) assert.equal(data[k] + data[(h - 1) * w + k], 0);
    if (k < h) assert.equal(data[k * w] + data[(k + 1) * w - 1], 0);
  }
  map.dispose();
}

const read = (name) =>
  JSON.parse(readFileSync('public/data/' + name + '.json'));
const bytes = readFileSync(
  process.argv[2] ?? 'public/' + read('models').fitments.url,
);
const end = 20 + bytes.readUInt32LE(12);
const doc = JSON.parse(bytes.toString('utf8', 20, end));
const decode = await createPrimitiveDecoder(doc, bytes.subarray(end + 8));
const plan = read('streetscape');
const templates = streetTemplates(plan);
const groups = templates.filter(({ name }) => name.startsWith('cycle'));
const models = groups.map(({ build }) => {
  const g = build(true);
  g.boundsTree = new MeshBVH(g);
  return g;
});
const lane = read('buildings').find((b) => b.id === 'way/759191485')
  .polygons[0][0];
const [a, b] = lane.slice(2, 4);
const length = Math.hypot(a[0] - b[0], a[1] - b[1]);
const toLane = (p) =>
  ((a[1] - b[1]) * (p.x - a[0]) - (a[0] - b[0]) * (-p.z - a[1])) / length;
const ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
const remaining = new Map(plan.cycles.map((row) => [JSON.stringify(row), row]));
const world = new Vector3();
let spacing = Infinity,
  outer = 0;
for (const node of doc.nodes) {
  if (!node.extras?.GXU_Parking) continue;
  const key = node.extras.GXU_Fitment;
  const pad = new MeshBVH(decode(doc.meshes[node.mesh].primitives[0]));
  const vehicles = [];
  const offsets = [];
  const guides = JSON.parse(node.extras.GXU_Parking);
  verifyMask(pad.geometry, guides, key);
  if (guides.shuttles) {
    assert.deepEqual(plan.shuttles, guides.shuttles);
    checkShuttles(pad);
  }
  if (!guides.cycles.length) continue;
  for (const row of guides.cycles) {
    assert(remaining.delete(JSON.stringify(row)), key + ' placement drift');
    const [x, n, z, , , kind] = row,
      geom = models[kind];
    const { matrix } = groups[kind].instances.find(
      ({ center: p }) => p.x === x && p.z === -n && p.y === z,
    );
    const feet = [new Vector3(0, Infinity, 0), new Vector3(0, Infinity, 0)];
    const p = geom.attributes.position;
    for (let j = 0; j < p.count; j++) {
      world.fromBufferAttribute(p, j).applyMatrix4(matrix);
      if (key === 'approach/dong-west') outer = Math.max(outer, toLane(world));
      if (Math.abs(Math.abs(p.getX(j)) - 0.51) > 0.08) continue;
      const foot = feet[Number(p.getX(j) > 0)];
      if (world.y < foot.y) foot.copy(world);
    }
    for (const foot of feet) {
      ray.origin.copy(foot);
      ray.origin.y += 0.1;
      const hit = pad.raycastFirst(ray, DoubleSide, 0, 0.2);
      assert(hit, key + ' off slab ' + [x, n]);
      offsets.push(foot.y - hit.point.y);
    }
    for (const other of vehicles) {
      if (Math.hypot(other.x - x, other.n - n) > 2.5) continue;
      const frame = new Matrix4().copy(matrix).invert().multiply(other.matrix);
      const info = geom.boundsTree.closestPointToGeometry(other.geom, frame);
      if (info) spacing = Math.min(spacing, info.distance);
    }
    vehicles.push({ x, n, geom, matrix });
  }
  const mm = offsets.map((d) => Math.round(d * 1e3));
  console.log(
    key,
    vehicles.length,
    'cycles, wheel contact (mm)',
    Math.min(...mm),
    Math.max(...mm),
  );
  assert(
    mm.every((q) => q >= -5 && q <= 12),
    key,
  );
}
assert.equal(remaining.size, 0);
assert(maskBytes.current < maskBytes.old * 0.115 && maskBytes.max <= 4096);
console.log('Wheel contact masks (bytes without mipmaps)', maskBytes);
const free = 7.13 - outer; // measured building line to the far edge of the service lane
console.log(
  'Minimum separation',
  spacing.toFixed(3),
  'm, Dongyuan west clear lane',
  free.toFixed(2),
  'm',
);
assert(spacing > 0.025);
assert(outer > 4 && free > 2.5);

function checkShuttles(pad) {
  const shuttles = templates.filter((t) => t.name.startsWith('shuttle'));
  const stems = [
    ...plan.trees,
    ...plan.frontage,
    ...plan.pits,
    ...plan.lamps,
  ].filter(([e, n]) => e > -290 && e < -273 && n > -1106 && n < -1065);
  for (const near of [true, false]) {
    const parked = [];
    const offsets = [];
    let gap = Infinity;
    for (const { build, instances } of shuttles) {
      const g = build(near);
      const bvh = new MeshBVH(g);
      const p = g.attributes.position;
      for (const { matrix, center } of instances) {
        const wheels = Array.from(
          { length: 4 },
          () => new Vector3(0, Infinity, 0),
        );
        for (let i = 0; i < p.count; i++) {
          if (p.getY(i) > 0.15) continue;
          const wheel =
            wheels[Number(p.getX(i) > 0) * 2 + Number(p.getZ(i) > 0)];
          world.fromBufferAttribute(p, i).applyMatrix4(matrix);
          if (world.y < wheel.y) wheel.copy(world);
        }
        for (const foot of wheels) {
          ray.origin.copy(foot);
          ray.origin.y += 0.2;
          const hit = pad.raycastFirst(ray, DoubleSide, 0, 0.4);
          assert(hit, 'shuttle misses grass at ' + foot.toArray());
          offsets.push((foot.y - hit.point.y) * 1000);
        }
        const inverse = matrix.clone().invert();
        for (const [x, n] of stems) {
          const p = new Vector3(x, center.y + 1, -n).applyMatrix4(inverse);
          const d = Math.hypot(
            Math.max(0, Math.abs(p.x) - 2.43),
            Math.max(0, Math.abs(p.z) - 1.04),
          );
          assert(d > 0.32, 'shuttle near trunk at ' + [x, n, d]);
        }
        for (const other of parked) {
          if (other.center.distanceTo(center) > 3.5) continue;
          const frame = inverse.clone().multiply(other.matrix);
          const hit = bvh.closestPointToGeometry(other.g, frame);
          if (hit) gap = Math.min(gap, hit.distance);
        }
        parked.push({ g, matrix, center });
      }
    }
    assert.equal(offsets.length, plan.shuttles.length * 4);
    console.log(
      'Shuttle',
      near ? 'near' : 'far',
      offsets.length,
      'contacts (mm)',
      Math.min(...offsets).toFixed(2),
      Math.max(...offsets).toFixed(2),
      'minimum separation',
      gap.toFixed(3),
    );
    assert(Number.isFinite(gap) && gap > 0.05);
    assert(offsets.every((q) => q >= -8 && q <= 10));
  }
}
