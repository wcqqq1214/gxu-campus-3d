// Check the delivered, quantized geometry. A Blender ray can agree with
// its own source even when the independently compressed base has moved.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DoubleSide, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const manifest = JSON.parse(readFileSync('public/data/models.json'));
async function visit(path, filter, process) {
  const raw = readFileSync(path);
  const end = raw.readUInt32LE(12) + 20;
  const doc = JSON.parse(raw.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, raw.subarray(end + 8));
  for (const o of doc.nodes) {
    if (o.mesh == null) continue;
    for (const prim of doc.meshes[o.mesh].primitives) {
      const name = doc.materials[prim.material].name;
      if (!filter(o, name)) continue;
      assert(!o.matrix && !o.scale && !o.translation && !o.rotation, o.name);
      const geo = decode(prim);
      process(o, name, geo.attributes.position.array, geo.index.array, geo);
      geo.dispose();
    }
  }
}

// Automatic phone quality uses the base wing even for close visits. Check
// every triangle of the registered sign against the southeast eave itself.
const civilWing = manifest.zones.find((z) => z.id === 'chunk-n2-n3');
for (const [lod, asset] of [
  ['base', manifest.base],
  ['near', civilWing],
]) {
  const eaves = [],
    points = [];
  await visit(
    'public/' + asset.url,
    (o, name) =>
      o.name === civilWing.id && (name === 'libraryInk' || name === 'gateTrim'),
    (_o, name, p, index, g) => {
      if (name === 'gateTrim') eaves.push(new MeshBVH(g));
      else
        for (let i = 0; i < index.length; i += 3) {
          const p0 = new Vector3();
          for (let j = i; j < i + 3; j++)
            p0.add(new Vector3().fromArray(p, index[j] * 3));
          points.push(p0.divideScalar(3));
        }
    },
  );
  assert.equal(points.length, 1144, 'Civil southeast lettering ' + lod);
  const inward = new Vector3(-7.1, 0, -8.72).normalize();
  for (const pt of points) {
    const ray = new Ray(pt, inward);
    const depth = Math.min(
      ...eaves.map(
        (mesh) =>
          mesh.raycastFirst(ray, DoubleSide, 0, 0.106)?.distance ?? Infinity,
      ),
    );
    assert(
      depth > 0.036 && depth < 0.074,
      lod + ' Civil sign off eave ' + [pt.x, pt.y, pt.z, depth],
    );
  }
  console.log(
    lod,
    'Civil southeast lettering',
    points.length,
    'supported triangles',
  );
}

// The sports doorway is on a diagonal return. Test both models at the
// real board plane. A missing sign or doubled offset fails these rays.
{
  const wing = manifest.zones.find((z) => z.id === 'chunk-n1-n2');
  const sx = -163.19937058,
    sn = -438.116558;
  const c = Math.cos(0.73833878855),
    s = Math.sin(0.73833878855);
  const stone = [],
    slab = [];
  const height = (surfaces, x, n, limit) => {
    const ray = new Ray(new Vector3(x, limit, -n), new Vector3(0, -1, 0));
    return Math.max(
      ...surfaces.map(
        (b) => b.raycastFirst(ray, DoubleSide, 0, limit)?.point.y ?? -Infinity,
      ),
    );
  };
  await visit(
    'public/' + manifest.fitments.url,
    (o) =>
      ['college/sports-walk', 'college/sports-stone'].includes(
        o.extras?.GXU_Fitment,
      ),
    (o, name, p, idx, g) =>
      (o.extras.GXU_Fitment.endsWith('walk') ? slab : stone).push(
        new MeshBVH(g),
      ),
  );
  for (const [lod, asset] of [
    ['base', manifest.base],
    ['near', wing],
  ]) {
    const returnWall = [],
      floor = [],
      glyphs = [];
    await visit(
      'public/' + asset.url,
      (o, name) =>
        o.name === wing.id &&
        [
          'sportsCollegeCreamStone',
          'sportsCollegeLettering',
          'paleRoof',
        ].includes(name),
      (_o, name, p, idx, g) => {
        if (name === 'sportsCollegeCreamStone') returnWall.push(new MeshBVH(g));
        else if (name === 'paleRoof') floor.push(new MeshBVH(g));
        else
          for (let i = 0; i < idx.length; i += 3) {
            const q = new Vector3();
            for (let j = 0; j < 3; j++)
              q.add(new Vector3().fromArray(p, idx[i + j] * 3));
            glyphs.push(q.divideScalar(3));
          }
      },
    );
    assert.equal(glyphs.length, 1317, 'Sports College lettering ' + lod);
    for (const q of glyphs) {
      const ray = new Ray(q, new Vector3(-s, 0, -c));
      const d = Math.min(
        ...returnWall.map(
          (m) =>
            m.raycastFirst(ray, DoubleSide, 0, 0.081)?.distance ?? Infinity,
        ),
      );
      assert(Math.abs(d - 0.032) < 0.008, 'Sports sign clearance ' + [lod, d]);
    }
    for (const u of [-1.13, 0, 1.13]) {
      const at = (v) =>
        height(
          [...returnWall, ...floor, ...slab, ...stone],
          sx + c * u - s * v,
          sn + s * u + c * v,
          1.72,
        );
      assert(Math.abs(at(0.527) - 1.34) < 0.008);
      assert(Math.abs(at(-0.638) - 1.205) < 0.008);
      let last = at(-0.91);
      assert(
        last > 1.066 && last < 1.184,
        'Sports College lower riser lost ' + last,
      );
      for (let j = 1; j <= 30; j++) {
        const y = at(-0.91 - j * 0.061);
        assert(
          Math.abs(y - last) < 0.014,
          'Sports entrance break ' + [u, j, y, last],
        );
        last = y;
      }
    }
    console.log(
      lod,
      'Sports College 1317 supported glyph triangles and 2 thresholds',
    );
  }
  for (const n of [-413.918, -391.97])
    for (const dn of [-1.062, 0, 1.062]) {
      let last = height(slab, -154.01, n + dn, 3.2);
      assert(Math.abs(last - 2.242) < 0.024);
      for (let k = 1; k <= 120; k++) {
        const y = height(slab, -154.01 + k * 0.0534, n + dn, 3.2);
        assert(
          y > last - 0.002 && y < last + 0.01,
          'Training slope gap ' + [k, y, last],
        );
        last = y;
      }
    }
  console.log('Training hall 720 samples on two independent approaches');
}

// Look through the actual west passage after each Draco compression. A
// flush panel, a buried threshold or a missing rear wall all fail this ray.
const classroom = manifest.zones.find((zone) => zone.id === 'chunk-n1-n3');
for (const [lod, asset] of [
  ['base', manifest.base],
  ['near', classroom],
]) {
  const probes = [0, 1, 2, 3, 4].flatMap((j) =>
    [937.66, 938.2, 938.72].map((south) => ({
      ray: new Ray(
        new Vector3(-285, 5.03 + j * 3.3, south),
        new Vector3(1, 0, 0),
      ),
      distance: Infinity,
    })),
  );
  await visit(
    'public/' + asset.url,
    (o, name) => o.name === classroom.id && name.startsWith('classroom'),
    (_o, _name, _p, _ids, g) => {
      const surface = new MeshBVH(g);
      for (const probe of probes) {
        const hit = surface.raycastFirst(probe.ray, DoubleSide, 0, 8);
        if (hit) probe.distance = Math.min(probe.distance, hit.distance);
      }
    },
  );
  for (const { distance } of probes)
    assert(
      Math.abs(distance - 6.81) < 0.021,
      lod + ' Teaching 1 west recess ' + distance,
    );
  console.log(lod, 'Teaching 1 west passage', probes.length, 'open sights');

  // This is a different west entrance in the same zone. A narrow
  // fanlight caps a single passage below the five open galleries.
  const entry = [1014.18, 1015, 1015.82].flatMap((south) =>
    [2.82, 3.58, 4.45].map((height) => ({
      ray: new Ray(new Vector3(-285, height, south), new Vector3(1, 0, 0)),
      distance: Infinity,
    })),
  );
  await visit(
    'public/' + asset.url,
    (o, name) =>
      o.name === classroom.id &&
      ['dark', 'gateStone', 'tenTrim', 'tenGlass'].includes(name.split('.')[0]),
    (_o, _name, _p, _ids, g) => {
      const surface = new MeshBVH(g);
      for (const probe of entry) {
        const hit = surface.raycastFirst(probe.ray, DoubleSide, 0, 8);
        if (hit) probe.distance = Math.min(probe.distance, hit.distance);
      }
    },
  );
  for (const { distance } of entry)
    assert(
      Math.abs(distance - 7.116) < 0.022,
      lod + ' Mechanical west recess ' + distance,
    );
  console.log(lod, 'Mechanical west recess', entry.length, 'open sights');

  // The workshop front sits on a higher terrace than its service yard.
  // Verify the ramp at the roll-up door and the original rear landing.
  const gate = [-228.39, -226.97, -225.56].flatMap((x) =>
    [0.058, 0.5, 0.948].map((d) => [x, 1043.509 - d, 1.42 - 0.06 * d]),
  );
  for (const [mat, locations] of [
    ['gateStone', gate],
    ['stone', [[-235.317, 1067.63, 0.29]]],
  ]) {
    const actual = locations.map(() => -Infinity);
    await visit(
      'public/' + asset.url,
      (o, name) => o.name === classroom.id && name.split('.')[0] === mat,
      (_o, _n, _p, _i, g) => {
        const slab = new MeshBVH(g);
        for (const [i, [x, south]] of locations.entries()) {
          const probe = new Ray(
            new Vector3(x, 2.01, south),
            new Vector3(0, -1, 0),
          );
          const hit = slab.raycastFirst(probe, DoubleSide, 0, 2.1);
          if (hit) actual[i] = Math.max(actual[i], hit.point.y);
        }
      },
    );
    locations.forEach(([x, south, h], i) =>
      assert(
        Math.abs(actual[i] - h) < 0.009,
        lod + ' training entrance ' + [mat, x, south, actual[i], h],
      ),
    );
  }
  console.log(
    lod,
    'Training centre shutter ramp and lower rear landing seated',
  );
}

// A terrain vertex is just under the last paving course at the lecture hall.
const lectureSeam = [156.12, 157.22, 157.88, 159.62, 161.56].map((x) => ({
  ray: new Ray(new Vector3(x, 1.4, -521.933), new Vector3(0, -1, 0)),
  grass: -Infinity,
  paving: -Infinity,
}));
function sampleLecture(geometry, key) {
  const tree = new MeshBVH(geometry.clone());
  for (const point of lectureSeam) {
    const hit = tree.raycastFirst(point.ray, DoubleSide, 0, 1.4);
    if (hit) point[key] = Math.max(point[key], hit.point.y);
  }
  tree.geometry.dispose();
}

const bins = new Map();
const stats = new Map();
const key = (i, j) => (i + 2048) * 8192 + j;
const cell = (x) => Math.floor(x / 2);
const path = process.argv[2] ?? 'public/' + manifest.fitments.url;
// The two aligned gates in the former Xingjian teaching courts have different
// axes and datums. Test the through route on both delivery meshes, including
// the new fitments, instead of inferring clearance from the plan footprints.
async function northPassages(path) {
  const group = 'north-campus/',
    records = JSON.parse(readFileSync('public/data/buildings.json'));
  const zone = manifest.zones.find((z) => z.id === 'chunk-p0-p3');
  function wing(side) {
    const id = group + 'teaching-' + side + '-middle';
    const b = records.find((item) => item.id === id);
    assert.equal(b.chunk, zone.id);
    const {
      center: [x, y],
      u: [ux, uy],
      bounds: [, front, , back],
    } = b.northForm.frame;
    return {
      id,
      front,
      back,
      at: (u, v, z) =>
        new Vector3(x + u * ux - v * uy, b.elevation + z, -y - u * uy - v * ux),
      forward: new Vector3(-uy, 0, -ux),
    };
  }
  const top = wing('north'),
    bottom = wing('south');
  const walls = [],
    metal = [],
    paving = [],
    road = [];
  await visit(
    path,
    (o) => {
      const key = o.extras?.GXU_Fitment;
      return (
        key === top.id ||
        key === bottom.id ||
        key === 'north-passages' ||
        /^north-campus\/(sixteen|south)-(lights|metal)$/.test(key)
      );
    },
    (o, _name, _xyz, _index, g) => {
      const key = o.extras.GXU_Fitment;
      const surface = new MeshBVH(g);
      if (key === 'north-passages') paving.push(surface);
      else walls.push(surface);
      if (key === group + 'sixteen-metal') metal.push(surface);
    },
  );
  assert.equal(walls.length, 6);
  assert.equal(paving.length, 1);
  assert.equal(metal.length, 1);
  const hit = (collection, ray, distance) =>
    Math.min(
      Infinity,
      ...collection.map(
        (mesh) =>
          mesh.raycastFirst(ray, DoubleSide, 0, distance)?.distance ?? Infinity,
      ),
    );
  const face = (u, h, collection = metal) => {
    const ray = new Ray(top.at(u, top.front - 3, h), top.forward);
    return 3 - hit(collection, ray, 4);
  };
  // The six letters must remain on a small board, with a single twin fan
  // on its right. No large duplicate fascia or stacked units at ground level.
  for (const u of [-0.493, -0.28, 0, 0.318, 0.493]) {
    const depth = face(u, 4.104);
    assert(depth > 0.862 && depth < 0.923, 'No.16 name board ' + [u, depth]);
  }
  for (const u of [-1.243, -0.65, 0.65, 1.097])
    assert(!Number.isFinite(face(u, 4.103)), 'No.16 overwide board ' + u);
  for (const h of [4.11, 4.513])
    assert(face(1.714, h) > 1.267, 'No.16 twin fan ' + h);
  for (const h of [1.55, 2.44])
    assert(face(4.34, h, walls) < 0.346, 'No.16 duplicate condenser ' + h);

  for (const [lod, asset] of [
    ['base', manifest.base],
    ['near', zone],
  ]) {
    const solids = [];
    await visit(
      'public/' + asset.url,
      (o, name) =>
        o.name === zone.id ||
        (o.name === 'north-campus-roads' && name === 'path'),
      (o, _name, _xyz, _ids, g) => {
        (o.name === zone.id ? solids : road).push(new MeshBVH(g));
      },
    );
    assert(solids.length >= 5);
    let clear = 0;
    for (const w of [top, bottom])
      for (const x of [-1.95, -0.97, 0, 0.97, 1.95])
        for (const z of [0.24, 1.56, 2.913]) {
          const ray = new Ray(w.at(x, w.front - 0.94, z), w.forward);
          const distance = hit(
            [...walls, ...solids],
            ray,
            w.back - w.front + 1.7,
          );
          assert(
            !Number.isFinite(distance),
            lod + ' blocked ' + [w.id, x, z, distance],
          );
          clear++;
        }
    console.log(lod, 'North teaching courts', clear, 'open sights');
  }
  assert(road.length > 0);
  const down = new Vector3(0, -1, 0);
  let samples = 0;
  for (const x of [
    -3.307, -2.431, -1.617, 0, 1.366, 2.284, 3.456, 7.433, 9.552, 11.312,
    12.725,
  ]) {
    let last;
    for (let i = 0; i <= 40; i++) {
      const ray = new Ray(
        bottom.at(x, bottom.front - (0.132 + i * 0.134), 0.721),
        down,
      );
      const depth = hit([...paving, ...road], ray, 0.82);
      assert(
        Number.isFinite(depth) && depth > 0.362 && depth < 0.764,
        'South walk ' + [x, i, depth],
      );
      if (last != null)
        assert(
          Math.abs(last - depth) < 0.07,
          'South walk joint ' + [x, i, last, depth],
        );
      last = depth;
      samples++;
    }
  }
  console.log(
    'Teaching 16 nameplate, twin fan and',
    samples,
    'south approach samples',
  );
}
await northPassages(path);

let westApron;
await visit(
  path,
  (o) =>
    /^(?:(?:approach|markings)\/|huicui\/(?:dropoff|passage|corner|inner|south)$|college\/six-(?:north|east|west|infill)$|college\/four-(?:curb|steps|lines)$|college\/five-shoulder$|college\/math-(?:path|front|pavers|inlays)$|college\/(?:arts-(?:plaza|walk)|civil-(?:apron|walk)|aula-walk|network-walk|ten-paving|mech-walk|training-square|shuttle-lawn|junwu-walk|electric-plaza|food-court|lab-square|eleven-walk|one-walk|two-walk|three-walk|three-bikes|red-house-walk)$|college\/computing-(?:walks|pavers|bikes|inlays)$)/.test(
      o.extras?.GXU_Fitment,
    ),
  (o, _name, p, ids, geo) => {
    const name = o.extras.GXU_Fitment;
    if (name === 'approach/lecture') sampleLecture(geo, 'paving');
    if (name === 'approach/west-gate') westApron = new MeshBVH(geo.clone());
    const paint = name.startsWith('markings/');
    const points = [];
    stats.set(name, { paint, points });
    for (let j = 0; j < ids.length; j += 3) {
      const a = 3 * ids[j],
        b = 3 * ids[j + 1],
        c = 3 * ids[j + 2];
      const area =
        (p[b] - p[a]) * (p[c + 2] - p[a + 2]) -
        (p[c] - p[a]) * (p[b + 2] - p[a + 2]);
      if (Math.abs(area) < 1e-7) continue; // vertical reveals
      const x = (p[a] + p[b] + p[c]) / 3,
        y = (p[a + 1] + p[b + 1] + p[c + 1]) / 3,
        z = (p[a + 2] + p[b + 2] + p[c + 2]) / 3;
      function probe(x, z) {
        const loc = key(cell(x), cell(z));
        const samples = bins.get(loc) ?? [];
        const pt = {
          x,
          y,
          z,
          ground: -Infinity,
          street: -Infinity,
          surface: name === 'markings/lecture' ? 'road' : 'asphalt',
        };
        samples.push(pt);
        bins.set(loc, samples);
        return pt;
      }
      const pt = probe(x, z);
      // Separately quantized base patches may leave a sub-centimetre
      // seam beneath a continuous slab. Require *both* banks at the same
      // elevation, without allowing this tolerance for lane markings.
      if (!paint)
        pt.rim = [
          probe(x, z - 0.007),
          probe(x, z + 0.007),
          probe(x - 0.007, z),
          probe(x + 0.007, z),
        ];
      points.push(pt);
    }
  },
);

// The canopy uprights are in the gate's two Draco LODs. Neither one
// shares vertex quantization or a coordinate range with the stone apron.
assert(westApron);
const pole = (o, name) =>
  o.extras?.landmark === 'west-gate' && name.split('.')[0] === 'aluminium';
function checkCanopies(p, level) {
  const ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
  const offsets = [];
  for (let i = 0; i < p.length; i += 3) {
    const [x, y, z] = p.subarray(i, i + 3);
    if (x >= -818.7 || y >= 1.6 || (z >= 226 && z <= 239)) continue;
    ray.origin.set(x, y + 0.12, z);
    const hit = westApron.raycastFirst(ray, DoubleSide, 0, 0.24);
    assert(hit, level + ' canopy outside paving');
    offsets.push(Math.round((y - hit.point.y) * 1000));
  }
  assert(offsets.length >= 80 && offsets.every((d) => Math.abs(d) <= 6));
  console.log(
    level,
    'west canopy feet (mm)',
    Math.min(...offsets),
    Math.max(...offsets),
  );
  return true;
}
let near = false,
  far = false;
const west = manifest.landmarks.find((m) => m.id === 'west-gate');
await visit('public/' + west.url, pole, (_o, _name, p) => {
  near = checkCanopies(p, 'near');
});
await visit(
  'public/' + manifest.base.url,
  (o, name) =>
    pole(o, name) ||
    ((['terrain.001', 'roads.001'].includes(o.name) ||
      o.name.startsWith('paving-campus-verge')) &&
      ['grass', 'asphalt', 'road', 'roadYellow'].includes(name)) ||
    (o.name?.startsWith('site-civil-main-front-connection') &&
      name === 'path') ||
    (o.name?.startsWith('site-computer-north') && name === 'path') ||
    // The red Biyun walk rests on the raised lakeside lawn.
    ((o.name === 'green.001' || o.name?.startsWith('site-huixue-west-lawn')) &&
      name === 'green') ||
    (o.name?.startsWith('site-road-east-teaching') &&
      name === 'roadEastTeaching') ||
    ((o.name?.startsWith('site-mainwalk-') ||
      o.name?.startsWith('site-west-walk-')) &&
      ['yucaiSidewalkAggregate', 'pavingRed'].includes(name)),
  (o, name, p, ids, geo) => {
    if (o.name === 'terrain.001' && name === 'grass')
      sampleLecture(geo, 'grass');
    if (pole(o, name)) {
      far = checkCanopies(p, 'far');
      return;
    }
    for (let j = 0; j < ids.length; j += 3) {
      const a = 3 * ids[j],
        b = 3 * ids[j + 1],
        c = 3 * ids[j + 2];
      const x = p[a],
        z = p[a + 2],
        ux = p[b] - x,
        uz = p[b + 2] - z,
        vx = p[c] - x,
        vz = p[c + 2] - z;
      const area = ux * vz - uz * vx;
      if (Math.abs(area) < 1e-8) continue;
      const i1 = cell(Math.max(x, p[b], p[c])),
        l1 = cell(Math.max(z, p[b + 2], p[c + 2]));
      for (let i = cell(Math.min(x, p[b], p[c])); i <= i1; i++)
        for (let l = cell(Math.min(z, p[b + 2], p[c + 2])); l <= l1; l++) {
          const list = bins.get(key(i, l));
          if (!list) continue;
          for (const q of list) {
            const u = ((q.x - x) * vz - (q.z - z) * vx) / area,
              v = ((q.z - z) * ux - (q.x - x) * uz) / area;
            if (u < -0.00001 || v < -0.00001 || u + v > 1.00001) continue;
            const height = p[a + 1] * (1 - u - v) + p[b + 1] * u + p[c + 1] * v;
            q.ground = Math.max(q.ground, height);
            if (name === q.surface) q.street = Math.max(q.street, height);
          }
        }
    }
  },
);
assert(near && far);
for (const { ray, grass, paving } of lectureSeam) {
  assert(
    paving - grass > 0.008 && paving - grass < 0.04,
    'lecture landing at ' + ray.origin.x + ' m, clearance ' + (paving - grass),
  );
}
westApron.geometry.dispose();
assert.equal(stats.size, 65);
for (const key of ['four-curb', 'four-steps', 'four-lines', 'five-shoulder'])
  assert(stats.has('college/' + key));
for (const key of ['path', 'front', 'pavers', 'inlays'])
  assert(stats.has('college/math-' + key));
for (const key of [
  'aula-walk',
  'arts-plaza',
  'arts-walk',
  'civil-apron',
  'civil-walk',
  'network-walk',
  'one-walk',
  'mech-walk',
  'training-square',
  'shuttle-lawn',
  'junwu-walk',
  'electric-plaza',
  'food-court',
  'lab-square',
  'eleven-walk',
  'two-walk',
  'three-walk',
  'three-bikes',
  'red-house-walk',
  'ten-paving',
])
  assert(stats.has('college/' + key));
for (const key of ['walks', 'pavers', 'bikes', 'inlays'])
  assert(stats.has('college/computing-' + key));
for (const key of ['north', 'east', 'west', 'infill'])
  assert(stats.has('college/six-' + key));
for (const key of ['dropoff', 'passage', 'corner', 'inner', 'south'])
  assert(stats.has('huicui/' + key));
for (const key of [
  'hall-north',
  'hall-south',
  'hall-west',
  'west-wing',
  'north-promenade',
  'east-returns',
  'east-lake-red',
  'east-lake-stone',
  'hall-kerb',
  'huixue',
])
  assert(stats.has('approach/' + key));
assert(stats.has('approach/west-gate'));
assert(stats.has('approach/lecture'));
assert(stats.has('markings/lecture'));
for (const [name, { points, paint }] of stats) {
  assert(
    name === 'college/six-infill' ? points.length === 6 : points.length > 40,
    name,
  );
  let seams = 0;
  for (const q of points) {
    if (paint || Number.isFinite(q.ground)) continue;
    for (const i of [0, 2]) {
      const a = q.rim[i].ground,
        b = q.rim[i + 1].ground;
      if (Math.abs(a - b) < 0.018) {
        q.ground = (a + b) / 2;
        seams++;
        break;
      }
    }
  }
  const offsets = points.map((q) => q.y - (paint ? q.street : q.ground));
  // The training terrace is retained against a lower service yard. The
  // backfill rises 1.46 m over that datum. The skirt extends 1.817 m.
  const fill =
    name === 'college/training-square'
      ? 1.48
      : name === 'huicui/dropoff'
        ? 1.22
        : 0.92;
  const miss = points.filter((q, i) => {
    if (
      name === 'approach/east-lake-red' &&
      q.x > 579 &&
      q.x < 586 &&
      q.z > 131 &&
      q.z < 152
    ) {
      // The 1.58 m retaining face must extend below the Biyun bank.
      return offsets[i] < 0.007 || offsets[i] > 1.36;
    }
    if (name === 'college/aula-walk') {
      // Only the raised east stair has a 2.16 m skirt. Keep the west
      // walkway above the local crest in the coarser campus terrain.
      const stair =
        q.x > -368.04 && q.x < -363.96 && Math.abs(q.z - 635.057) < 1.58;
      return offsets[i] < 0.02 || offsets[i] > (stair ? 1.91 : fill);
    }
    return (
      offsets[i] < (paint ? 0.001 : -0.003) ||
      offsets[i] > (paint ? 0.036 : fill)
    );
  });
  console.log(
    name,
    points.length,
    'δ',
    Math.min(...offsets).toFixed(4),
    Math.max(...offsets).toFixed(4),
    'seams',
    seams,
    'miss',
    miss.length,
  );
  if (miss.length) {
    console.error(miss.slice(0, 2));
    process.exitCode = 1;
  }
}
