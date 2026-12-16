// Follow the road from Huixue's lawn past Huicui to Liangfeng Bridge.
import assert from 'node:assert/strict';
import { Box3, Triangle, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import {
  streetFitments,
  streetSurfaces,
  surfaceProbe,
} from './verify-library-streets.mjs';

const red = 'yucaiSidewalkAggregate';
const tiles = {
  'roads.001': ['asphalt', 'road', 'curb', 'roadYellow'],
  'site-west-walk-grid-1-1': [red, 'curb'],
  'site-west-walk-grid-2-1': [red, 'curb'],
  'site-west-walk-grid-2-2': [red, 'curb'],
  'site-road-west-bocui-press.001': ['westWalkRedBond', 'curb'],
  'site-west-walk-rongjiang-lawn': [red, 'curb'],
  'site-mainwalk--1--1.001': [red, 'curb'],
  'site-mainwalk--1--2.001': [red, 'curb'],
  'paving-campus-verge-sides': ['curb'],
  'paving-campus-verge-m1-m2': ['grass'],
  'paving-campus-verge-m1-m3': ['grass'],
  'terrain.001': ['grass'],
  'site-liangfeng-lake-bridge': [
    'path',
    'grass',
    'bridgeEdge',
    'bridgeJoint',
    'drainStone',
  ],
};

// Positive chainage here is the magnitude of the (negative) northing.
const axis = (z) =>
  z < 811.61
    ? -139.48865 + 0.020518 * (z - 512)
    : -133.34 + 0.161473 * (z - 811.61);
const at = (z, d = 0) => [axis(z) + d, -z];

function asphaltFinish(id, doc, primitive, g) {
  const driveway = id === 'huicui/dropoff';
  const material = doc.materials[primitive.material];
  if (!driveway && (id !== 'roads.001' || material.name !== 'asphalt')) return;
  assert.equal(material.name, 'asphalt', id);
  const { baseColorTexture: map, baseColorFactor: tint } =
    material.pbrMetallicRoughness;
  const texture = doc.textures?.[map?.index];
  const image = doc.images?.[texture?.source];
  assert(
    doc.bufferViews[image?.bufferView]?.byteLength > 0,
    id + ' missing asphalt map',
  );
  assert.deepEqual(tint ?? [1, 1, 1, 1], [1, 1, 1, 1], id + ' asphalt tint');
  assert(!g.attributes.color, id + ' asphalt has extra vertex tint');
  const { position, uv } = g.attributes;
  assert(
    uv?.count === position.count && (map.texCoord ?? 0) === 0,
    id + ' asphalt UVs',
  );
  // The original road UVs span campus-wide coordinates, with much coarser
  // Draco quantization than the driveway. Both repeat every four metres.
  let huixue = 0,
    hotel = 0,
    lane = 0;
  for (let i = 0; i < position.count; i++) {
    const e = position.getX(i),
      z = position.getZ(i);
    if (driveway || (e >= -128 && e <= -56 && z >= 585 && z <= 596)) hotel++;
    // Sample the near-horizontal lane, excluding bevels and paint returns.
    else if (
      Math.abs(e - axis(z)) < 3.8 &&
      g.attributes.normal.getY(i) > 0.995
    ) {
      if (z >= 464 && z <= 568) huixue++;
      else if (z >= 606 && z <= 818) lane++;
      else continue;
    } else continue;
    const error = Math.max(
      Math.abs(uv.getX(i) - e / 4),
      Math.abs(uv.getY(i) - 1 - z / 4),
    );
    assert(
      error < (driveway ? 0.015 : 0.09),
      id + ' asphalt UV projection ' + [e, -z, error],
    );
  }
  if (driveway) assert(hotel > 0, id + ' no driveway vertices');
  return { huixue, hotel, lane };
}

function clearance(parts, top) {
  // Inspect triangles, including the vertical ends that downward rays miss.
  // The navigation mesh remains in place, but the visible red brick and
  // both old kerbs must end before the entrance.
  const portal = new Box3(
    new Vector3(-96.15, -2, 593.3),
    new Vector3(-67.75, 9, 595.83),
  );
  const corridor = new Box3(
    new Vector3(-7.23, -2, 597.55),
    new Vector3(7.33, 9, 824.8),
  );
  const projected = new Triangle();
  for (const material of [red, 'westWalkRedBond', 'curb']) {
    for (const mesh of parts[material]) {
      mesh.shapecast({
        intersectsBounds: (box) =>
          portal.intersectsBox(box) ||
          (material !== 'curb' &&
            box.min.x < -120 &&
            box.max.x > -149 &&
            box.min.z < 826 &&
            box.max.z > 596),
        intersectsTriangle: (t) => {
          assert(
            !portal.intersectsTriangle(t),
            'Huicui entrance blocked by ' + material + ' at ' + t.a.toArray(),
          );
          if (material !== 'curb') {
            projected.copy(t);
            for (const p of [projected.a, projected.b, projected.c])
              p.x -= axis(p.z);
            assert(
              !corridor.intersectsTriangle(projected),
              'Red pavement on Rongjiang at ' + t.a.toArray(),
            );
          }
          return false;
        },
      });
    }
  }
  // Opposite lawn and both ends of the east-west pavement remain red.
  // Press-side tree openings lie north of the southernmost sample row.
  for (const [a, b, n] of [
    [-132, -56, -584.9],
    [-132, -103, -594.9],
    [-61, -57, -594.9],
    [-55, -43, -595.13],
  ]) {
    for (let e = a; e <= b; e += 0.4) {
      const p = [e, n],
        h = Math.max(top(red, p), top('westWalkRedBond', p));
      assert(
        Number.isFinite(h) && h > top('grass', p),
        'Missing red return ' + p,
      );
    }
  }
}

function roadHeight(top, z, d) {
  return top('asphalt', at(z, d));
}

function lanePaint(top) {
  // The twelve dashes facing Huixue share the inlaid road surface south
  // of the junction. The last stripe follows the turn at Liangfeng Bridge.
  const dashes = [
    ...Array.from({ length: 12 }, (_, i) => 466.3 + 9 * i),
    ...Array.from({ length: 23 }, (_, i) => 601.3 + 9 * i),
    818.14,
  ];
  for (const z of dashes) {
    const y = top('roadYellow', at(z));
    const west = roadHeight(top, z, -0.2),
      east = roadHeight(top, z, 0.2);
    assert(
      !Number.isFinite(roadHeight(top, z, 0)),
      'Paving under inlaid paint ' + at(z),
    );
    assert(
      Math.abs(y - west) < 0.023 && Math.abs(y - east) < 0.023,
      'Lost centre stripe at ' + at(z),
    );
  }
  // Check both former transverse cuts at 464 and 568 m and the surfaces
  // on either side, including the red walks bordering Huixue's lawn.
  for (let z = 450.03; z < 583; z += 0.25) {
    for (const d of [-3.6, -1.8, 1.8, 3.6]) {
      const p = at(z, d),
        y = top('asphalt', p);
      assert(
        Number.isFinite(y) && y > Math.max(top('grass', p), top(red, p)),
        'Interrupted Huixue carriageway ' + p,
      );
    }
  }
  for (let z = 599; z < 824; z += 0.5) {
    for (const d of [-3.3, -1.55, 1.55, 3.3]) {
      const p = at(z, d),
        y = roadHeight(top, z, d);
      assert(
        Number.isFinite(y) && y > top('grass', p),
        'Missing Rongjiang asphalt ' + p,
      );
    }
  }
}

function hotel(read, top) {
  const {
    origin: [e, n],
    angle,
    bounds,
  } = read('buildings').find((b) => b.landmark === 'huicui').architecture;
  const c = Math.cos(angle),
    s = Math.sin(angle);
  const here = (u, d) => [
    e + c * u - s * (bounds[3] + d),
    n + s * u + c * (bounds[3] + d),
  ];
  // Check the painted borders of the lobby hatch and the yellow diamonds.
  for (const u of [-8, -4, 0, 4, 8]) {
    for (const d of [4.31, 8.68]) {
      const p = here(u, d),
        y = top('lines', p) - top('dropoff', p);
      assert(y > 0.004 && y < 0.023, 'Missing hotel hatch ' + p);
    }
  }
  for (let i = -3; i <= 3; i++) {
    const p = here((i * 17.68) / 7, 6.495);
    assert(top('lines', p) > top('dropoff', p), 'Missing crosshatch ' + p);
  }
  // Probe the last few centimetres of the join on the decoded meshes.
  // A raised lip here casts a fine dark line right across the roadway.
  for (let i = -75; i <= 109; i++) {
    const p = here(0.16 * i, 13.88);
    const delta = top('dropoff', p) - top('asphalt', p);
    assert(
      delta > -0.012 && delta < 0.003,
      'Huicui road join ' + [...p, delta],
    );
  }
  for (let u = -11.2; u <= 17.6; u += 0.18) {
    let last;
    for (let i = 0; i <= 58; i++) {
      const d = 8.89 + i * 0.1,
        p = here(u, d);
      const street = top('asphalt', p),
        apron = top('dropoff', p);
      const y = d < 11.55 ? apron : Math.max(apron, street);
      assert(
        Number.isFinite(y) && y > top('grass', p),
        'Gap at hotel entrance ' + [u, d, ...p],
      );
      assert(
        last === undefined || Math.abs(last - y) < 0.041,
        'Hotel driveway step ' + [u, d, ...p, last, y],
      );
      last = y;
    }
  }
}

function crossing(top) {
  // Sample the faded bars along their length. Paint follows the crown of
  // the asphalt and crosses the tip of the original yellow dash.
  for (let z = 596.43; z < 600.9; z += 0.18) {
    for (let i = -4; i <= 4; i++) {
      const d = i * 0.773;
      for (const offset of [-0.13, 0, 0.13]) {
        const p = at(z, d + offset);
        const delta =
          top('drains', p) -
          Math.max(roadHeight(top, z, d + offset), top('roadYellow', p));
        assert(
          delta > 0.002 && delta < 0.034,
          'Floating or missing zebra stripe ' + [...p, delta],
        );
      }
      if (i === 4) continue;
      const gap = at(z, d + 0.3865);
      assert(
        !Number.isFinite(top('drains', gap)),
        'Joined crossing bars ' + gap,
      );
    }
  }
}

function frontage(top, planted) {
  const east = planted.filter(([x, n]) => x > axis(-n));
  assert.equal(east.length, 1, 'Tree at the No. 2 teaching building');
  const [[x, n]] = east;
  assert(Math.hypot(x + 129.8, n + 749.3) < 0.15, 'Misplaced No. 2 tree');
  assert(!Number.isFinite(top('courts', [x, n])), 'Covered concrete tree well');
  function court(p) {
    const y = top('courts', p);
    return Math.max(Math.abs(p[0] - x), Math.abs(p[1] - n)) < 0.61
      ? Math.max(y, top('drains', p))
      : y;
  }
  // The east side runs straight into the forecourts. Leave side streets
  // open, with the old red house apron and planting between No. 2 and No. 3.
  let sections = 0;
  for (const [from, to] of [
    [601.15, 672.72],
    [677.95, 711.95],
    [717.15, 723.45],
    [739.3, 772.88],
    [778.1, 821.58],
  ]) {
    for (let z = from; z <= to; z += 0.25) {
      const road = roadHeight(top, z, 3.6);
      for (const d of [3.9, 4.18, 4.55, 4.9]) {
        const p = at(z, d),
          h = court(p);
        assert(
          Number.isFinite(h) && h > top('grass', p),
          'Missing east court ' + p,
        );
        if (d === 3.9)
          assert(
            Math.abs(h - road) < 0.069,
            'Raised concrete at the gutter ' + [...p, h, road],
          );
      }
      sections++;
    }
  }
  for (let z = 723.65; z <= 739.1; z += 0.25) {
    const p = at(z, 4.36);
    assert(
      Math.abs(top('red-house-walk', p) - roadHeight(top, z, 3.5)) < 0.071,
      'Red house entrance ' + p,
    );
  }

  // Cross the short gaps between the courts as well, including the tie-ins
  // on either side of the red house. There must be no strip of bare soil.
  for (let z = 599; z < 821.6; z += 0.1) {
    const p = at(z, 4.23);
    const pavement = Math.max(
      top('road', p),
      court(p),
      top('red-house-walk', p),
    );
    assert(
      Number.isFinite(pavement) && pavement > top('grass', p),
      'Open east frontage ' + p,
    );
  }
  for (const z of [598.63, 675.38, 714.59, 775.52]) {
    for (const d of [4.3, 5.68, 7.5]) {
      const p = at(z, d);
      assert(
        Number.isFinite(top('road', p)) && top('road', p) > top('courts', p),
        'Blocked side road ' + p,
      );
    }
  }
  return sections;
}

function lakeside(objects, read, top, trees) {
  const lamps = JSON.parse(objects.get('huicui/lakeside').extras.GXU_LampSeats);
  const planted = trees.filter(([x, n]) => x < axis(-n));
  assert.equal(lamps.length, 8, 'Lakeside lamp seats');
  assert.equal(planted.length, 6, 'Lakeside tree wells');
  const positions = new Set(
    read('streetscape').lamps.map((l) => JSON.stringify(l)),
  );
  for (const lamp of lamps) {
    const [x, n, h] = lamp;
    assert(
      positions.delete(JSON.stringify(lamp)) &&
        Math.abs(top('lakeside', [x, n]) - h) < 0.005,
      'Lakeside lamp ' + lamp,
    );
  }
  for (const [x, n] of planted) {
    assert(
      !Number.isFinite(top('lakeside', [x, n])),
      'Covered tree well ' + [x, n],
    );
  }
  // Alongside the bamboo the walk steps back from the road. Near the hotel
  // probe both sides of the row of open tree wells.
  let sections = 0;
  for (const [from, to, offsets] of [
    [601, 750, [4.23, 5.99, 6.51]],
    [765, 800, [6.23, 6.95, 7.56]],
    [816.1, 824, [4.23, 5.99, 6.51]],
  ]) {
    for (let z = from; z <= to; z += 0.25) {
      for (const d of offsets) {
        const p = at(z, -d),
          y = top('lakeside', p);
        assert(
          Number.isFinite(y) && y > Math.max(top('grass', p), top('shore', p)),
          'Missing grey slabs ' + p,
        );
      }
      if (from === 765) {
        const p = at(z, -4.79);
        assert(top('shore', p) > top('lakeside', p), 'Lost bamboo bank ' + p);
      }
      sections++;
    }
  }

  // The stone walk moves out around the bamboo, then comes back to the
  // bridge. Its outer strip must also clear the sharp bank by the south end.
  for (const [lo, hi] of [
    [596.1, 807.5],
    [815.75, 825.7],
  ]) {
    let last;
    for (let z = lo; z <= hi; z += 0.1) {
      const p = at(z, -6.68),
        h = top('lakeside', p);
      assert(
        Number.isFinite(h) && h > Math.max(top('grass', p), top('shore', p)),
        'Bank through west walk ' + p,
      );
      assert(
        last === undefined || Math.abs(h - last) < 0.032,
        'West walk step ' + [...p, h, last],
      );
      last = h;
    }
  }
  // Retain the bridge surface and stone drain. Check both sides of each join.
  for (const d of [4.28, 4.93, 5.73, 6.43]) {
    for (const [end, sign] of [
      [807.61, 1],
      [815.61, -1],
    ]) {
      const paved = top('lakeside', at(end - 0.09 * sign, -d));
      const p = at(end + 0.09 * sign, -d);
      const road = Math.max(
        ...['bridgeEdge', 'drainStone', 'asphalt', 'curb'].map((k) =>
          top(k, p),
        ),
      );
      assert(
        Math.abs(paved - road) < 0.052,
        'Liangfeng bridge joint ' + [...p, paved, road],
      );
    }
  }
  for (const z of [809.5, 811.1, 813.48]) {
    for (const d of [5.57, 6.5, 7.8]) {
      const p = at(z, -d);
      assert(
        Number.isFinite(top('path', p)) && !Number.isFinite(top('lakeside', p)),
        'Covered bridge ' + p,
      );
    }
  }
  return sections;
}

export async function verifyRongjiang({ objects, read, geometry, doc }) {
  let asphalt,
    huixueSamples = 0,
    hotelSamples = 0,
    laneSamples = 0;
  const parts = await streetSurfaces(
    read('models').base.url,
    tiles,
    [-155, -40, -833, -448],
    (id, base, primitive, g) => {
      const samples = asphaltFinish(id, base, primitive, g);
      if (!samples || !(samples.huixue || samples.hotel || samples.lane))
        return;
      asphalt ??= primitive.material;
      assert.equal(
        primitive.material,
        asphalt,
        'Huixue, Huicui and Rongjiang asphalt',
      );
      huixueSamples += samples.huixue;
      hotelSamples += samples.hotel;
      laneSamples += samples.lane;
    },
  );
  assert(
    huixueSamples && hotelSamples && laneSamples,
    'Missing Huixue, Huicui or Rongjiang asphalt UVs',
  );
  const top = surfaceProbe(parts);
  clearance(parts, top);
  lanePaint(top);
  Object.assign(
    parts,
    streetFitments(
      { objects, read, geometry, doc },
      'huicui/',
      {
        dropoff: 'asphalt',
        lines: 'campusPavement',
        courts: 'rongjiangApron',
        lakeside: 'rongjiangFlags',
        drains: 'campusPavement',
        shore: 'campusPavement',
      },
      asphaltFinish,
    ),
  );
  parts['red-house-walk'] = [new MeshBVH(geometry('college/red-house-walk'))];
  hotel(read, top);
  crossing(top);
  const trees = JSON.parse(objects.get('huicui/drains').extras.GXU_CourtTrees);
  const east = frontage(top, trees);
  const west = lakeside(objects, read, top, trees);
  for (const layer of Object.values(parts).flat()) layer.geometry.dispose();
  console.log(
    'Huicui driveway, 9 crossing bars, Rongjiang sections',
    east,
    'east,',
    west,
    'lakeside',
  );
}
