// Check the exported site works after independent quantization and placement.
// Run from the project root with node scripts/verify-landmark-grounds.mjs.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  DoubleSide,
  Ray,
  Vector3,
  Group,
  Mesh,
  MeshStandardMaterial,
} from 'three';
import { createCarContacts } from '../lib/campus/car-contacts.ts';
import { MeshBVH } from 'three-mesh-bvh';
import { verifyLibraryStreets } from './verify-library-streets.mjs';
import { verifyRongjiang } from './verify-rongjiang.mjs';
import { studyGrounds } from './verify-study-grounds.mjs';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const read = (name) =>
  JSON.parse(readFileSync('public/data/' + name + '.json'));
const file = readFileSync(
  process.argv[2] ?? 'public/' + read('models').fitments.url,
);
const end = file.readUInt32LE(12) + 20;
const doc = JSON.parse(file.toString('utf8', 20, end));
const decode = await createPrimitiveDecoder(doc, file.subarray(end + 8));
const objects = new Map(
  doc.nodes
    .filter((o) => o.extras?.GXU_Fitment)
    .map((o) => [o.extras.GXU_Fitment, o]),
);
assert.equal(
  objects.size,
  doc.nodes.filter((o) => o.extras?.GXU_Fitment).length,
  'Duplicate campus fitting',
);
function geometry(id) {
  const node = objects.get(id);
  assert(node, 'Missing ' + id);
  assert(
    !node.matrix && !node.scale && !node.translation && !node.rotation,
    id + ' requires a world transform',
  );
  const p = doc.meshes[node.mesh].primitives;
  assert.equal(p.length, 1, id);
  const g = decode(p[0]);
  g.name = id;
  return g;
}

const ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
function offset(bvh, x, y, z) {
  ray.origin.set(x, y + 0.05, z);
  const hit = bvh.raycastFirst(ray, DoubleSide, 0, 0.1);
  assert(hit, 'Missing seat at ' + [x, y, z]);
  return y - hit.point.y;
}

// Keep the painted court level and clear, including its narrower west end.
function checkYulinAtrium() {
  assert(!objects.has('college/yulin-stage'), 'Yulin court must remain open');
  const [floor, gallery] = ['floor', 'atrium'].map(
    (part) => new MeshBVH(geometry('college/yulin-' + part)),
  );
  const well = read('buildings').find((b) => b.id === 'relation/11970573');
  const [a, b] = well.polygons[0][1].slice(2, 4);
  const angle = Math.atan2(b[1] - a[1], b[0] - a[0]);
  const c = Math.cos(angle);
  const s = Math.sin(angle);
  function point(x, n, h) {
    return new Vector3(
      a[0] + c * x - s * n,
      well.elevation + 0.097 + h,
      -a[1] - 4.66 - s * x - c * n,
    );
  }
  for (let x = 0.5; x < 24.9; x += 0.25) {
    for (const n of [-2.8, 0, 2.8]) {
      const p = point(x, n, 0);
      assert(Math.abs(offset(floor, p.x, p.y, p.z)) < 0.004, 'Yulin floor');
    }
  }
  for (const side of [-2.56, 0, 2.56]) {
    for (const h of [0.06, 0.4, 0.9, 1.64, 2.1]) {
      const eye = point(24.8, side, h);
      const target = point(0.4, side, h);
      const line = new Ray(eye, target.clone().sub(eye).normalize());
      for (const part of [gallery, floor]) {
        assert(
          !part.raycastFirst(line, DoubleSide, 0, eye.distanceTo(target)),
          'Obstructed Yulin court',
        );
      }
    }
  }
  console.log(
    'Yulin Hall: 294 floor samples and 15 clear lines across the court',
  );
}
checkYulinAtrium();

function checkTrim(id, reference, minLift, maxLift) {
  const support =
    typeof reference === 'string'
      ? new MeshBVH(geometry(reference))
      : reference;
  const trim = geometry(id);
  const { array: p } = trim.attributes.position,
    ids = trim.index.array;
  const heights = [];
  for (let i = 0; i < ids.length; i += 3) {
    const a = 3 * ids[i],
      b = 3 * ids[i + 1],
      c = 3 * ids[i + 2];
    const at = (k) => (p[a + k] + p[b + k] + p[c + k]) / 3;
    const v = offset(support, at(0), at(1), at(2));
    heights.push(v);
  }
  assert(heights.length > 0);
  const lo = Math.min(...heights),
    hi = Math.max(...heights);
  console.log(
    id,
    heights.length,
    'faces, surface clearance mm',
    (lo * 1000).toFixed(1),
    (hi * 1000).toFixed(1),
  );
  assert(lo >= minLift && hi <= maxLift, id);
  trim.dispose();
  support.geometry.dispose();
}
checkTrim('huicui/lines', 'huicui/dropoff', 0.005, 0.022);

const plan = read('streetscape');
const matches = new Set(plan.frontage.map((r) => JSON.stringify(r)));
const stems = [];
for (const [id, node] of objects) {
  const guides = node.extras.GXU_CourtTrees;
  if (!guides) continue;
  const roots = JSON.parse(guides);
  const deck = new MeshBVH(geometry(id));
  const errors = [];
  for (const row of roots) {
    const [x, n, h, kind, y] = row;
    assert(
      matches.delete(JSON.stringify(row)),
      id + ' changed stem or duplicated placement',
    );
    assert(Number.isInteger(kind) && kind >= 0 && kind <= 2 && h > 1);
    const error = offset(deck, x, y, -n);
    errors.push(Math.abs(error));
    assert(Math.abs(error) < 0.004, id + ' trunk drift ' + error);
    stems.push([x, n, id]);
  }
  console.log(
    id,
    roots.length,
    'roots, max drift mm',
    (1000 * Math.max(...errors)).toFixed(2),
  );
  deck.geometry.dispose();
}
{
  const id = 'college/student-walk';
  const brick = new MeshBVH(geometry(id));
  const seats = JSON.parse(objects.get(id).extras.GXU_LampSeats);
  assert.equal(seats.length, 4);
  for (const anchor of seats) {
    const [x, n, h] = anchor;
    const lamps = plan.lamps.filter((a) => a[0] === x && a[1] === n);
    assert.deepEqual(lamps, [anchor]);
    assert(Math.abs(offset(brick, x, h, -n)) < 0.004, 'Floating lake post');
  }
  console.log('Student walk', seats.length, 'lamps');
  brick.geometry.dispose();
}
const rootsBySite = new Map([
  ['huicui/plaza', 7],
  ['huicui/arcade', 6],
  ['huicui/passage-beds', 5],
  ['huicui/corner-tree', 1],
  ['college/math-grounds', 7],
  ['college/ten-grounds', 2],
  ['college/one-curb', 1],
  ['college/mech-curb', 2],
  ['college/electric-detail', 14],
  ['college/food-curb', 3],
  ['college/eleven-steps', 6],
  ['college/lab-curb', 6],
  ['college/library-garden', 6],
  ['college/library-grove', 3],
  ['college/library-verge', 7],
  ['college/library-avenue', 31],
  ['college/library-south-lawn', 3],
  ['college/yulin-trees', 10],
  ['college/sports-stone', 6],
  ['college/gym-stone', 26],
  ['college/forestry-stone', 2],
  ['college/animal-stone', 5],
  ['college/agriculture-stone', 25],
  ['college/clinic-stone', 28],
  ['grounds/time-wells', 14],
  ['college/life-stone', 5],
  ['college/student-garden', 29],
  ['college/arts-trim', 4],
  ['college/arts-bank', 7],
  ['college/training-curb', 5],
  ['college/shuttle-lawn', 4],
  ['college/two-apron', 4],
  ['college/three-apron', 5],
  ['college/three-south', 4],
  ['college/computing-entrance', 9],
  ['college/network-details', 1],
  ['college/materials-east', 5],
]);
for (const [site, count] of rootsBySite) {
  assert.equal(stems.filter((r) => r[2] === site).length, count, site);
}
const others = [
  ...read('vegetation'),
  ...plan.trees,
  ...plan.wells,
  ...plan.pits,
  ...Array.from(matches, (s) => JSON.parse(s)),
  ...stems,
];
let nearest = Infinity;
for (const [x, n, id] of stems) {
  for (const row of others) {
    const d = Math.hypot(row[0] - x, row[1] - n);
    if (!d && row[2] === id) continue;
    assert(d >= 3.2, 'Trees too close at ' + [x, n, id, row.slice(0, 2), d]);
    nearest = Math.min(nearest, d);
  }
  for (const [u, v] of plan.cycles)
    assert(Math.hypot(x - u, n - v) > 1.1, id + ' bike in tree well');
}
console.log(
  'Grounded trees',
  stems.length,
  'minimum spacing m',
  nearest.toFixed(2),
);

// Check step pitch on the delivered mesh. Each balustrade base is sampled
// independently of its tread, as the two use different Draco grids.
{
  const path = new MeshBVH(geometry('college/math-path'));
  const rail = new MeshBVH(geometry('college/math-grounds'));
  const height = (mesh, x, z) => {
    ray.origin.set(x, 4, z);
    const hit = mesh.raycastFirst(ray, DoubleSide, 0, 5);
    assert(hit, 'Missing stair surface at ' + [x, z]);
    return hit.point.y;
  };
  let steps = 0;
  const errors = [];
  for (const [x, width, z0, z1, rise, n, pitch, landing] of [
    [-222.066, 5.281, 852.746 + 0.647, 857.724, 1.958, 12, 0.321, 0],
    [-270.626, 3.357, 850.012 + 0.567, 859.876, 2.397, 15, 0.449, 1.225],
  ]) {
    const base = height(path, x, z0 - 0.293);
    const interval = (rise - base) / n;
    assert(interval > 0.14 && interval < 0.17);
    for (let i = 0; i < n; i++) {
      const z = z0 + i * pitch + (i >= Math.floor(n / 2) ? landing : 0);
      const y = base + (i + 1) * interval;
      for (const off of [0, -width * 0.415, width * 0.415]) {
        for (const d of [0.04, pitch - 0.04]) {
          const at = height(path, x + off, z + d);
          assert(
            Math.abs(at - y) < 0.002,
            'Incorrect riser ' + [x, z, i, at, y],
          );
        }
      }
      for (const side of [-1, 1]) {
        // Sample clear of the round post but on its stone support.
        const at = height(rail, x + side * (width * 0.5 - 0.098), z + 0.139);
        errors.push(Math.abs(at - y - 0.146));
      }
      steps++;
    }
    assert(Math.abs(height(path, x, z1 - 0.123) - rise) < 0.002);
  }
  assert(Math.max(...errors) < 0.002);
  console.log(
    'Fifth teaching',
    steps,
    'treads and',
    errors.length,
    'rail seats, max drift mm',
    (Math.max(...errors) * 1000).toFixed(2),
  );
  path.geometry.dispose();
  rail.geometry.dispose();
}

// Sample the baked red channel through the triangles the wheels actually
// touch. A matching bounding box alone would miss a flipped UV or wrong deck.
const contacts = createCarContacts(),
  fleet = new Group(),
  masks = new Set(),
  checkedCars = new Set();
for (const { extras } of objects.values()) {
  if (!extras.GXU_CarSeats) continue;
  const owner = new Group();
  owner.userData = extras;
  fleet.add(owner);
}
const applyCars = contacts.attach(fleet, 'campus-fitments');
function verifyContact(id, rows, decks, level) {
  const group = new Group(),
    oldUVs = [];
  for (const { geometry: g } of decks) {
    // The base road deck participates in both LOD tests. Keep its
    // underlying raycast geometry pristine between the two projections.
    const pad = new Mesh(g.clone(), new MeshStandardMaterial({ name: g.name }));
    pad.userData = objects.get(g.name)?.extras ?? {};
    group.add(pad);
    oldUVs.push(g.attributes.uv?.array.slice());
  }
  const shared = level !== 'both';
  const apply = shared
    ? contacts.attach(group, level === 'far' ? 'base' : 'chunk-n2-n3')
    : applyCars;
  const local = group.children.map((pad, i) => {
    apply(pad);
    assert.deepEqual(pad.geometry.attributes.uv?.array, oldUVs[i]);
    const tex = pad.material.aoMap;
    assert.ok(tex?.channel === 1 && tex.generateMipmaps, id);
    masks.add(tex);
    const { width: w, height: h, data } = tex.image;
    const { position, uv1 } = pad.geometry.attributes;
    const du = uv1.getX(0) * w - 20 * position.getX(0),
      dv = uv1.getY(0) * h - 20 * position.getZ(0);
    for (let j = 1; j < position.count; j++) {
      assert(Math.abs(uv1.getX(j) * w - position.getX(j) * 20 - du) < 0.002);
      assert(Math.abs(uv1.getY(j) * h - position.getZ(j) * 20 - dv) < 0.002);
    }
    for (let j = 0; j < w; j++)
      assert.equal(data[j] + data[(h - 1) * w + j], 510, id);
    for (let j = 0; j < h; j++)
      assert.equal(data[j * w] + data[(j + 1) * w - 1], 510, id);
    return (x, n) =>
      data[Math.floor(dv - n * 20) * w + Math.floor(du + x * 20)];
  });
  if (shared) {
    const t = group.children[0].material.aoMap;
    assert(group.children.every((p) => p.material.aoMap === t));
    contacts.setVisible(false);
    assert(t.image.data.every((v) => v === 255));
    contacts.setVisible(true);
  }
  for (const wheels of rows)
    for (const [x, n] of wheels) {
      for (const sample of local)
        assert(
          sample(x, n) < 22,
          id + ' contact lost at ' + [x, n, sample(x, n)],
        );
      checkedCars.add(id + '/' + wheels[0]);
    }
}

// Check the actual tire treads after Draco quantization. Each tire has two
// contact vertices on opposing shoulders. A centre-only ray can miss twist.
function verifyTyres(id, expected, decks, level = 'both') {
  const seats = JSON.parse(objects.get(id).extras.GXU_CarSeats);
  assert.equal(seats.length, expected, id);
  verifyContact(id, seats, decks, level);
  const positions = geometry(id).attributes.position;
  const offsets = [],
    directions = [];
  for (const wheels of seats) {
    assert.equal(wheels.length, 4);
    const [a, b, , d] = wheels;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    assert(Math.abs(length - 2.664) < 0.001);
    assert(Math.abs(Math.hypot(d[0] - b[0], d[1] - b[1]) - 1.536) < 0.001);
    const ux = (b[0] - a[0]) / length,
      un = (b[1] - a[1]) / length;
    directions.push({ x: (a[0] + d[0]) / 2, n: (a[1] + d[1]) / 2, ux, un });
    for (const [x, n, h] of wheels) {
      const tracks = new Set();
      for (let k = 0; k < positions.count; k++) {
        const px = positions.getX(k),
          y = positions.getY(k),
          z = positions.getZ(k);
        if (Math.abs(y - h) > 0.019 || Math.hypot(px - x, z + n) > 0.072)
          continue;
        const d = (px - x) * un + (z + n) * ux;
        if (Math.abs(Math.abs(d) - 0.055) > 0.0015) continue;
        ray.origin.set(px, y + 0.068, z);
        const hits = decks
          .map((deck) => deck.raycastFirst(ray, DoubleSide, 0, 0.136))
          .filter(Boolean);
        assert(hits.length, id + ' tread off deck at ' + [px, y, z]);
        offsets.push(y - Math.max(...hits.map((hit) => hit.point.y)));
        tracks.add(Math.sign(d));
      }
      assert.equal(tracks.size, 2, id + ' missing tire at ' + [x, n, h]);
    }
  }
  for (let i = 0; i < directions.length; i++) {
    const a = directions[i];
    const axes = (u) => [
      [u.ux, u.un],
      [u.un, -u.ux],
    ];
    for (const b of directions.slice(i + 1)) {
      const gap = Math.max(
        ...[...axes(a), ...axes(b)].map(([dx, dn]) => {
          const halfLength = (t) =>
            2.39 * Math.abs(t.ux * dx + t.un * dn) +
            1.072 * Math.abs(t.un * dx - t.ux * dn);
          return (
            Math.abs((a.x - b.x) * dx + (a.n - b.n) * dn) -
            halfLength(a) -
            halfLength(b)
          );
        }),
      );
      assert(gap > 0.09, id + ' cars too close ' + gap);
    }
    for (const [x, n] of [...others, ...plan.lamps, ...plan.cycles]) {
      const forward = Math.abs((x - a.x) * a.ux + (n - a.n) * a.un);
      const side = Math.abs((x - a.x) * a.un - (n - a.n) * a.ux);
      assert(side > 1.344 || forward > 2.794, id + ' obstructed by ' + [x, n]);
    }
  }
  const mm = offsets.map((q) => Math.round(1000 * q));
  console.log(
    id,
    level,
    seats.length,
    'cars, tread offsets (mm)',
    Math.min(...mm),
    Math.max(...mm),
  );
  assert(
    mm.every((v) => v >= -5 && v <= 9),
    id,
  );
}
checkTrim('college/four-lines', 'college/four-curb', 0.007, 0.021);
verifyTyres('college/five-cars', 1, [
  new MeshBVH(geometry('college/five-shoulder')),
]);
checkTrim('college/math-inlays', 'college/math-pavers', 0.006, 0.018);
verifyTyres('college/shuttle-cars', 3, [
  new MeshBVH(geometry('college/shuttle-lawn')),
]);
verifyTyres('college/training-cars', 8, [
  new MeshBVH(geometry('college/training-square')),
]);
verifyTyres('college/sports-cars', 1, [
  new MeshBVH(geometry('college/sports-walk')),
]);
verifyTyres('college/gym-cars', 2, [new MeshBVH(geometry('college/gym-west'))]);
verifyTyres('college/gym-south-cars', 3, [
  new MeshBVH(geometry('college/gym-plaza')),
]);
verifyTyres('college/animal-cars', 4, [
  new MeshBVH(geometry('college/animal-walk')),
]);
verifyTyres('college/student-cars', 7, [
  new MeshBVH(geometry('college/student-bays')),
]);
verifyTyres('college/agriculture-cars', 24, [
  new MeshBVH(geometry('college/agriculture-walk')),
]);
verifyTyres('college/clinic-cars', 2, [
  new MeshBVH(geometry('college/clinic-walk')),
]);
verifyTyres('college/life-cars', 5, [
  new MeshBVH(geometry('college/life-walk')),
]);
verifyTyres('college/yulin-cars', 7, [
  new MeshBVH(geometry('college/yulin-pavers')),
]);
checkTrim('college/yulin-pavers', 'college/yulin-drive', 0.024, 0.03);
verifyTyres('college/arts-cars', 5, [
  new MeshBVH(geometry('college/arts-plaza')),
]);
verifyTyres('college/electric-cars', 5, [
  new MeshBVH(geometry('college/electric-plaza')),
]);
verifyTyres('college/lab-cars', 7, [
  new MeshBVH(geometry('college/lab-square')),
]);
verifyTyres('college/food-cars', 3, [
  new MeshBVH(geometry('college/food-court')),
]);
verifyTyres('college/one-cars', 2, [new MeshBVH(geometry('college/one-walk'))]);
verifyTyres('college/three-cars', 4, [
  new MeshBVH(geometry('college/three-walk')),
]);
verifyTyres('college/ten-cars', 2, [
  new MeshBVH(geometry('college/ten-paving')),
]);
verifyTyres('college/library-cars', 3, [
  new MeshBVH(geometry('college/library-bays')),
]);
verifyTyres('college/math-cars', 5, [
  new MeshBVH(geometry('college/math-pavers')),
]);
verifyTyres('huicui/news-cars', 2, [new MeshBVH(geometry('huicui/passage'))]);
verifyTyres('college/computing-cars', 3, [
  new MeshBVH(geometry('college/computing-pavers')),
]);

// The two outdoor flights on Teaching Eleven have different bottom
// levels. Follow the actual entrances and toe heights of the compressed GLB.
{
  const b = read('buildings').find((o) => o.id === 'way/759170266');
  // The porch receives the light pools. The four storeys of vertical
  // grilles above it must remain independent of the pavement projection.
  for (const [key, name] of [
    ['steps', 'campusPavement'],
    ['lights', 'campusGardenLamp'],
    ['frame', 'campusFitment'],
  ]) {
    const m = doc.meshes[objects.get('college/eleven-' + key).mesh];
    assert.equal(doc.materials[m.primitives[0].material].name, name, key);
  }
  const stair = new MeshBVH(geometry('college/eleven-steps'));
  const walk = new MeshBVH(geometry('college/eleven-walk'));
  const h = (id, u, v, surface = stair) => {
    const e = b.form.entrances.find((entry) => entry.id === id);
    const a = (e.bearing * Math.PI) / 180;
    const c = Math.cos(a),
      s = Math.sin(a);
    ray.origin.set(
      e.center[0] + c * u + s * v,
      6.11,
      -e.center[1] + s * u - c * v,
    );
    const hit = surface.raycastFirst(ray, DoubleSide, 0, 3);
    assert(hit, 'Missing Teaching 11 surface ' + [id, u, v]);
    return hit.point.y;
  };
  for (const id of ['east', 'north']) {
    for (const u of [-0.49, 0, 0.49])
      assert(Math.abs(h(id, u, 0.191) - 5.75) < 0.006, id);
  }
  for (const sign of [-1, 1]) {
    const n = sign === 1 ? 7 : 6;
    const a = sign * (1.587 + (n - 1) * 0.308);
    let prev = h('east', a, 0.816, walk);
    for (let i = 1; i <= n; i++) {
      const next = h('east', a - sign * (i - 0.5) * 0.308, 0.816);
      assert(
        next - prev > 0.112 && next - prev < 0.223,
        'east door riser ' + [prev, next],
      );
      prev = next;
    }
    for (let i = 0; i < 10; i++) {
      const d = 0.783 + (i + 0.5) * 0.287;
      const p = h('north', sign, d);
      const rise = p - (i === 9 ? 3.77 : h('north', sign, d + 0.287));
      assert(rise > 0.15 && rise < 0.207, 'north stair ' + [sign, i, rise]);
    }
  }
  let prev = h('north', 0, 0.79);
  for (let i = 1; i <= 30; i++) {
    const next = h('north', 0, 0.79 + i * 0.1);
    assert(
      prev - next > 0.052 && prev - next < 0.078,
      'North push strip ' + [prev, next],
    );
    prev = next;
  }
  console.log(
    'Teaching Eleven raised entrances, push strip, east and north flights verified',
  );
  stair.geometry.dispose();
  walk.geometry.dispose();
}

// The red footway is higher than the toe at Teaching One. Check each
// station of the ramp, both shallow treads, and the recessed landing.
{
  const walk = new MeshBVH(geometry('college/one-walk'));
  const west = new MeshBVH(geometry('college/one-entry'));
  const h = (mesh, x, south) => {
    ray.origin.set(x, 5.42, south);
    const hit = mesh.raycastFirst(ray, DoubleSide, 0, 3);
    assert(hit, 'Teaching 1 west surface ' + [x, south]);
    return hit.point.y;
  };
  for (const n of [937.19, 938.2, 939.21]) {
    let previous = h(walk, -287.97, n);
    for (let k = 1; k <= 18; k++) {
      const now = h(walk, -287.97 + k * 0.21, n);
      assert(
        Math.abs(now - previous) < 0.037,
        'Teaching 1 west grade ' + [n, k, previous, now],
      );
      previous = now;
    }
    for (const x of [-283.969, -283.66]) {
      const step = h(west, x, n);
      assert(
        step - previous > 0.082 && step - previous < 0.14,
        'Teaching 1 west tread ' + [x, n, step - previous],
      );
      previous = step;
    }
    assert(Math.abs(h(west, -282.62, n) - previous) < 0.007);
  }
  console.log('Teaching 1 west approach and both risers seated');
  west.geometry.dispose();
  walk.geometry.dispose();
}

// The east porch spans the inside of a curve. Follow all six leaves and
// both routes around the green on the *decoded* slab.
{
  const surface = new MeshBVH(geometry('college/food-court'));
  const grade = (x, s) => {
    ray.origin.set(x, 4, s);
    const hit = surface.raycastFirst(ray, DoubleSide, 0, 4);
    assert(hit, 'Food court gap at ' + [x, s]);
    return hit.point.y;
  };
  for (let i = 0; i < 6; i++) {
    const s = 1105 + (i - 2.5) * 1.46;
    let z = grade(-571.89, s);
    assert(Math.abs(z - 0.391) < 0.012);
    for (let j = 1; j <= 44; j++) {
      const here = grade(-571.89 + 0.2 * j, s);
      const rise = here - z;
      assert(rise > 0.008 && rise < 0.021, 'East porch rise ' + [i, j, rise]);
      z = here;
    }
  }
  for (const x of [-590.27, -589.82, -573, -571.58]) {
    let z = grade(x, 1076.51);
    for (let j = 1; j <= 86; j++) {
      const h = grade(x, 1076.51 - 0.204 * j);
      assert(
        Math.abs(h - z) < 0.046,
        'Abrupt change at garden ' + [x, j, z, h],
      );
      z = h;
    }
  }
  console.log(
    'Food engineering: six door approaches and two garden paths clear',
  );
  surface.geometry.dispose();
}

// Electrical: the south-east door previously opened onto turf. Verify the
// full width of its central pair of leaves down to the edge of the street.
{
  const surface = new MeshBVH(geometry('college/electric-plaza'));
  for (const x of [-315.32, -314.35, -313.38]) {
    let z = 1.92;
    for (let i = 0; i <= 72; i++) {
      const s = 824.875 + 0.25 * i;
      ray.origin.set(x, 2.6, s);
      const hit = surface.raycastFirst(ray, DoubleSide, 0, 1);
      assert(
        hit && Math.abs(hit.point.y - z) < 0.018,
        'Electrical entry grade ' + [x, s, z],
      );
      z = hit.point.y;
    }
    for (const [e, n] of [
      ...plan.cycles,
      ...plan.frontage,
      ...plan.trees,
      ...plan.lamps,
    ]) {
      assert(
        n > -824.78 || n < -843 || Math.abs(e - x) > 0.96,
        'Electrical entrance obstructed',
      );
    }
  }
  console.log('Electrical east entrance clear across both leaves');
  surface.geometry.dispose();
}

// The two entrances at Yulin have different street grades. Probe across
// the width from the lower step to the drive, including the uphill end.
{
  const apron = new MeshBVH(geometry('college/yulin-drive'));
  const stone = new MeshBVH(geometry('college/yulin-trees'));
  const { form, elevation } = read('buildings').find(
    (b) => b.id === 'relation/11970573',
  );
  const rises = [];
  for (const [edge, t, lower] of [
    [2, 0.655, 0.185],
    [6, 0.305, 0.163],
  ]) {
    const { start, end } = form.facades.find((f) => f.edge === edge && !f.ring);
    const [cx, cn] = start.map((s, i) => s + t * (end[i] - s));
    for (const du of [-2.397, -1.37, -0.472, 0.472, 1.37, 2.397]) {
      const u = cx + du;
      for (const [v, h] of [
        [0.28, lower],
        [-0.37, 0.304],
      ]) {
        assert(
          Math.abs(offset(stone, u, elevation + h, v - cn)) < 0.002,
          'Yulin step or landing shifted',
        );
      }
      let last;
      for (let i = 0; i <= 60; i++) {
        const v = 0.504 + ((821.662 + cn - 0.504) * i) / 60;
        ray.origin.set(u, 4.67, v - cn);
        const hit = apron.raycastFirst(ray, DoubleSide, 0, 2.2);
        assert(hit, 'Unpaved Yulin entrance ' + [u, v - cn]);
        if (last === undefined) rises.push(elevation + lower - hit.point.y);
        else
          assert(
            Math.abs(last - hit.point.y) < 0.045,
            'Break on Yulin approach ' + [u, v - cn],
          );
        last = hit.point.y;
      }
    }
  }
  assert(
    Math.min(...rises) > 0.05 && Math.max(...rises) < 0.168,
    'Yulin lower risers ' + rises,
  );
  for (const n of [796.52, 797.52, 798.52]) {
    ray.origin.set(-125.55, 3.1, n);
    const side = stone.raycastFirst(ray, DoubleSide, 0, 0.51);
    assert(
      side && side.point.y < 2.941 && side.point.y > 2.828,
      'Yulin west access',
    );
  }
  console.log(
    'Yulin Hall',
    rises.length,
    'cross sections. Lower risers (mm)',
    Math.round(1000 * Math.min(...rises)),
    Math.round(1000 * Math.max(...rises)),
  );
  for (const bvh of [stone, apron]) bvh.geometry.dispose();
}

// Junwu: two independent height breaks. Sample the three full-width
// treads and the accessible apron immediately outside the tiled return.
{
  const walk = new MeshBVH(geometry('college/junwu-walk'));
  const trim = new MeshBVH(geometry('college/junwu-steps'));
  const facade = new MeshBVH(geometry('college/junwu-gallery'));
  const h = (mesh, x, n) => {
    ray.origin.set(x, 5.03, n);
    const hit = mesh.raycastFirst(ray, DoubleSide, 0, 3);
    assert(hit, 'Junwu entrance off paving ' + [x, n]);
    return hit.point.y;
  };
  for (const x of [-281.84, -269.54, -254.84, -244.415]) {
    let y = h(walk, x, 964.819);
    for (const n of [965.146, 965.449, 965.785]) {
      const step = h(trim, x, n);
      assert(
        step - y > 0.115 && step - y < 0.158,
        'Junwu gallery rise ' + [x, n, step - y],
      );
      y = step;
    }
    assert(Math.abs(y - 4.206) < 0.004);
  }
  for (const n of [969.936, 970.557, 971.167]) {
    let z = h(trim, -206.428, n);
    for (let i = 0; i < 57; i++) {
      const next = h(walk, -205.955 + i * 0.292, n);
      assert(
        Math.abs(next - z) < 0.035,
        'Junwu east landing ' + [n, i, z, next],
      );
      z = next;
    }
    for (const [x, y] of plan.cycles)
      assert(
        x < -207 || x > -199.76 || Math.abs(y + n) > 0.98,
        'Junwu doorway blocked',
      );
  }
  const p = facade.geometry.getAttribute('position');
  let letters = 0;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i),
      n = p.getZ(i),
      h = p.getY(i);
    assert(
      x >= -283 && x <= -192.58 && n >= 965.19 && n <= 982.29,
      'Off Junwu facade',
    );
    if (
      Math.abs(x + 264.75) < 0.16 &&
      n < 965.819 &&
      n > 965.79 &&
      h > 5.42 &&
      h < 7.37
    )
      letters++;
  }
  assert(letters > 120, 'Junwu plaque has no raised lettering');
  console.log('Junwu gallery steps, east approach and plaque', letters);
  for (const bvh of [walk, trim, facade]) bvh.geometry.dispose();
}

// The two kerbs meet obliquely. Probe the road-side edge between the
// paving vertices as well as at the turn. A diagonal gap can otherwise pass
// a check on individual corners against the soil underneath it.
{
  const deck = new MeshBVH(geometry('college/training-square'));
  const top = (x, south) => {
    ray.origin.set(x, 2.31, south);
    const hit = deck.raycastFirst(ray, DoubleSide, 0, 1.67);
    assert(hit, 'Training terrace seam ' + [x, south]);
    return hit.point.y;
  };
  for (let x = -275.283; x < -218.55; x += 0.0625) {
    const south =
      1036.974 - (x + 261.205) * (x < -261.205 ? 0.445637 : 0.088837);
    const a = top(x, south),
      b = top(x, south + 0.107);
    assert(
      Math.abs(a - b) < 0.027 && a > 1.5 && a < 1.8,
      'North edge ' + [x, a, b],
    );
  }
  for (let south = 1043.39; south < 1057.67; south += 0.061) {
    const x = -275.315 + (south - 1043.5) * 0.02465;
    assert(
      Math.abs(top(x, south) - top(x + 0.181, south)) < 0.036,
      'West edge ' + south,
    );
  }
  for (const x of [-228.295, -226.98, -225.645]) {
    const y = top(x, 1042.494);
    assert(Math.abs(y - 1.36) < 0.026, 'Training shutter toe ' + [x, y]);
  }
  deck.geometry.dispose();
  console.log('Training yard kerb returns and shutter ramp seated');
}

// One site, two unequal entries. The west footway descends into the
// passage while the south forecourt ends against three stone risers.
{
  const walk = new MeshBVH(geometry('college/mech-walk'));
  const trim = new MeshBVH(geometry('college/mech-entry'));
  const h = (mesh, x, south) => {
    ray.origin.set(x, 3.201, south);
    const hit = mesh.raycastFirst(ray, DoubleSide, 0, 2);
    assert(hit, 'Mechanical threshold ' + [x, south]);
    return hit.point.y;
  };
  const sill = 2.41022;
  for (const n of [1013.75, 1015, 1016.25]) {
    let last = h(walk, -286.926, n);
    assert(last - sill > 0.14 && last - sill < 0.26);
    for (let i = 1; i <= 16; i++) {
      const next = h(walk, -286.926 + 0.21 * i, n);
      assert(
        next <= last + 0.002 && last - next < 0.019,
        'Mechanical west grade ' + [n, i, last, next],
      );
      last = next;
    }
    assert(Math.abs(last - sill) < 0.006, 'Mechanical west sill ' + last);
  }
  for (const x of [-272.82, -269.1, -266.02, -263.39]) {
    let last = 1.747;
    for (let i = 0; i < 3; i++) {
      const lip = h(trim, x, 1029.053 - i * 0.36);
      assert(
        Math.abs(lip - last - 0.173333) < 0.008,
        'Mechanical south riser ' + [i, x, lip, last],
      );
      last = lip;
    }
  }
  console.log('Mechanical west ramp and three south stone nosings seated');
  walk.geometry.dispose();
  trim.geometry.dispose();
}

// The red house has its own two storeys, hipped roof and west doorway.
// Check the seats from below, so a floating block cannot pass just because
// its upper surface sits at the intended elevation.
{
  const house = new MeshBVH(geometry('college/red-house'));
  const path = new MeshBVH(geometry('college/red-house-walk'));
  const door = new MeshBVH(geometry('college/red-house-entry'));
  const data = read('buildings').find((b) => b.id === 'way/759132932');
  const up = new Ray(new Vector3(), new Vector3(0, 1, 0));
  function buried(mesh, x, z) {
    ray.origin.set(x, 6, z);
    up.origin.set(x, 1, z);
    const road = path.raycastFirst(ray, DoubleSide);
    const foot = mesh.raycastFirst(up, DoubleSide);
    assert(
      road && foot && foot.point.y < road.point.y - 0.01,
      'unsupported base ' + [x, z],
    );
  }
  for (const dz of [-1.121, 1.121]) buried(door, -130.805, 729.313 + dz);
  for (const z of [725.2, 731, 734.55]) buried(house, -73.812, z);
  const roof = data.form.roof.geometry.vertices;
  const ridge = data.elevation + data.height + data.form.roof.rise;
  for (let i = 0; i <= 20; i++) {
    const u = i / 20;
    const [a, b] = [roof[2], roof[3]];
    ray.origin.set(
      a[0] + (b[0] - a[0]) * u,
      ridge + 1,
      -a[1] - (b[1] - a[1]) * u,
    );
    const hit = house.raycastFirst(ray, DoubleSide);
    assert(
      hit && hit.point.y > ridge + 0.1 && hit.point.y < ridge + 0.4,
      'missing ridge ' + i,
    );
  }
  for (const item of [path, house, door]) item.geometry.dispose();
  console.log(
    'Red house: both planter seats, low east wall and 21 ridge stations',
  );
}

// Each step at the east doors has its own stone finish, laid over the
// original flight. Test the two LODs, including both ends of the landing.
function hallSteps(support) {
  const {
    bounds: [w, s, e, n],
    elevation: y,
  } = read('buildings').find((b) => b.landmark === 'huixue');
  const front = (w + e) / 2 + (e - w) * 0.46,
    z = -(s + n) / 2;
  const width = n - s,
    halfStair = (width * 0.395 + 3) / 2;
  const stone = new MeshBVH(geometry('huixue/hall-east-stone'));
  const metal = new MeshBVH(geometry('huixue/hall-bronze'));
  const lamps = new MeshBVH(geometry('huixue/hall-east-lights'));
  const gaps = [];
  for (let i = 0; i < 20; i++) {
    const edge = front + 12 - i * 0.5 - (i >= 10 ? 2 : 0);
    const height = y + 0.15 * (i + 1);
    for (const depth of i === 9 ? [0.31, 0.9, 1.45, 2.25] : [0.31]) {
      for (let j = 0; j < 18; j++) {
        const dz = halfStair * ((j + 0.5) / 9 - 1);
        const base = offset(support, edge - depth, height, z + dz);
        const cap = offset(stone, edge - depth, height, z + dz);
        gaps.push(base - cap);
      }
    }
  }
  assert(
    Math.min(...gaps) > 0.006 && Math.max(...gaps) < 0.014,
    'step lift ' + [Math.min(...gaps), Math.max(...gaps)],
  );
  const bay = (width * 0.215) / 7;
  for (let i = -3; i <= 3; i++) {
    const line = z + bay * i;
    for (const side of [-1, 1]) {
      const grip = line + side * (bay * 0.23 - 0.39);
      assert(Math.abs(offset(metal, front - 3.7, y + 5.7155, grip)) < 0.003);
    }
    for (const x of [-3.159, -0.667]) {
      assert(Math.abs(offset(lamps, front + x, y + 15.2165, line)) < 0.003);
    }
  }
  for (const sign of [-1, 1]) {
    const line = z + sign * (halfStair + 0.131);
    const x = front + 3.688;
    assert(Math.abs(offset(support, x, y + 3.26, line)) < 0.004);
    for (const dx of [-0.512, 0.512]) {
      assert(Math.abs(offset(lamps, x + dx, y + 6.3985, line)) < 0.003);
    }
  }
  console.log(
    'Huixue Hall',
    gaps.length,
    'stone samples, 14 handles, 18 lights',
  );
  for (const bvh of [support, stone, metal, lamps]) bvh.geometry.dispose();
}

// Probe the original granite mesh and the independently compressed nosings.
// Cover both wings and the centre so the new plaza cannot bury a riser.
function laboratorySteps(support) {
  const {
    bounds: [w, s, e, n],
    elevation,
  } = read('buildings').find((b) => b.landmark === 'laboratory');
  const x = (w + e) / 2,
    z = -(s + n) / 2,
    stair = (n - s) * 0.35 + 4.7,
    level = elevation + 1.8;
  const paving = new MeshBVH(geometry('college/lab-square'));
  const trim = new MeshBVH(geometry('college/lab-entrance'));
  const lights = new MeshBVH(geometry('college/lab-lights'));
  const edgeGap = [];
  function face(u, at, h) {
    const base = offset(support, x + u, h, at);
    assert(Math.abs(base) < 0.005, 'Laboratory granite ' + [u, at, h, base]);
    edgeGap.push(base - offset(trim, x + u, h, at));
  }
  for (const u of [-20.08, -15, -7, 0, 7, 15, 20.08]) {
    const foot = z - stair - 8.19;
    const dz = offset(paving, x + u, 2.204, foot - 0.21);
    const rise = level - 20 * 0.158 - 2.204 + dz;
    assert(rise > 0.061 && rise < 0.175, 'First north riser ' + [u, rise]);
    for (let i = 0; i < 21; i++)
      face(u, z - stair - (i + 1) * 0.39 + 0.046, level - i * 0.158);
    if (u === 0) continue;
    for (const [count, run, start, low] of [
      [4, 0.8, 9, 0],
      [8, 0.6, 4.8, 0.6],
    ])
      for (let i = 0; i < count; i++)
        face(
          u,
          z + stair + start - i * run - 0.077,
          elevation + low + (i + 1) * 0.15,
        );
  }
  assert(Math.min(...edgeGap) > 0.004 && Math.max(...edgeGap) < 0.014);
  for (const side of [-1, 1])
    for (const d of [-1, 1]) {
      const x1 = x + side * (12.85 - 0.329);
      assert(
        Math.abs(offset(lights, x1, level + 3.7565, z + d * 1.245)) < 0.003,
      );
      assert(Math.abs(offset(support, x1, level, z + d * 1.245)) < 0.004);
    }
  for (const o of [paving, trim, support, lights]) o.geometry.dispose();
  console.log(
    'Comprehensive Laboratory',
    edgeGap.length,
    'tread edges, two threshold lights per doorway',
  );
}

// Test the exported north portico in its own rotated frame. The pillars stand
// between the flights. Behind each door there must be clear space through
// the old solid shell, right up to the inner glazing line.
function libraryEntrance(parts) {
  const {
    elevation,
    architecture: {
      origin: [x, n],
      angle,
      northEntry: spec,
    },
  } = read('buildings').find((b) => b.landmark === 'library');
  const c = Math.cos(angle),
    s = Math.sin(angle);
  function at(u, v, h) {
    u += spec.centerX;
    return new Vector3(x + c * u - s * v, elevation + h, -n - s * u - c * v);
  }
  const errors = [];
  function seat(key, u, v, h) {
    const p = at(u, v, h);
    const d = offset(parts.get(key), p.x, p.y, p.z);
    errors.push(Math.abs(d));
    assert(Math.abs(d) < 0.004, [key, u, v, h, d].join(' '));
  }
  for (const u of [-9.9, -6.72, -2.24, 0, 2.24, 6.72, 9.9]) {
    for (let i = 0; i < 8; i++)
      seat('libraryTread', u, 41.43 - i * 0.35 - 0.13, 0.15 * (i + 1));
    for (let i = 0; i < 6; i++)
      seat('libraryLanding', u, 36.26 - i * 0.35 - 0.13, 1.2 + 0.15 * (i + 1));
  }
  for (const side of [-1, 1]) {
    for (let i = 1; i <= 4; i++)
      seat(
        i < 3 ? 'libraryTread' : 'libraryLanding',
        side * i * 4.48,
        37.89,
        i < 3 ? 1.2 : 2.1,
      );
    seat('libraryLanding', side * 4.48, 31.55, 2.1);
  }
  for (let i = 0; i < 6; i++) {
    const u = (i - 2.5) * 1.1;
    const look = new Ray(at(u, 28.6, 3.61), new Vector3(s, 0, c));
    const hit = parts.get('libraryDoorPane').raycastFirst(look, DoubleSide);
    assert(
      hit && hit.distance > 1.17 && hit.distance < 1.29,
      'Missing sliding door ' + i,
    );
    for (const key of [
      'libraryTile',
      'libraryAshlar',
      'libraryStone',
      'libraryMullion',
      'libraryRibbon',
    ]) {
      assert(
        !parts.get(key).raycastFirst(look, DoubleSide, 0, 7.8),
        key + ' obstructs door ' + i,
      );
    }
    seat('libraryLanding', u, 27.84, 2.1);
    seat('libraryLanding', u, 26.82, 2.1);
  }
  console.log(
    'Library north portico',
    errors.length,
    'seats, six glazed leaves, max drift mm',
    (1000 * Math.max(...errors)).toFixed(2),
  );
  // A former four-metre void between the old steps and the south doors
  // was invisible in frontal views. Follow the flat landing right across.
  errors.length = 0;
  const cx = 1.8 - spec.centerX;
  for (const u of [-13.1, -8.5, -5.5, -1.7, 0, 1.7, 5.5, 8.5, 13.1]) {
    for (let i = 0; i < 12; i++) {
      seat('libraryTread', cx + u, -45.3 + 0.395 * i + 0.102, 0.12 * (i + 1));
    }
    for (let i = 0; i < 86; i++) {
      const v = -40.83 + i * 0.105;
      if (Math.abs(u) > 9.5 && v > -38.8) break;
      seat('libraryTread', cx + u, v, 1.44);
    }
  }
  for (const side of [-1, 1]) {
    for (const u of [4.59, 9.39, 14.2, 19]) {
      seat('libraryTread', cx + side * u, -39.95, u > 18 ? 0 : 1.44);
    }
  }
  for (let i = 0; i < 4; i++) {
    const u = cx + (i - 1.5) * 1.215;
    const look = new Ray(at(u, -34, 3.03), new Vector3(-s, 0, -c));
    const hit = parts.get('libraryDoorPane').raycastFirst(look, DoubleSide);
    assert(
      hit && hit.distance > 2.1 && hit.distance < 2.23,
      'Missing south door ' + i,
    );
    for (const key of [
      'libraryTile',
      'libraryLobbyGlass',
      'libraryAshlar',
      'libraryMullion',
    ]) {
      assert(
        !parts.get(key).raycastFirst(look, DoubleSide, 0, 7.12),
        key + ' obstructs south door ' + i,
      );
    }
    seat('libraryLanding', u, -31.28, 1.44);
  }
  console.log(
    'Library south approach',
    errors.length,
    'samples through both landings, max drift mm',
    (1000 * Math.max(...errors)).toFixed(2),
  );
  // Independent Draco grids for the upper stripe and original slabs.
  // Verify the painted patch itself as well as the wheel contact positions.
  for (const suffix of ['sw', 'se']) {
    const id = 'college/library-' + suffix;
    const support = parts.get('libraryTread');
    const strip = geometry(id);
    const p = strip.attributes.position;
    const heights = [];
    for (let i = 0; i < strip.index.count; i += 3) {
      const centre = new Vector3();
      for (let j = 0; j < 3; j++)
        centre.add(
          new Vector3().fromBufferAttribute(p, strip.index.getX(i + j)),
        );
      centre.multiplyScalar(1 / 3);
      heights.push(offset(support, centre.x, centre.y, centre.z));
    }
    const target = 0.022;
    assert(
      heights.length >= 2 && heights.every((h) => Math.abs(h - target) < 0.004),
      id + ' slope',
    );
    strip.dispose();
  }
  for (const mesh of parts.values()) mesh.geometry.dispose();
}

// Follow the bridge through the original join and across the widened east
// lane. Check the road surface in both LODs and the landings on either side.
function studentDrive(bridge) {
  const lane = new MeshBVH(geometry('college/student-asphalt'));
  const landing = new MeshBVH(geometry('college/student-fan'));
  const curb = new MeshBVH(geometry('college/student-curb'));
  function top(x, n, surfaces) {
    ray.origin.set(x, 6, -n);
    const y = Math.max(
      ...surfaces.map(
        (s) => s.raycastFirst(ray, DoubleSide)?.point.y ?? -Infinity,
      ),
    );
    assert(Number.isFinite(y), 'East drive opening at ' + [x, n]);
    return y;
  }
  let count = 0;
  let rise = 0;
  for (const offset of [-1.75, 0, 1.75]) {
    let previous;
    for (let i = 0; i <= 176; i++) {
      const n = -3 + i / 8;
      const x = 340.9 + (n + 5.6) * (2.7 / 17.1) + offset;
      const height = top(x, n, [bridge, lane]);
      if (i) rise = Math.max(rise, Math.abs(previous - height));
      previous = height;
      count++;
    }
  }
  assert(rise < 0.06, 'Bridge to service drive step ' + rise);
  for (const n of [45.5, 46.7, 47.8]) {
    let prev = top(339.4, n, [landing]);
    for (let i = 1; i <= 130; i++) {
      const x = 339.4 + i / 10;
      const y = top(x, n, [landing, lane, curb]);
      assert(Math.abs(y - prev) < 0.05, 'Crossing edge ' + [x, n, prev, y]);
      prev = y;
      count++;
    }
  }
  for (const bvh of [landing, lane, curb]) bvh.geometry.dispose();
  console.log(
    'Student east access',
    count,
    'samples, bridge transition max mm',
    Math.round(rise * 1000),
  );
}

// Test the five real glass-to-paving joints after each independent Draco pass.
// The original grass bank cuts across the low end of the stair. Check
// the sloping nosings against the decoded terrain and the granite apron.
function studentNorth({ grass, walk, asphalt, curb, verge }) {
  // No old shoulder panels in the walking lane around the tower.
  const aisle = new Ray(new Vector3(239.9, 3.86, -50.12), new Vector3());
  for (let i = 0; i < 180; i++) {
    const angle = (i * Math.PI) / 90;
    aisle.direction.set(Math.cos(angle), 0, Math.sin(angle));
    assert(
      !verge.raycastFirst(aisle, DoubleSide, 1.89, 5.5),
      'Tower floor obstruction ' + i,
    );
  }
  verge.geometry.dispose();
  const floor = new MeshBVH(geometry('college/student-floor'));
  const paving = new MeshBVH(geometry('college/student-walk'));
  let clearance = Infinity;
  let samples = 0;
  function aboveBank(mesh, x, n) {
    ray.origin.set(x, 4, -n);
    const surface = mesh.raycastFirst(ray, DoubleSide);
    assert(surface, 'Gap by the west wing ' + [x, n]);
    const lawn = grass.flatMap((g) => g.raycast(ray, DoubleSide));
    assert(lawn.length);
    for (const hit of lawn)
      clearance = Math.min(clearance, hit.distance - surface.distance);
    samples++;
    return surface.point.y;
  }
  for (const [x, n, bx, bn] of [
    [237.1668, 64.2944, 235.5323, 66.0699],
    [236.1552, 63.3631, 234.8344, 64.7978],
    [235.1437, 62.4318, 234.1366, 63.5256],
  ]) {
    const s = 1 - 0.233 / Math.hypot(x - bx, n - bn);
    let h = 3.713;
    for (const d of [0.44, 1.4, 2.4, 3.4, 4]) {
      const t = d < 4 ? (d * s) / 3.9 : (1 + s) * 0.5;
      const top = aboveBank(floor, x + (bx - x) * t, n + (bn - n) * t);
      const rise = h - top;
      assert(
        d < 1 ? Math.abs(rise) < 0.004 : rise > 0.138 && rise < 0.177,
        'North stair ' + [x, d, rise],
      );
      h = top;
    }
    const toe = offset(walk, bx, h, -bn);
    assert(toe > 0.004 && toe < 0.027, 'Kerb joint ' + toe);
  }
  // Project the west edge onto the chord joining the lake junction and
  // the north bridge. Test the widened apron as well as its original strip.
  const shear =
    (248.98714 - 211.03022) / (110.47397 - 36.01202) -
    (238.47205 - 211.03022) / (86.00583 - 36.01202);
  const shifted = (x, n) => [x + (n - 36.01202) * shear, n];
  for (let i = 0; i < 40; i++)
    for (const v of [0.09, 1, 1.8]) {
      const t = (i + 0.5) / 40;
      const x = 221.423 + t * 9.605 + v * 0.8766;
      const n = 46.572 + t * 17.498 - v * 0.4812;
      aboveBank(paving, ...shifted(x, n));
      // The fixed upper landing now reaches the old cross-section.
      ray.origin.set(x, 4, -n);
      aboveBank(paving.raycastFirst(ray, DoubleSide) ? paving : walk, x, n);
    }
  for (const [x, n] of [
    [218.56, 39.79],
    [219.8, 40.73],
    [217.56, 38.77],
  ])
    aboveBank(paving, x, n);
  assert(clearance > 0.005, 'Grass at tower approach ' + clearance);
  console.log(
    'Tower north approach',
    samples,
    'minimum clearance mm',
    (clearance * 1000).toFixed(2),
  );
  samples = 0;
  clearance = Infinity;
  for (let i = 0; i < 160; i++) {
    const t = (2 + i / 10) / Math.hypot(9.605, 17.498);
    for (const v of [0.056, 0.246, 0.38, 0.57, 0.74])
      aboveBank(
        v < 0.31 ? curb : asphalt,
        ...shifted(
          221.423 + t * 9.605 - v * 0.8766,
          46.572 + t * 17.498 + v * 0.4812,
        ),
      );
  }
  assert(clearance > 0.009, 'Grass over west road ' + clearance);
  console.log(
    'Tower kerb and road',
    samples,
    'minimum clearance mm',
    (1000 * clearance).toFixed(2),
  );
  for (const mesh of [floor, paving, walk, asphalt, curb, ...grass])
    mesh.geometry.dispose();
}

// Check the spiral from below its handrails. The previous walking loop
// was higher than the first two treads. Include the floor before step 1.
function studentStair({ stair }, oldPath) {
  const floor = new MeshBVH(geometry('college/student-floor'));
  const landing = 3.713;
  let samples = 0;
  for (let i = -1; i < 26; i++) {
    const a =
      (2 * Math.PI * 21) / 26 -
      ((135.25 * Math.PI) / 180) * (1 - (i + 0.5) / 26);
    const level = i < 0 ? landing : 3.69 + ((i + 1) * 4.4) / 26;
    for (const r of [2.65, 3, 3.42]) {
      const x = 239.9 + r * Math.cos(a);
      const z = -50.12 - r * Math.sin(a);
      const error = offset(i < 0 ? floor : stair, x, level, z);
      assert(Math.abs(error) < 0.004, 'Tower stair ' + [i, r, error]);
      ray.origin.set(x, level + 0.72, z);
      assert(
        !oldPath.raycastFirst(ray, DoubleSide, 0, 0.724),
        'Raised path at tread ' + [i, r],
      );
      samples++;
    }
  }
  console.log('Tower stair and approach', samples, 'clear samples');
  stair.geometry.dispose();
  floor.geometry.dispose();
}

// Three bays open onto the curved lake steps. Two meet the sloping east path.
function auditoriumEntrance({ aula }) {
  const apron = new MeshBVH(geometry('approach/auditorium'));
  const walk = new MeshBVH(geometry('college/aula-walk'));
  const {
    bounds: [left, south, right, north],
  } = read('buildings').find((b) => b.landmark === 'auditorium');
  const cx = (left + right) / 2 + 0.3,
    toe = 4.5 - south;
  let count = 0,
    drift = 0;
  function height(bvhs, x, z) {
    ray.origin.set(x, 4.504, z);
    let h = -Infinity;
    for (const bvh of bvhs) {
      const hit = bvh.raycastFirst(ray, DoubleSide, 0, 5.5);
      if (hit) h = Math.max(h, hit.point.y);
    }
    assert(Number.isFinite(h), 'Auditorium missing surface ' + [x, z]);
    return h;
  }
  function seat(bvhs, x, z, level) {
    const diff = Math.abs(height(bvhs, x, z) - level);
    drift = Math.max(drift, diff);
    assert(diff < 0.007, 'Auditorium level ' + [x, z, level, diff]);
    count++;
  }
  const stairs = [
    'auditoriumGranite',
    'auditoriumBase',
    'auditoriumAshlar',
  ].map((m) => aula.get(m));
  for (const u of [-16.016, -14, -7, -2.86, 0, 4.28, 10.25, 14.5, 16.08]) {
    seat([apron], cx + u, toe + 0.044, 1.292);
    for (let i = 0; i < 8; i++)
      seat(stairs, cx + u, toe - 0.424 * i - 0.161, 1.292 + 0.165 * (i + 1));
  }
  const look = new Ray(new Vector3(), new Vector3(0, 0, -1));
  for (let i = -2; i <= 2; i++) {
    for (const hand of [-1, 1]) {
      const x = cx + 2.86 * i + 0.31 * hand;
      for (const z of [668.08, 666.2, 665.28]) seat(stairs, x, z, 2.612);
      look.origin.set(x, 4.11, 668);
      const glass = aula.get('glass').raycastFirst(look, DoubleSide);
      assert(
        glass && Math.abs(glass.point.z + south + 2.174) < 0.005,
        'Missing auditorium leaf ' + x,
      );
      for (const mat of [...stairs, aula.get('auditoriumFrame')])
        assert(
          !mat.raycastFirst(look, DoubleSide, 0, glass.distance - 0.002),
          'Blocked auditorium door ' + x,
        );
    }
  }
  const sill = cx + 12.5,
    front = sill + 1.357,
    end = -363.964,
    pitch = (end - front - 0.154) / 8;
  const east = -(south + 10.9 + (5.5 * (north - 16.6 - south - 10.9)) / 8);
  for (const u of [-1.2, 0, 1.2]) {
    const z = east + u,
      low = height([walk], end - 0.044, z);
    seat([walk], sill + 0.27, z, 2.612);
    seat([walk], front - 0.08, z, 2.612);
    assert(
      Math.abs(low - height([walk], end + 0.031, z)) < 0.025,
      'East walk disconnected',
    );
    for (let k = 1; k <= 9; k++)
      seat(
        [walk],
        front + (k - 1) * pitch + 0.068,
        z,
        2.612 + ((low - 2.612) * k) / 9,
      );
  }
  for (const side of [-1, 1]) {
    const near = height([apron], cx + side * 16.234, 673.152);
    const join = height([walk], cx + side * 16.34, 673.152);
    assert(Math.abs(near - join) < 0.023, 'Auditorium side walk detached');
  }
  console.log(
    'Auditorium',
    count,
    'levels, 5 clear double doors, max drift (mm)',
    (drift * 1000).toFixed(2),
  );
  for (const mesh of [apron, walk, ...aula.values()]) mesh.geometry.dispose();
}

function studentEntrance({ student: { pane, shell } }) {
  const apron = new MeshBVH(geometry('approach/center'));
  const east = new MeshBVH(geometry('college/student-arcade'));
  const spans = [
    [272.948, 24.876, 281.806, 24.019],
    [281.806, 24.019, 286.102, 22.673],
    [286.102, 22.673, 289.1, 21.004],
    [318.29, 35.442, 318.805, 38.57],
    [318.805, 38.57, 319.696, 41.495],
  ];
  let count = 0,
    worst = 0;
  for (const [x, n, x1, n1] of spans) {
    const len = Math.hypot(x1 - x, n1 - n);
    const out = new Vector3((n1 - n) / len, 0, (x1 - x) / len);
    const lake = x < 300;
    const surface = lake ? apron : east;
    for (const t of [0.22, 0.5, 0.78]) {
      const p = new Vector3(
        x + t * (x1 - x),
        lake ? 4.41 : 4.05,
        -n - t * (n1 - n),
      );
      const ahead = (d, h) =>
        p
          .clone()
          .addScaledVector(out, d)
          .add(new Vector3(0, h, 0));
      const hit = (mesh, h) =>
        mesh.raycastFirst(
          new Ray(ahead(2, h), out.clone().negate()),
          DoubleSide,
          0,
          3,
        );
      for (const height of [0.044, 1.58, 2.67]) {
        const glass = hit(pane, height);
        assert(
          glass && Math.abs(glass.distance - 2) < 0.012,
          'Centre glass moved ' + [x, t, height],
        );
      }
      assert(!hit(pane, -0.042), 'Buried gallery pane');
      for (const [d, h] of lake
        ? [
            [0.075, 0],
            [1.69, 0],
            [2.08, -0.16],
            [2.48, -0.32],
            [2.89, -0.48],
            [3.36, -0.64],
          ]
        : [
            [0.077, 0],
            [1.31, 0],
          ]) {
        const q = ahead(d, h);
        const delta = offset(surface, q.x, q.y, q.z);
        assert(
          Math.abs(delta) < 0.004,
          'Student landing ' + [x, t, d, h, delta],
        );
        worst = Math.max(worst, Math.abs(delta));
        count++;
      }
    }
  }
  const feet = [
    [256.286, 74.339],
    [248.425, 71.352],
    [242.801, 68.372],
    [238.266, 64.897],
    [234.449, 61.383],
    [231.19, 57.968],
    [228.304, 54.113],
    [226.596, 51.229],
    [224.795, 46.798],
    [224.002, 42.082],
    [228.918, 36.359],
    [231.673, 36.453],
    [240.417, 38.663],
    [246.573, 37.904],
    [251.697, 34.774],
  ];
  for (const [x, n] of feet) {
    const post = new Ray(new Vector3(x, 3.1, -n), new Vector3(0, 1, 0));
    const top = shell.raycastFirst(post, DoubleSide, 0, 1);
    assert(
      top && Math.abs(top.point.y - 3.69) < 0.005,
      'West column ' + [x, n],
    );
    for (const dx of [-0.22, 0.22])
      assert(
        Math.abs(offset(east, x + dx, 3.822, -n)) < 0.004,
        'Missing column base',
      );
  }
  console.log(
    'Student centre',
    count,
    'landing levels',
    feet.length,
    'west columns',
    worst.toFixed(5),
  );
  for (const mesh of [shell, pane, east, apron]) mesh.geometry.dispose();
}

// The walls in the Arts court have two independent window systems. In
// the annexe, glazing can sit just 45 mm away from the supporting wall.
function artsEntrance(main, annex) {
  const sources = read('buildings');
  const studio = sources.find((b) => b.id === 'way/759165563');
  const gallery = sources.find((b) => b.id === 'way/759165562');
  const component = (id) => new MeshBVH(geometry('college/arts-' + id));
  const apron = component('plaza'),
    flight = component('steps'),
    trim = component('trim');
  const paving = component('walk'),
    lights = component('lights'),
    metal = component('entry');
  const cladding = ['porcelain', 'rose', 'wings'].map(component);
  const line = new Ray();
  function frame(face) {
    const [x, n] = face.start,
      [dx, dn] = face.normal;
    return (u, v, h) =>
      new Vector3(x + dn * u + dx * v, h, -n + dx * u - dn * v);
  }
  const at = (u, v, h) =>
    new Vector3(
      348.5625 - 0.228837 * u - 0.973465 * v,
      h,
      132.8493 - 0.973465 * u + 0.228837 * v,
    );
  const height = (bvh, p) => {
    line.origin.copy(p);
    line.direction.set(0, -1, 0);
    const hit = bvh.raycastFirst(line, DoubleSide, 0, 3);
    assert(hit, 'No Arts landing ' + p.toArray());
    return hit.point.y;
  };
  let panes = 0;
  for (const b of [studio, gallery]) {
    for (const face of b.form.facades) {
      const i = face.edge;
      if (b === studio && i === 8) {
        // The southwest end has a full-height recess. There should be no
        // lit classroom panes or bars hidden between the two tiled fins.
        const atEnd = frame(face);
        line.direction.set(-face.normal[0], 0, face.normal[1]);
        for (const x of [2.982, 8.945])
          for (const y of [4.568, 7.868, 11.168]) {
            line.origin.copy(atEnd(x, 1.24, y));
            assert(
              !main[0].raycastFirst(line, DoubleSide, 0, 1.44),
              'Unexpected end window',
            );
            const tile = cladding[0].raycastFirst(line, DoubleSide, 0, 1.4);
            assert(
              tile && Math.abs(tile.distance - 1.206) < 0.005,
              'Missing west return',
            );
          }
        for (const [x, depth] of [
          [4.5, 0.978],
          [7.2, 0.034],
          [6.45, 0.978],
        ]) {
          line.origin.copy(atEnd(x, 1.3, 9.56));
          const edge = cladding[0].raycastFirst(line, DoubleSide, 0, 1.36);
          assert(
            edge && Math.abs(1.3 - edge.distance - depth) < 0.005,
            'Arts recess ' + x,
          );
        }
        continue;
      }
      if (b === studio ? [9, 10, 11, 12].includes(i) : !i) continue;
      const wall = frame(face);
      const width = Math.hypot(
        face.start[0] - face.end[0],
        face.start[1] - face.end[1],
      );
      const count = b === studio ? Math.floor(width / 4) : [0, 8, 4, 9][i];
      const glass = b === studio ? main : annex;
      for (let k = 0; k < count; k++) {
        if (
          b === gallery &&
          ((i === 1 && (k === 4 || k === 5)) || (i === 3 && k === 4))
        )
          continue;
        for (let j = 0; j < b.levels; j++) {
          const u = (width * (k + 0.5)) / count + 0.328;
          const h = b.elevation + ((j + 0.55) * b.height) / b.levels;
          line.origin.copy(wall(u, 1.02, h));
          line.direction.set(-face.normal[0], 0, face.normal[1]);
          const distance = Math.min(
            ...glass.map(
              (g) =>
                g.raycastFirst(line, DoubleSide, 0, 1.031)?.distance ??
                Infinity,
            ),
          );
          const key = [b.id, i, k, j];
          assert(
            distance > 0.74 && distance < 1.02,
            'Missing Arts pane ' + key + ' ' + distance,
          );
          for (const mesh of cladding)
            assert(
              !mesh.raycastFirst(line, DoubleSide, 0, distance - 0.002),
              'Covered Arts pane ' + key,
            );
          panes++;
        }
      }
    }
  }
  const z = 3.246,
    rise = (z - height(apron, at(0, 1.14, 4.24))) / 3;
  for (const u of [-3.3, 0, 3.3]) {
    for (const v of [-1.64, -5.97]) {
      const lamp = height(lights, at(u, v, 7));
      assert(Math.abs(lamp - 6.013) < 0.005, 'Arts downlight ' + lamp);
    }
    for (const x of [u - 0.641, u + 0.641]) {
      for (const [i, v] of [0.211, 0.573, 0.946].entries())
        assert(
          Math.abs(height(flight, at(x, v, 4.51)) - (z - i * rise)) < 0.004,
          'Arts steps ' + [x, i],
        );
      for (const y of [4.02, 5.61]) {
        line.origin.copy(at(x, 2, y));
        line.direction.set(0.973465, 0, -0.228837).normalize();
        const door = main[0].raycastFirst(line, DoubleSide);
        assert(
          door && Math.abs(door.distance - 9.409) < 0.012,
          'Arts door ' + [x, y, door?.distance],
        );
        for (const mesh of [...cladding, flight, trim, metal])
          assert(
            !mesh.raycastFirst(line, DoubleSide, 0, door.distance - 0.003),
            'Blocked Arts door ' + [x, y],
          );
      }
    }
  }
  const east = frame(gallery.form.facades[0]);
  for (const u of [2.21, 2.74]) {
    for (const [v, h] of [
      [0.216, 3.646],
      [0.794, 3.801],
      [1.056, 3.956],
    ])
      assert(
        Math.abs(height(paving, east(u, v, 4.202)) - h) < 0.009,
        'Arts east step ' + [u, v],
      );
  }
  console.log(
    'Arts',
    panes,
    'clear windows, 3 glazed bays, 6 lights, west and lake steps',
  );
  for (const b of [
    ...cladding,
    apron,
    flight,
    trim,
    paving,
    lights,
    metal,
    ...main,
    ...annex,
  ])
    b.geometry.dispose();
}

function civilEntrance() {
  const garden = read('sites').sites.find(
    (s) => s.id === 'civil-forecourt-garden',
  );
  const [cx, cn] = garden.center;
  const directions = {
    west: new Vector3(-1, 0, 0),
    north: new Vector3(0, 0, -1),
    down: new Vector3(0, -1, 0),
    up: new Vector3(0, 1, 0),
  };
  const meshes = {};
  for (const key of [
    'entry',
    'apron',
    'sign',
    'walk',
    'lights',
    'stone',
    'wood',
    'plants',
  ])
    meshes[key] = new MeshBVH(geometry('college/civil-' + key));
  const hit = (key, x, n, y, dir, limit = 10) =>
    meshes[key].raycastFirst(
      new Ray(new Vector3(x, y, -n), directions[dir]),
      DoubleSide,
      0,
      limit,
    );
  const slab = hit('sign', cx, cn + 1.813, 4, 'down').point.y;
  for (const [along, depth] of [
    [-1.049, 0.148],
    [0, 0.13],
    [1.06, 0.13],
  ]) {
    const mark = hit('sign', cx + 2, cn + along, slab + 0.476, 'west');
    assert(
      mark && Math.abs(mark.point.x - cx - depth) < 0.003,
      'Civil sign faces east ' + along,
    );
  }
  for (const [x, n] of [
    [-488.937, -861.997],
    [-475.831, -860.871],
  ]) {
    assert(hit('wood', x + 0.8, n, 1.98, 'west', 0.8), 'Missing sapling');
    assert(hit('plants', x, n, 11, 'down', 5.37), 'Missing foliage');
  }
  const b = read('buildings').find((b) => b.id === garden.buildingId);
  const [x, n] = b.form.entrances.find((e) => e.id === 'southeast-main')
    .flushEntrance.returnGlazing.corner;
  for (const dx of [-7.17, -6.23, -5.34]) {
    for (const key of ['entry', 'stone', 'plants']) {
      for (const h of [0.33, 1.25, 2.54])
        assert(
          !hit(key, x + dx, n - 5.99, b.elevation + h, 'north', 5.8),
          'Blocked civil portal ' + [dx, h, key],
        );
    }
  }
  for (const u of [-11.94, -8.15, -4.32, -0.47, 1.299]) {
    const l = hit('lights', x + u, n - 1.55, 3, 'up');
    assert(
      l && Math.abs(l.point.y - b.elevation - 6.697) < 0.005,
      'Missing civil downlight ' + u,
    );
  }
  for (let i = 0; i <= 100; i++) {
    const q = hit('apron', x - 12.91 + i * 0.129, n - 2.424, 3, 'down');
    assert(
      q && q.point.y > b.elevation + 0.12 && q.point.y < b.elevation + 0.19,
      'Civil apron ' + i,
    );
  }
  const start = cx + garden.radii[0];
  let gardenSamples = 0;
  for (const diagonal of [false, true]) {
    for (const side of [-0.473, 0, 0.473]) {
      let prev;
      const steps = diagonal ? 131 : 115;
      for (let j = 0; j <= steps; j++) {
        const x = start + (diagonal ? -1.557 : 0.048) + j * 0.1;
        const n =
          cn +
          side +
          0.126 * (x - start) +
          (diagonal ? 0.751 * (-470.22 - x) : 0);
        const q = hit('walk', x, n, 4, 'down');
        assert(
          q && (prev === undefined || Math.abs(q.point.y - prev) < 0.017),
          'Civil garden crosswalk ' + [diagonal, j, side, q?.point.y, prev],
        );
        prev = q.point.y;
        gardenSamples++;
      }
    }
  }
  console.log(
    'Civil entrance 101 sill samples,',
    gardenSamples,
    'garden samples and east-facing sign',
  );
  for (const mesh of Object.values(meshes)) mesh.geometry.dispose();
}
civilEntrance();

// The north row spans two independently encoded objects. Include the road
// contribution when testing the close model as well as the base scene.
function checkLifeCourt(parts) {
  const slab = new MeshBVH(geometry('college/life-walk'));
  const entry = geometry('college/life-entry');
  const trees = new MeshBVH(geometry('college/life-plants'));
  const b = read('buildings').find((o) => o.id === 'relation/12874251');
  const [a, end] = b.polygons[0][0].slice(11, 13);
  const len = Math.hypot(a[0] - end[0], a[1] - end[1]);
  const c = (a[0] - end[0]) / len,
    s = (a[1] - end[1]) / len;
  const x = (a[0] + end[0]) / 2,
    n = (a[1] + end[1]) / 2;
  function hit(deck, u, v) {
    ray.origin.set(x + c * u - s * v, 7, -n - s * u - c * v);
    return deck.raycastFirst(ray, DoubleSide, 0, 6)?.point.y ?? -Infinity;
  }
  const top = (key, u, v) => Math.max(...parts[key].map((g) => hit(g, u, v)));
  for (const u of [-14.3, -4.121, 2.345, 13.985]) {
    const first = hit(slab, u, -11.36);
    assert(Math.abs(first - 2.957) < 0.012, 'Life Sciences toe ' + first);
    for (let i = 0; i < 10; i++) {
      const h = top('stoneCool', u, -11.22 + (0.5 + i) * 0.32);
      assert(
        Math.abs(h - (b.elevation - 0.29 + (i + 1) * 0.165)) < 0.012,
        'Life Sciences stair ' + [u, i, h],
      );
    }
  }
  for (const u of [-16.8, 16.8])
    for (let i = 0; i < 20; i++) {
      const v = -11.06 + i * 0.145;
      const z = top('gateJoint', u, v);
      const leaf = hit(trees, u, v);
      assert(
        Math.abs(z - (3.155 + ((v + 11.22) * 1.525) / 3.2)) < 0.014,
        'Life Sciences planter ' + [u, v, z],
      );
      assert(
        leaf - z > 0.27 && leaf - z < 0.68,
        'Life Sciences hedge floating ' + [u, v, leaf, z],
      );
    }
  for (let i = 0; i < 28; i++) {
    const v = -7.69 + i * 0.1;
    const x1 = hit(slab, -31.046, v),
      x2 = top('stoneCool', -30.96, v);
    assert(Math.abs(x1 - x2) < 0.032, 'Life Sciences west ramp ' + [v, x1, x2]);
  }

  // Shoot through the individual strokes, avoiding the horizontal joints
  // and the unrelated plaque below. Require the same nine glyphs in both LODs.
  const behind = new Ray(new Vector3(), new Vector3(-s, 0, -c));
  const groups = Array(9).fill(0);
  const p = entry.attributes.position,
    ids = entry.index.array;
  const q = new Vector3();
  for (let i = 0; i < ids.length; i += 3) {
    const o = behind.origin.set(0, 0, 0);
    for (let j = 0; j < 3; j++) o.add(q.fromBufferAttribute(p, ids[i + j]));
    o.divideScalar(3);
    const u = c * (o.x - x) - s * (o.z + n);
    const v = -s * (o.x - x) - c * (o.z + n);
    if (
      u < 27.42 ||
      u > 28.82 ||
      Math.abs(v + 0.079) > 0.002 ||
      o.y < 7.431 ||
      o.y > 14.3
    )
      continue;
    const group = Math.round((b.elevation + 10.628 - o.y) / 0.733);
    assert(group >= 0 && group < 9);
    const d = Math.min(
      ...parts.white.map(
        (m) =>
          m.raycastFirst(behind, DoubleSide, 0, 0.19)?.distance ?? Infinity,
      ),
    );
    assert(
      d > 0.052 && d < 0.1,
      'Life Sciences wall support ' + [group, u, o.y, d],
    );
    groups[group]++;
  }
  assert(
    groups.every((count) => count > 10),
    'Lost sign strokes ' + groups,
  );
  for (const m of [slab, trees, ...Object.values(parts).flat()])
    m.geometry.dispose();
  entry.dispose();
  console.log(
    'Life Sciences 40 stair samples, 40 planted slope samples, 28 ramp stations, 9 glyphs',
    groups.join(' '),
  );
}

function checkStadium(surfaces) {
  const stage = new MeshBVH(geometry('college/gym-plaza'));
  const stone = new MeshBVH(geometry('college/gym-stone'));
  const lamp = new MeshBVH(geometry('college/gym-lights'));
  const { path, gymTread, gymPavers, paleRoof, stone: backing } = surfaces;
  const center = -85.46;
  const hit = (deck, x, n, ceiling = 12) => {
    ray.origin.set(x, ceiling, -n);
    return deck.raycastFirst(ray, DoubleSide, 0, ceiling)?.point.y ?? -Infinity;
  };
  // Vertical faces can coincide even if the top surfaces pass every height
  // check. Probe the finished stone and the coarse wall independently.
  const facingMM = [];
  function facing(shell, x, n, y, direction) {
    const probe = new Ray(new Vector3(x, y, -n), direction);
    const distance = (bvh) =>
      bvh.raycastFirst(probe, DoubleSide, 0, 0.16)?.distance;
    const gap = distance(shell) - distance(stone);
    assert(
      gap > 0.012 && gap < 0.024,
      'Stadium vertical facing clearance ' + [x, n, y, gap],
    );
    facingMM.push(gap * 1000);
  }
  const north = new Vector3(0, 0, -1);
  for (const [left, right] of [
    [-40, -26.22],
    [-15.31, -12.57],
    [-1.38, 1.38],
    [12.26, 15],
    [26.22, 38.6],
  ]) {
    for (const side of [-1, 1]) {
      const edge = side < 0 ? left : right;
      facing(
        paleRoof,
        center + edge + side * 0.1,
        -434.21 + 0.022 * edge,
        2.9 + 0.00542 * edge,
        new Vector3(-side, 0, 0),
      );
    }
  }
  facing(backing, center, -438.105, 2.54, north);
  for (const dx of [-20.6, -6.6, 6.65, 20.6]) {
    const x = center + dx;
    for (let j = 0; j < 3; j++)
      facing(
        backing,
        x,
        -433.88 + 0.022 * dx + 0.396 * j,
        2.74 + 0.00542 * dx + 0.147 * j,
        north,
      );
    const start = -437.49 + 0.0295 * dx;
    let last;
    let count = 0;
    for (let i = 0; i <= 510; i++) {
      const n = start + ((-411.48 - start) * i) / 510;
      const y = Math.max(...[path, stone, stage].map((m) => hit(m, x, n)));
      assert(y > 2.47 && y < 3.26, 'Gap in stadium paving ' + [x, n, y]);
      const dh = y - last;
      if (dh > 0.07) count++;
      if (i)
        assert(dh >= -0.011 && dh < 0.181, 'Riser out of range ' + [x, n, dh]);
      last = y;
    }
    assert.equal(count, 3);
  }
  for (const dx of [-9.43, 0, 9.43]) {
    const x = center + dx;
    let prev = hit(stage, x, -411.331);
    for (let j = 0; j < 28; j++) {
      const y = hit(gymTread, x, -411.112 + 0.375 * j);
      assert(
        Math.abs(y - (3.3 + 0.15 * j)) < 0.006 &&
          y - prev > 0.11 &&
          y - prev < 0.157,
        'Obscured stadium tread ' + [x, j, y, prev],
      );
      prev = y;
    }
  }
  for (const x of [center - 14.15, center + 14.15]) {
    const h = hit(lamp, x + 0.024, -412.63);
    const base = hit(stage, x, -412.63);
    assert(
      h - base > 5.95 && h - base < 6.0,
      'Off-seat stadium lamp ' + [x, h, base],
    );
  }
  const guides = JSON.parse(
    objects.get('college/gym-stone').extras.GXU_CourtTrees,
  );
  const lawn = guides.filter(([, n]) => n < -450);
  assert.equal(lawn.length, 10);
  const planted = guides.filter(([, n]) => n >= -435 && n < -430);
  assert.equal(planted.length, 6);
  const original = read('vegetation').find(
    ([x, n]) => x === -99.4 && n === -432.9,
  );
  assert(original);
  for (const [x, n, , kind, y] of [original, ...planted]) {
    assert.equal(kind, 0, 'South entrance broadleaf');
    assert(!Number.isFinite(hit(stage, x, n)), 'Uncut tree pit ' + [x, n]);
    assert(Math.abs(hit(stone, x, n) - y) < 0.004, 'Tree above soil ' + [x, n]);
  }
  for (const dx of [-13.94, 0, 13.63]) {
    const x = center + dx;
    assert.equal(
      [original, ...planted].filter(([e]) => Math.abs(e - x) < 0.2).length,
      1,
    );
    const soil = hit(stone, x, -432.8);
    for (const sign of [-1, 1]) {
      const rim = hit(stone, x + sign * 1.29, -432.8);
      assert(
        rim - soil > 0.104 && rim - soil < 0.147,
        'Missing coping ' + [x, sign],
      );
    }
  }
  for (let x = -124; x < -60; x += 0.37) {
    const n = -442 + 0.0295 * (x - center);
    const line = hit(stage, x, n);
    assert(
      Number.isFinite(line) && Math.abs(line - hit(stage, x, n + 0.14)) < 0.04,
      'Tonghe centreline ' + x,
    );
    assert(
      Number.isFinite(hit(stage, x, n + 5.45)),
      'Pavement along Tonghe ' + x,
    );
  }
  const wells = guides.filter(([e]) => e < -131);
  assert.equal(wells.length, 10);
  for (const [x, n, , , h] of wells) {
    assert(!Number.isFinite(hit(gymPavers, x, n)), 'Tree in intact pavement');
    // The first opening straddles a break in the crossfall. Compare
    // both lips at both ends instead of averaging the midspan heights.
    assert(Math.abs(hit(stone, x, n) - h) < 0.004);
    for (const side of [-1, 1])
      for (const end of [-1, 1]) {
        const v = n + 0.663 * end;
        const z = hit(gymPavers, x + side * 0.659, v);
        const bed = hit(stone, x + side * 0.607, v);
        assert(
          z - bed > 0.037 && z - bed < 0.066,
          'West gym lip ' + [x, n, side, end, z - bed],
        );
      }
  }
  for (const deck of [
    stage,
    stone,
    lamp,
    path,
    gymTread,
    gymPavers,
    paleRoof,
    backing,
  ])
    deck.geometry.dispose();
  console.log(
    'Stadium 2044 approach samples, 3 stair pits, 10 lawn trees, 84 treads, 2 opal standards, 10 west wells,',
    facingMM.length,
    'facing checks (mm)',
    Math.min(...facingMM).toFixed(2),
    Math.max(...facingMM).toFixed(2),
  );
}

// Independent of the authoring frame. Reconstruct the street coordinates
// from the catalogued doorway. Tests see the same decoded meshes as visitors.
// Validate the placed meshes, including the slight change in angle between
// the plaque, road grid and the western facade of the hospital.
function surfaceProfile(x, n, angle) {
  const a = (angle * Math.PI) / 180,
    c = Math.cos(a),
    s = Math.sin(a);
  return (bvh, u, v, h, required = true) => {
    ray.origin.set(x + c * u - s * v, h, -n - s * u - c * v);
    const touch = bvh.raycastFirst(ray, DoubleSide, 0, 8);
    if (!required) return touch?.point.y;
    assert(touch, 'No surface at ' + [u, v, h]);
    return touch.point.y;
  };
}

function hospitalTreads() {
  const building = read('buildings').find((b) => b.id === 'way/759170267');
  const ring = building.polygons[0][0];
  const [x, y] = ring.reduce((a, b) => (a[0] < b[0] ? a : b));
  const [u, v] = ring.reduce((a, b) => (a[1] < b[1] ? a : b));
  const at = surfaceProfile(x, y, (Math.atan2(v - y, u - x) * 180) / Math.PI);
  const pad = new MeshBVH(geometry('college/clinic-walk'));
  const treads = new MeshBVH(geometry('college/clinic-stone'));
  const z = building.elevation,
    top = z + 0.849;
  const north = at(pad, -4.539, 27.4, top + 1) + 0.012;
  let count = 0;
  for (const i of [-1, 0, 1]) {
    const base = i ? z + 0.226 : north;
    const steps = i ? 5 : 9;
    for (let j = 0; j < steps; j++) {
      const tread = i
        ? at(
            treads,
            16.19 + i * 3.404 + 0.159,
            -2.44 - ((j + 0.5) * 1.562) / 5,
            top + 0.15,
          )
        : at(
            treads,
            -1.804 - ((j + 0.5) * 2.734) / 9,
            27.4 + 0.159,
            top + 0.15,
          );
      const target = top + ((base - top) * (j + 1)) / (steps + 1);
      assert(
        Math.abs(tread - target) < 0.016,
        'Clinic tread ' + [i, j, tread, target],
      );
      count++;
    }
  }
  console.log('Clinic west and north', count, 'treads');
}

function timePlaza() {
  const l = read('landmarks').find((o) => o.id === 'time-gate');
  const [x, n] = l.center,
    z = l.islandElevation;
  const axis = surfaceProfile(x, n, 11.73),
    rim = surfaceProfile(x, n, 0);
  const ring = new MeshBVH(geometry('grounds/time-ring'));
  const walk = new MeshBVH(geometry('grounds/time-axis'));
  const lights = geometry('grounds/time-lights');
  assert.equal(lights.index.count, 20 * 4 * 6);
  for (let i = 0; i < 64; i++) {
    const a = (2 * Math.PI * (i + 0.5)) / 64;
    const e = Math.cos(a),
      w = Math.sin(a);
    const edge = rim(ring, 14.43 * e, 14.43 * w, z + 1);
    const inner = rim(ring, 10.92 * e, 10.92 * w, z + 1);
    const target =
      (l.groundRing[i][2] + l.groundRing[(i + 1) % 64][2]) / 2 + 0.075;
    assert(
      Math.abs(edge - target) < 0.014 && Math.abs(inner - z - 0.017) < 0.014,
      'Ring profile ' + [i, inner, edge, target],
    );
  }
  for (let i = 0; i < 36; i++) {
    const v = -43.397 + 0.802 * i;
    const left = axis(ring, 2, v, z + 2),
      right = axis(ring, 3, v, z + 2);
    assert(Math.abs(left - right) < 0.076, 'Cross slope on step ' + i);
    assert(
      Math.abs(left - axis(walk, 0.53, v, z + 2)) < 0.256,
      'Seat of step ' + i,
    );
    assert(
      axis(ring, 2.42, v + 0.4, z + 2, false) === undefined,
      'Open turf joint ' + i,
    );
  }
  for (const [u, side, dist] of [
    [-10.1, -1, 66.7],
    [-4, -1, 66.7],
    [0.46, -1, 66.7],
    [4.5, 1, 92],
    [7.1, 1, 92],
    [10.63, 1, 92],
  ]) {
    const edge = Math.sqrt(14.5 ** 2 - u ** 2);
    let prev = axis(ring, u, side * (edge - 0.076), z + 3);
    for (let t = edge + 0.081; t < dist; t += 0.33) {
      const next = axis(walk, u, side * t, z + 3);
      assert(
        Math.abs(next - prev) < 0.085,
        'Time Plaza join ' + [u, t, prev, next],
      );
      prev = next;
    }
  }
  console.log(
    'Time Plaza 64 radial profiles, 36 separated flags, 6 paths, 20 lanterns',
  );
}
hospitalTreads();
timePlaza();

function farmFrame(id) {
  const b = read('buildings').find((item) => item.id === id);
  const entry = b.form.entrances.find((e) => e.primary);
  const [x, n] = entry.outerCenter ?? entry.center;
  const a = ((180 - entry.bearing) * Math.PI) / 180,
    c = Math.cos(a),
    s = Math.sin(a);
  return {
    z: b.elevation,
    a,
    at: (u, v, h) =>
      new Vector3(x + c * u - s * v, b.elevation + h, -n - s * u - c * v),
    local: (p) => [
      c * (p.x - x) - s * (p.z + n),
      -s * (p.x - x) - c * (p.z + n),
      p.y - b.elevation,
    ],
  };
}

function farmTreads(stone, tolerance) {
  let count = 0;
  const profiles = /** @type {const} */ ([
    ['relation/11564703', 3, 3.2, 0.6, 0.12],
    ['relation/11564704', 2, 0, 0.55, 0.15],
    ['way/759185166', 3, 0, 0.45, 0.15],
  ]);
  for (const [id, steps, depth, start, rise] of profiles) {
    const f = farmFrame(id);
    for (let j = 0; j < steps; j++) {
      for (const u of [-5.92, -3.17, -1.123, 1.153, 3.254, 5.941]) {
        const contact = f.at(u, -depth - (j + 0.5) * 0.3, start - j * rise);
        ray.origin.copy(contact).y += 0.171;
        const d = Math.min(
          ...stone.map(
            (part) =>
              part.raycastFirst(ray, DoubleSide, 0, 0.34)?.distance ?? Infinity,
          ),
        );
        assert(
          Math.abs(d - 0.171) < tolerance,
          'Missing step ' + [id, j, u, d],
        );
        count++;
      }
    }
  }
  console.log('South faculty entrances', count, 'tread heights');
}
function farmDetails() {
  for (const [site, id, x, v, z, angle, top, dy] of [
    [
      'forestry',
      'relation/11564703',
      9.983,
      -6.756,
      0.732,
      -0.32,
      2.224,
      0.557,
    ],
    [
      'agriculture',
      'way/759185166',
      15.182,
      1.418,
      0.129,
      -0.104,
      2.424,
      0.613,
    ],
  ]) {
    const f = farmFrame(id),
      rock = new MeshBVH(geometry('college/' + site + '-stone'));
    const { position } = rock.geometry.attributes,
      indices = rock.geometry.index.array;
    const across = f.a + angle;
    const normal = new Vector3(-Math.sin(across), 0, -Math.cos(across));
    const test = new Ray(new Vector3(), normal);
    const q = new Vector3(),
      hits = [0, 0, 0];
    for (let i = 0; i < indices.length; i += 3) {
      const p = test.origin.set(0, 0, 0);
      for (let j = 0; j < 3; j++)
        p.add(q.fromBufferAttribute(position, indices[i + j]));
      p.divideScalar(3);
      const [u, y, h] = f.local(p);
      if (Math.abs(u - x) > 1.15 || Math.abs(y - v) > 1.1) continue;
      const l = (u - x) * Math.cos(angle) + (y - v) * Math.sin(angle);
      const t = -(u - x) * Math.sin(angle) + (y - v) * Math.cos(angle);
      const delta = h - z;
      const cut =
        site === 'forestry'
          ? -0.352 + 0.12 * l + 0.043 * (delta - 1.78)
          : -0.509 - 0.052 * l + 0.104 * (delta - 1.78);
      if (Math.abs(cut - t - 0.014) > 0.0012) continue;
      const k = Math.round((top - delta) / dy);
      assert(k >= 0 && k < 3, site + ' stone name ' + [k, u, y]);
      const d = rock.raycastFirst(test, DoubleSide, 0.002, 0.026)?.distance;
      assert(
        Math.abs(d - 0.014) < 0.002,
        site + ' unsupported stroke ' + [k, u, y, h, d],
      );
      hits[k]++;
    }
    assert(
      hits.every((c) => c > 18),
      site + ' missing inscription ' + hits,
    );
    console.log(site, 'stone strokes', ...hits);
    rock.geometry.dispose();
  }
  const f = farmFrame('relation/11564704');
  const a = new MeshBVH(geometry('college/animal-walk'));
  const plinth = new MeshBVH(geometry('college/animal-stone'));
  const bust = new MeshBVH(geometry('college/animal-bronze'));
  for (const u of [9.78, 11.19, 12.6]) {
    for (const v of [-10.03, -8.685, -7.34]) {
      const p = f.at(u, v, 2.092);
      assert(Math.abs(offset(a, p.x, p.y, p.z)) < 0.001);
    }
  }
  const crown = f.at(11.19, -8.685, 2.092 + 1.976);
  assert(Math.abs(offset(plinth, crown.x, crown.y, crown.z)) < 0.001);
  ray.origin.copy(crown).y += 1.5;
  assert(Math.abs(bust.raycastFirst(ray, DoubleSide).distance - 0.369) < 0.026);
  for (const part of [a, plinth, bust]) part.geometry.dispose();
  const farmFrameCached = farmFrame('way/759185166');
  const pad = new MeshBVH(geometry('college/agriculture-walk'));
  for (const [u, v] of [
    [-33.96, -33.193],
    [-18.262, -32.222],
    [17.073, -29.631],
    [46.395, -35.525],
  ]) {
    for (const dx of [-0.78, 0, 0.78])
      for (const dy of [-0.78, 0, 0.78]) {
        ray.origin.copy(farmFrameCached.at(u + dx, v + dy, 3));
        assert(
          !pad.raycastFirst(ray, DoubleSide),
          'Parking over tree ' + [u, v, dx, dy],
        );
      }
  }
  pad.geometry.dispose();
  console.log(
    'Animal Science memorial and 4 existing Agriculture tree openings',
  );
}
farmDetails();

async function pavers(path) {
  const data = readFileSync('public/' + path);
  const off = data.readUInt32LE(12) + 20;
  const gltf = JSON.parse(data.toString('utf8', 20, off));
  const dec = await createPrimitiveDecoder(gltf, data.subarray(off + 8));
  let hall, lab;
  const arts = [],
    gallery = [];
  const libraryGround = [];
  const library = new Map(),
    sixth = new Map(),
    aula = new Map();
  const stadium = {};
  const treads = [];
  const life = { gateJoint: [], stoneCool: [], white: [] };
  const student = { grass: [] };
  const streets = [],
    buildings = [];
  for (const node of gltf.nodes) {
    if (node.mesh == null) continue;
    for (const p of gltf.meshes[node.mesh].primitives) {
      const { name } = gltf.materials[p.material];
      if (
        node.name === 'landmark-stadium' &&
        ['gymTread', 'gymPavers', 'path', 'paleRoof', 'stone'].includes(name)
      )
        stadium[name] = new MeshBVH(dec(p));
      if (node.name === 'chunk-p0-n1' && name === 'stone')
        treads.push(new MeshBVH(dec(p)));
      if (node.name === 'chunk-p0-n1' && Object.hasOwn(life, name))
        life[name].push(new MeshBVH(dec(p)));
      if (node.name === 'chunk-p0-n1' && name === 'artsCourtyardGlass')
        arts.push(new MeshBVH(dec(p)));
      if (node.name === 'chunk-p1-n1' && ['glass', 'shadeGlass'].includes(name))
        gallery.push(new MeshBVH(dec(p)));
      if (
        node.name === 'landmark-auditorium' &&
        [
          'auditoriumGranite',
          'auditoriumBase',
          'auditoriumAshlar',
          'auditoriumFrame',
          'glass',
        ].includes(name)
      ) {
        assert(
          !node.matrix && !node.scale && !node.translation && !node.rotation,
          node.name,
        );
        aula.set(name, new MeshBVH(dec(p)));
      }
      if (node.name === 'landmark-student-center') {
        if (name === 'cafeClearPane') student.pane = new MeshBVH(dec(p));
        if (name === 'white') student.shell = new MeshBVH(dec(p));
        if (
          name === 'cafeChequerPlate' ||
          (name === 'cafeStairSteel' && !student.stair)
        ) {
          student.stair?.geometry.dispose();
          student.stair = new MeshBVH(dec(p));
        }
      }
      if (
        node.name === 'landmark-library' &&
        [
          'libraryTile',
          'libraryAshlar',
          'libraryStone',
          'libraryMullion',
          'libraryRibbon',
          'libraryLobbyGlass',
          'libraryCourtPaving',
          'libraryDoorPane',
          'libraryTread',
          'libraryLanding',
        ].includes(name)
      )
        library.set(name, new MeshBVH(dec(p)));
      if (
        node.name === 'landmark-teaching-six' &&
        ['gateStone', 'sixthTilepale', 'sixthTileblue'].includes(name)
      ) {
        assert(
          !node.matrix && !node.scale && !node.translation && !node.rotation,
        );
        sixth.set(name, new MeshBVH(dec(p)));
      }
      if (node.name === 'site-library-north' && name === 'path')
        library.set('axis', new MeshBVH(dec(p)));
      if (
        node.name === 'site-mainwalk-0--1.001' &&
        name === 'yucaiSidewalkAggregate'
      )
        library.set('red', new MeshBVH(dec(p)));
      if (node.name === 'terrain.001' && name === 'grass') {
        const { min, max } = gltf.accessors[p.attributes.POSITION];
        if (min[0] < 241 && max[0] > 216 && min[2] < -36 && max[2] > -68)
          student.grass.push(new MeshBVH(dec(p)));
        if (min[0] < 260 && max[0] > 235 && min[2] < 460 && max[2] > 437)
          libraryGround.push(new MeshBVH(dec(p)));
      }
      if (node.name === 'site-mainwalk-0-0.001' && name === 'eastGateGranite')
        student.walk = new MeshBVH(dec(p));
      if (node.name === 'roads.001' && ['curb', 'asphalt'].includes(name))
        student[name] = new MeshBVH(dec(p));
      if (node.name === 'paving-campus-verge-sides' && name === 'path')
        student.verge = new MeshBVH(dec(p));
      if (node.name === 'roads.001' && name === 'path')
        student.path = new MeshBVH(dec(p));
      if (node.name === 'infra-lake-bridge-822812181' && name === 'asphalt')
        student.bridge = new MeshBVH(dec(p));
      if (node.name === 'landmark-laboratory' && name === 'laboratory_granite')
        lab = new MeshBVH(dec(p));
      if (node.name === 'landmark-huixue' && name === 'stone') {
        hall = new MeshBVH(dec(p));
      }
      if (!['materialsGrassPaver', 'entryGrassPaver'].includes(name)) continue;
      assert(
        !node.matrix && !node.scale && !node.translation && !node.rotation,
        node.name,
      );
      const target = node.name.startsWith('chunk-') ? buildings : streets;
      const surface = dec(p);
      surface.name = name;
      target.push(new MeshBVH(surface));
    }
  }
  return {
    stadium,
    sixth,
    treads,
    life,
    buildings,
    streets,
    hall,
    lab,
    library,
    libraryGround,
    student,
    aula,
    arts,
    gallery,
  };
}
const catalog = read('models');
const distant = await pavers(catalog.base.url);
checkStadium(distant.stadium);
checkStadium(
  (await pavers(catalog.landmarks.find((l) => l.id === 'stadium').url)).stadium,
);
const southOfLake = await pavers(
  catalog.zones.find((z) => z.id === 'chunk-p0-n1').url,
);
checkLifeCourt(distant.life);
checkLifeCourt(southOfLake.life);
// Position quantization is coarser in the whole-campus file.
farmTreads(distant.treads, 0.0045);
farmTreads(southOfLake.treads, 0.0012);
artsEntrance(distant.arts, distant.gallery);
artsEntrance(
  southOfLake.arts,
  (await pavers(catalog.zones.find((z) => z.id === 'chunk-p1-n1').url)).gallery,
);
const hallClose = await pavers(
  catalog.landmarks.find((l) => l.id === 'huixue').url,
);
hallSteps(distant.hall);
hallSteps(hallClose.hall);
const labClose = await pavers(
  catalog.landmarks.find((l) => l.id === 'laboratory').url,
);
const libraryClose = await pavers(
  catalog.landmarks.find((l) => l.id === 'library').url,
);
const studentClose = await pavers(
  catalog.landmarks.find((l) => l.id === 'student-center').url,
);
auditoriumEntrance(distant);
auditoriumEntrance(
  await pavers(catalog.landmarks.find((l) => l.id === 'auditorium').url),
);
const bridgeClose = await pavers(
  catalog.infrastructure.find((l) => l.id === 'infra-lake-bridge-822812181')
    .url,
);
for (const model of [distant, studentClose]) {
  studentEntrance(model);
  studentStair(model.student, distant.student.path);
}
studentNorth(distant.student);
distant.student.path.geometry.dispose();
for (const model of [distant, bridgeClose]) {
  studentDrive(model.student.bridge);
  checkTrim('college/student-crossing', model.student.bridge, 0.004, 0.027);
}
const sixthClose = await pavers(
  catalog.landmarks.find((l) => l.id === 'teaching-six').url,
);
await verifyLibraryStreets({ objects, read, geometry, doc });
await verifyRongjiang({ objects, read, geometry, doc });
studyGrounds({
  objects,
  read,
  geometry,
  checkTrim,
  library: distant.library,
  ground: distant.libraryGround,
  flights: [distant.sixth, sixthClose.sixth],
});
libraryEntrance(distant.library);
libraryEntrance(libraryClose.library);
laboratorySteps(distant.lab);
laboratorySteps(labClose.lab);
const close = await pavers(
  catalog.zones.find((block) => block.id === 'chunk-n2-n3').url,
);
assert(
  distant.streets.length > 0 &&
    distant.buildings.length === 2 &&
    close.buildings.length === 2,
);
for (const [name, model] of [
  ['far', distant],
  ['near', close],
]) {
  verifyTyres(
    'college/materials-cars',
    5,
    [...distant.streets, ...model.buildings],
    name,
  );
}
assert.equal(checkedCars.size, 113);
assert.equal(masks.size, 24);
console.log(
  'Car contacts',
  checkedCars.size,
  'cars',
  masks.size,
  'red maps',
  [...masks].reduce((sum, m) => sum + m.image.data.byteLength, 0),
  'bytes before mipmaps',
);
