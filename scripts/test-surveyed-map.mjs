import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { Raycaster, Vector3 } from 'three';
import { buildingFootprints } from '../lib/campus/building-footprints.ts';
import { landmarkDescription } from '../lib/campus/i18n/descriptions.ts';
import { navigationFootprints } from '../lib/campus/navigation.ts';
import { footprintMesh } from '../lib/campus/scene-pointer.ts';
import { buildingSelectionEdges } from '../lib/campus/teaching-three-outline.ts';
import { runtimeBuildings } from './runtime-data.mjs';

const read = (file) =>
  JSON.parse(readFileSync(new URL('../public/data/' + file, import.meta.url)));
const buildings = read('buildings.json');
const landmarks = read('landmarks.json');

function top(mesh, east, north, ground) {
  const ray = new Raycaster(
    new Vector3(east, ground + 80, -north),
    new Vector3(0, -1, 0),
  );
  const hit = ray.intersectObject(mesh)[0];
  return hit && Math.round((hit.point.y - ground) * 100) / 100;
}

test('图书馆的侧院与采光井在小地图和拾取轮廓中留空，保留廊顶', () => {
  for (const catalogue of [buildings, runtimeBuildings(buildings)]) {
    const b = navigationFootprints(catalogue, landmarks).find(
      (b) => b.landmark === 'library',
    );
    const mesh = footprintMesh(b);
    const {
      origin: [e, n],
      angle,
    } = b.architecture;
    for (const [x, y, height] of [
      [-45, -8.65, undefined],
      [0, 2, undefined],
      [19, 0, undefined],
      [0, -16, 48.23],
      [46, -8.2, 48.23],
      [0, 14, 27.4],
    ]) {
      const east = e + x * Math.cos(angle) - y * Math.sin(angle);
      const north = n + x * Math.sin(angle) + y * Math.cos(angle);
      assert.equal(top(mesh, east, north, b.elevation), height, String([x, y]));
      assert.equal(
        buildingFootprints(b).some(
          (part) =>
            top(footprintMesh({ ...part, elevation: 0 }), east, north, 0) !==
            undefined,
        ),
        height !== undefined,
      );
    }
  }
  assert.match(
    landmarkDescription(
      landmarks.find((l) => l.id === 'library'),
      'en',
    ),
    /north and south buildings around an open-air courtyard/,
  );
});

test('西区三栋楼的选中轮廓与测得的主屋面、梯间和内院相符', () => {
  const catalogue = runtimeBuildings(buildings);
  for (const [id, samples] of [
    [
      'way/1502721915',
      [
        [-395, -467.5, undefined],
        [-395, -473, 18.95],
        [-376, -478, 14.75],
      ],
    ],
    [
      'way/759096575',
      [
        [-405, -497.5, 11.1],
        [-412, -498, 9.66],
      ],
    ],
    [
      'relation/12874259',
      [
        [-507, -490, 22.48],
        [-508, -552, 8.1],
        [-508, -542, undefined],
      ],
    ],
  ]) {
    const b = catalogue.find((b) => b.id === id);
    const mesh = footprintMesh(b);
    for (const [x, y, h] of samples)
      assert.equal(top(mesh, x, y, b.elevation), h, String([id, x, y]));
    if (id === 'way/1502721915') {
      const edges = buildingSelectionEdges(b, null, []);
      edges.computeBoundingBox();
      assert.ok(-edges.boundingBox.min.z < -469);
      assert.ok(
        Math.abs(edges.boundingBox.max.y - b.elevation - 18.95) < 0.005,
      );
    }
  }
});

test('精选楼栋按真实分区拾取门廊、连廊、退台和采光井', () => {
  const picks = navigationFootprints(runtimeBuildings(buildings), landmarks);
  for (const [id, samples] of [
    [
      'way/759337794',
      [
        [-572.3, -579.5, 9.7],
        [-573, -564, 24.4],
      ],
    ],
    [
      'relation/12875606',
      [
        [-512.7, -831.2, 26.4],
        [-502.8, -800.8, 10.8],
        [-522.3, -816.4, 13.2],
        [-514.2, -855.3, 7.2],
        [-500, -815, undefined],
      ],
    ],
    [
      'relation/20369638',
      [
        [182.2, 569.7, 29.7],
        [122.7, 591.4, 35.1],
        [159.5, 608, 42.3],
        [123.7, 566.7, 7.2],
        [161, 590.4, undefined],
        [161, 536, undefined],
      ],
    ],
  ]) {
    const b = picks.find((p) => p.landmark === id);
    const mesh = footprintMesh(b);
    const lines = buildingSelectionEdges(b, null, []);
    const attr = lines.getAttribute('position');
    const heights = new Set(
      Array.from(
        { length: attr.count },
        (_, i) => Math.round((attr.getY(i) - b.elevation) * 100) / 100,
      ),
    );
    for (const [x, north, h] of samples) {
      assert.equal(top(mesh, x, north, b.elevation), h, String([id, x, north]));
      if (h !== undefined) assert.ok(heights.has(h), [id, h].join(' '));
    }
  }
});

test('低机位可穿过图书馆挑檐选中时光之门，也可点中东翼实体外墙', () => {
  const proxies = navigationFootprints(
    runtimeBuildings(buildings),
    landmarks,
  ).map((b) => {
    const mesh = footprintMesh(b);
    mesh.name = b.landmark;
    return mesh;
  });
  const eye = new Vector3(283.565, 7, 477.756);
  // In the shipped GLBs these rays hit the sculpture at 156.3 m and the tile wall at 15 m.
  for (const [target, id] of [
    [[193.17, 11.95, 345.738], 'time-gate'],
    [[250, 7, 470], 'library'],
  ]) {
    const ray = new Raycaster(eye, new Vector3(...target).sub(eye).normalize());
    const hit = ray.intersectObjects(proxies, false)[0];
    assert.equal(hit?.object.name, id);
    if (id === 'library') assert.ok(Math.abs(hit.distance - 14.955) < 0.02);
  }
});
