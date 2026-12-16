// Follow the road past the library's south entrance in the released model.
// Feet, brick joints and grass are independently quantized in the two GLBs.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { DoubleSide, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const prefix = 'college/library-';
const profile = JSON.parse(
  readFileSync('data/library-south-road-profile.json'),
);
const {
  sections,
  markings: { crossing, tactile },
} = profile;
const walk = ['plum', 'south-ramp', 'red'];

function north(x) {
  const i = sections.findIndex(([e]) => e > x);
  const j = i < 0 ? sections.length - 1 : Math.max(1, i);
  const [a, m] = sections[j - 1],
    [b, n] = sections[j];
  return m + ((n - m) * (x - a)) / (b - a);
}

// E is the easting at the centre line of the road. Positive distance
// points towards the library. Bisect the turns in the surveyed alignment.
function station(e) {
  const a = Math.atan2(north(e + 4) - north(e - 4), 8);
  const x = Math.sin(a),
    y = Math.cos(a),
    n = north(e);
  return (d) => [e - d * x, n + d * y];
}

// Load only base tiles crossing this street. GLB coordinates are (E, height, -N).
export async function streetSurfaces(
  url,
  names,
  [west, east, south, north],
  inspect,
) {
  const bytes = readFileSync('public/' + url);
  const offset = 20 + bytes.readUInt32LE(12);
  const gltf = JSON.parse(bytes.toString('utf8', 20, offset));
  const decode = await createPrimitiveDecoder(gltf, bytes.subarray(offset + 8));
  const meshes = {};
  for (const node of gltf.nodes) {
    if (!Object.hasOwn(names, node.name)) continue;
    assert(
      !node.matrix && !node.translation && !node.rotation && !node.scale,
      node.name,
    );
    for (const p of gltf.meshes[node.mesh].primitives) {
      const { name } = gltf.materials[p.material];
      if (!names[node.name].includes(name)) continue;
      const { min, max } = gltf.accessors[p.attributes.POSITION];
      if (min[0] > east || max[0] < west || min[2] > -south || max[2] < -north)
        continue;
      const g = decode(p);
      inspect?.(node.name, gltf, p, g);
      (meshes[name] ??= []).push(new MeshBVH(g));
    }
  }
  return meshes;
}

export function streetFitments(
  { objects, read, geometry, doc },
  prefix,
  finishes,
  inspect,
) {
  if (!doc) {
    const file = readFileSync('public/' + read('models').fitments.url);
    doc = JSON.parse(file.toString('utf8', 20, 20 + file.readUInt32LE(12)));
  }
  const parts = {};
  for (const [key, finish] of Object.entries(finishes)) {
    const id = prefix + key;
    const g = geometry(id);
    const primitive = doc.meshes[objects.get(id).mesh].primitives[0];
    assert.equal(
      doc.materials[primitive.material].name,
      finish,
      id + ' finish',
    );
    inspect?.(id, doc, primitive, g);
    parts[key] = [new MeshBVH(g)];
  }
  return parts;
}

export function surfaceProbe(parts) {
  const ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
  return function top(name, [x, n], start = 8) {
    ray.origin.set(x, start, -n);
    let highest = -Infinity;
    for (const layer of parts[name]) {
      const hit = layer.raycastFirst(ray, DoubleSide);
      if (hit) highest = Math.max(highest, hit.point.y);
    }
    return highest;
  };
}

function checkPaving(parts, top) {
  // Test each triangle after decompression, including its outer corners.
  // A centroid alone misses narrow cuts through the wall at E231.
  const a = new Vector3(),
    b = new Vector3(),
    c = new Vector3();
  const centre = new Vector3(),
    test = new Vector3(),
    normal = new Vector3();
  let faces = 0;
  for (const name of [...walk, 'lane', 'flags']) {
    const side = name === 'lane' || name === 'flags';
    const {
      attributes: { position },
      index,
    } = parts[name][0].geometry;
    for (let i = 0; i < index.count; i += 3) {
      a.fromBufferAttribute(position, index.getX(i));
      b.fromBufferAttribute(position, index.getX(i + 1));
      c.fromBufferAttribute(position, index.getX(i + 2));
      centre
        .copy(a)
        .add(b)
        .add(c)
        .multiplyScalar(1 / 3);
      normal.subVectors(b, a).cross(test.subVectors(c, a)).normalize();
      // The concrete and flagstone runs also include vertical foundations.
      if (side && Math.abs(normal.y) < 0.05) continue;
      const en = [centre.x, -centre.z];
      assert(
        normal.y > 0.97,
        'Inverted or steep ' + name + ' at ' + [...en, normal.y],
      );
      assert(
        top(name, en) - centre.y < 0.006,
        'Overlapping ' + name + ' faces at ' + en,
      );
      for (const v of [centre, a, b, c]) {
        test.lerpVectors(centre, v, 0.925);
        const pos = [test.x, -test.z];
        const excess = top('grass', pos) - test.y;
        assert(
          excess < 0.003,
          'Grass through ' + name + ' at ' + [...pos, excess],
        );
        if (side) {
          const lip = top('path', pos) - test.y;
          assert(
            lip < 0.003,
            'Old path through ' + name + ' at ' + [...pos, lip],
          );
        }
      }
      faces++;
    }
  }
  return faces;
}

function approaches(top) {
  let stations = 0;
  for (const side of [-1, 1]) {
    let last;
    for (let x = 157; x < 295; x += 0.25) {
      const at = station(x);
      const material = x < 225.64 ? 'plum' : x < 230.97 ? 'south-ramp' : 'red';
      const y = top(material, at(5.55 * side));
      assert(
        Number.isFinite(y) &&
          (last === undefined || Math.abs(y - last) < 0.052),
        'Library sidewalk break ' + [side, x, last, y],
      );
      last = y;
      // Check a full strip of paving on either side of the centre trace.
      // It narrows to roughly 1.3 m beside the last block of the high wall.
      let run = 0;
      for (let j = 0; j < 49; j++) {
        const pos = at(side * (3.86 + j * 0.1));
        if (Number.isFinite(top(material, pos))) run++;
        else if (run) break;
      }
      const width =
        side > 0 && x >= 225 && x < 240
          ? x < 231
            ? 2
            : 1.2
          : x < 240
            ? 2.4
            : 2.9;
      assert(run * 0.1 >= width, 'Library width at ' + [side, x, run * 0.1]);
      if (x < tactile.to - 0.3)
        assert(
          Number.isFinite(top('tactile', at(side * tactile.offset))),
          'Missing tactile strip ' + [side, x],
        );
      stations++;
    }
    for (const [x, a, b] of [
      [225.64, 'plum', 'south-ramp'],
      [230.97, 'south-ramp', 'red'],
    ]) {
      for (const d of [5.22, 5.77, 6.27]) {
        const lip =
          top(a, station(x - 0.032)(d * side)) -
          top(b, station(x + 0.032)(d * side));
        assert(
          Math.abs(lip) < 0.012,
          'Stone-to-brick joint ' + [x, side, d, lip],
        );
      }
    }
  }
  // The south retaining skirt is 85 cm deep. At the bridge exit the old
  // ground falls two metres below the walk unless its missing bank is filled.
  for (let x = 230; x <= 232.25; x += 0.125) {
    const at = station(x);
    const edge = Math.max(top('red', at(-8.05)), top('south-ramp', at(-8.05)));
    for (const d of [-8.34, -8.45, -8.56, -8.67, -8.78]) {
      const p = at(d);
      const ground = Math.max(
        top('grass', p),
        top('red', p),
        top('south-ramp', p),
      );
      assert(
        Math.abs(ground - edge) < 0.76,
        'Open south embankment ' + [x, d, ...p, ground, edge],
      );
    }
  }
  for (const d of [4.21, 5.55, 6.83]) {
    const lip =
      top('red', station(295.14)(d)) -
      top('yucaiSidewalkAggregate', station(295.23)(d));
    assert(
      Math.abs(lip) < 0.027,
      'East return to the existing red walk ' + [d, lip],
    );
  }
  return stations;
}

function crossingAndReturn(read, top) {
  const {
    origin: [x, n],
    angle,
  } = read('buildings').find((b) => b.landmark === 'library').architecture;
  const c = Math.cos(angle),
    s = Math.sin(angle);
  const here = (u, v) => [x + c * u - s * v, n + s * u + c * v];
  for (const k of [-2.2, -1.1, 0, 1.1, 2.2]) {
    const at = station(crossing.station + k);
    for (const side of [-1, 1]) {
      for (let i = 0; i < crossing.reach; i++) {
        const stripe = at(side * (i + 0.5) * crossing.pitch);
        const lift = top('roadWhite', stripe) - top('asphalt', stripe);
        assert(
          lift > 0.002 && lift < 0.029,
          'Crossing bar ' + [...stripe, lift],
        );
      }
      const road = top('asphalt', at(side * 3.68));
      const stone = top('south-kerb', at(side * 3.87));
      const red = top('red', at(side * 4.12));
      assert(
        Math.abs(road - stone) < 0.048 && Math.abs(stone - red) < 0.013,
        'Crossing kerb ' + [k, side, road, stone, red],
      );
    }
  }
  // The photographed red path cuts obliquely through two separate lawns
  // and meets the existing grey path below the east end of the terrace.
  for (let i = 0; i < 15; i++) {
    const t = (i + 0.5) / 15;
    const u = 26.17 + 5.195 * t,
      v = -52.226 + 3.21 * t;
    let last;
    for (let j = 0; j <= 40; j++) {
      const pos = here(
        u + ((30.17 + 4.81 * t - u) * j) / 40,
        v + ((-60.44 + 1.04 * t - v) * j) / 40,
      );
      const h = top('red', pos);
      if (j === 0) last = top('path', here(u, v + 0.101));
      assert(Math.abs(h - last) < 0.039, 'Red link at ' + [...pos, h, last]);
      last = h;
    }
  }
  for (const u of [25, 37]) {
    const pos = here(u, -55.15);
    assert(
      Number.isFinite(top('south-lawn', pos)) &&
        !Number.isFinite(top('red', pos)),
      'Misplaced lawn ' + u,
    );
  }
}

function streetFurniture(objects, read, top) {
  const plan = read('streetscape');
  const lamps = JSON.parse(objects.get(prefix + 'red').extras.GXU_LampSeats);
  const trees = JSON.parse(
    objects.get(prefix + 'avenue').extras.GXU_CourtTrees,
  );
  assert.equal(lamps.length, 4);
  const placed = new Set(plan.lamps.map((a) => JSON.stringify(a)));
  for (const row of lamps) {
    const [x, n, z] = row;
    assert(
      placed.delete(JSON.stringify(row)) &&
        Math.abs(top('red', [x, n]) - z) < 0.004,
      'Street lamp seat ' + row,
    );
  }
  const paver = (x, n) => Math.max(top('red', [x, n]), top('plum', [x, n]));
  for (const [x, n, , , y] of trees) {
    const lift = y - paver(x, n);
    assert(Math.abs(lift - 0.02) < 0.004, 'Tree well opening ' + [x, n, lift]);
    // Cast below the braces to check the four sloping sides of each grille.
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      const pt = [x + 0.415 * Math.cos(a), n + 0.415 * Math.sin(a)];
      const z = paver(...pt),
        d = top('avenue', pt, z + 0.057) - z;
      assert(d > 0.004 && d < 0.055, 'Tree grille ' + [...pt, d]);
    }
  }
  for (const group of [
    plan.lamps,
    plan.trees,
    plan.frontage,
    plan.pits,
    plan.wells,
    read('vegetation'),
  ]) {
    for (const [x, n] of group) {
      if (x < 149 || x > 304 || Math.abs(n - north(x)) > 12) continue;
      assert(
        !Number.isFinite(top('asphalt', [x, n])),
        'Tree or lamp on the library road ' + [x, n],
      );
    }
  }
  return [trees.length, lamps.length];
}

export async function verifyLibraryStreets({ objects, read, geometry, doc }) {
  const names = {
    'roads.001': ['asphalt', 'path', 'roadWhite'],
    'infra-approach-bocui-bridge': ['asphalt', 'grass', 'path', 'tactile'],
    'site-mainwalk-0--2.001': ['yucaiSidewalkAggregate'],
    'terrain.001': ['grass'],
    'paving-campus-verge-0-m2': ['grass'],
  };
  const parts = await streetSurfaces(
    read('models').base.url,
    names,
    [120, 320, -590, -400],
  );
  assert(parts.grass?.length >= 3, 'Missing underpass or library ground tiles');
  Object.assign(
    parts,
    streetFitments({ objects, read, geometry, doc }, prefix, {
      red: 'yucaiSidewalkAggregate',
      plum: 'libraryBocuiBrick',
      'south-ramp': 'librarySideSlabs',
      lane: 'libraryBroomFinish',
      flags: 'librarySideSlabs',
      'south-kerb': 'campusPavement',
      'south-lawn': 'campusPavement',
      avenue: 'campusPavement',
    }),
  );
  parts.grass.push(...parts['south-lawn']);
  const top = surfaceProbe(parts);
  const count = approaches(top);
  crossingAndReturn(read, top);
  const [trees, lamps] = streetFurniture(objects, read, top);
  const faces = checkPaving(parts, top);
  for (const layer of new Set(Object.values(parts).flat()))
    layer.geometry.dispose();
  console.log(
    'Library south road',
    count,
    'stations',
    faces,
    'paver faces',
    trees,
    'grilles',
    lamps,
    'lamp seats',
  );
}
