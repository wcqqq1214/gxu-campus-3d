import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Group, Vector3 } from 'three';
import {
  clearSelection,
  highlightBuilding,
} from '../lib/campus/scene-selection.ts';
import { runtimeBuildings } from './runtime-data.mjs';
import { buildingPose, orbitPose } from '../lib/campus/camera.ts';
import { labelOcclusion, landmarkLabelAnchor } from '../lib/campus/labels.ts';
import { placeName } from '../lib/campus/i18n/index.ts';
import {
  destinationName,
  getPlaceSearchIndex,
  navigationFootprints,
} from '../lib/campus/navigation.ts';

const [buildings, landmarks, { sources }] = await Promise.all(
  ['buildings', 'landmarks', 'sources'].map(async (name) =>
    JSON.parse(
      await readFile(
        new URL(`../public/data/${name}.json`, import.meta.url),
        'utf8',
      ),
    ),
  ),
);
const expected = [
  '第三教学楼',
  '育林楼',
  '土木建筑工程学院',
  '萃苑餐厅',
  '校医院',
  '农林动教学科研实验中心',
  '东校园体育馆',
  '第十六教学楼',
];
const sourceIds = new Set(sources.map((s) => s.id));
const index = getPlaceSearchIndex(buildings, landmarks);
const blocked = labelOcclusion(buildings);

await test('精选建筑在原始数据与发布数据中共用真实轮廓、双语检索与唯一的游览站点', () => {
  const originals = new Map(buildings.map((b) => [b.id, b]));
  for (const data of [buildings, runtimeBuildings(buildings)]) {
    const lookup = getPlaceSearchIndex(data, landmarks);
    const { stops, featuredBuildings } = lookup;
    assert.deepEqual(
      featuredBuildings.map((b) => placeName(b.name, 'zh')),
      expected,
    );
    assert.equal(stops.length, landmarks.length + expected.length);
    assert.equal(new Set(stops.map((p) => p.id)).size, stops.length);
    const picks = navigationFootprints(data, landmarks);
    for (const b of featuredBuildings) {
      const refs = originals.get(b.id).sourceRefs;
      assert.ok(
        refs.length > 0 && refs.every((id) => sourceIds.has(id)),
        b.name,
      );
      const hits = picks.filter((p) => p.landmark === b.id);
      assert.equal(hits.length, 1);
      assert.equal(hits[0].polygons, b.polygons);
      for (const locale of ['zh', 'en']) {
        const name = placeName(b.name, locale);
        if (locale === 'en') assert.doesNotMatch(name, /\p{Script=Han}/u);
        const { places, buildings } = lookup.query(name, locale);
        assert.equal(
          [...places, ...buildings].filter((p) => p.id === b.id).length,
          1,
          name,
        );
      }
    }
  }
});

await test('按校区、简称和附属阅读空间检索可直达对应建筑', () => {
  for (const [key, id] of [
    ['三教', 'way/759132933'],
    ['文学院', 'relation/11970573'],
    ['西综合体育馆', 'stadium'],
    ['西综合实验大楼', 'laboratory'],
    ['漓江书院', 'library'],
  ]) {
    const { places, buildings } = index.query(key);
    assert.equal((places[0] ?? buildings[0]).id, id, key);
  }
});

await test('离开院系搜索结果后，下一站按地图名称显示', () => {
  const yulin = index.stops.find((b) => b.id === 'relation/11970573');
  assert.match(destinationName(yulin, 'zh', '法学院'), /文法大楼/);
  assert.equal(destinationName(yulin, 'zh', '育林楼'), '育林楼');
  assert.equal(destinationName(yulin, 'en'), 'Yulin Building');
  for (const b of index.featuredBuildings.filter((b) => b !== yulin)) {
    assert.equal(
      destinationName(b, 'en', 'School of Law'),
      placeName(b.name, 'en'),
    );
  }
});

await test('新增地标的南北、环绕和标签对准同一栋建筑，支持窄屏取景', () => {
  const frame = { left: 18, top: 94, width: 298, height: 310 };
  const viewport = { width: 390, height: 844 };
  for (const b of index.featuredBuildings) {
    const south = buildingPose(b, 'front', frame, viewport, 41, blocked);
    const north = buildingPose(b, 'back', frame, viewport, 41, blocked);
    const orbit = orbitPose(b, undefined, frame, viewport);
    assert.ok(south.position.z > south.target.z);
    assert.ok(north.position.z < north.target.z);
    assert.ok(north.target.distanceTo(south.target) < 1e-6);
    assert.ok(orbit.target.distanceTo(south.target) < 1e-6);
    const anchor = landmarkLabelAnchor(b);
    assert.ok(
      Math.hypot(anchor.x - south.target.x, anchor.z - south.target.z) < 1e-6,
    );
    assert.ok(anchor.y > south.target.y);
  }
});

await test('精选建筑的定位圈与名称同轴，高亮线不会穿过前排楼体', () => {
  const group = new Group();
  for (const b of index.featuredBuildings) {
    highlightBuilding(group, b, null, []);
    const anchor = landmarkLabelAnchor(b);
    const ring = group.children.find((c) => c.isMesh);
    assert.equal(ring.position.x, anchor.x, b.name);
    assert.equal(ring.position.z, anchor.z, b.name);
    for (const wire of group.children.filter((c) => c.isLineSegments)) {
      assert.ok(wire.material.depthTest, b.name);
      assert.equal(wire.material.depthWrite, false);
    }
  }
  clearSelection(group);
  assert.equal(group.children.length, 0);
});

await test('土木学院默认视角避开南边高楼，十六教位于相邻平行楼栋之前', () => {
  const catalogue = runtimeBuildings(buildings);
  const occluded = labelOcclusion(catalogue);
  const civil = catalogue.find((b) => b.id === 'relation/12875606');
  const sixteen = catalogue.find(
    (b) => b.id === 'north-campus/teaching-north-middle',
  );
  const neighbour = catalogue.find((b) =>
    b.name.includes('北校园教学组团·中南翼'),
  );
  for (const [width, height, w, h] of [
    [1280, 720, 816, 572],
    [390, 844, 298, 310],
  ]) {
    const viewport = { width, height };
    const frame = { left: 0, top: 0, width: w, height: h };
    for (const [b, points] of [
      [
        civil,
        [
          [-489, -838],
          [-477, -830],
          [-527, -864],
        ],
      ],
      [
        sixteen,
        [
          [-42, 1270],
          [0, 1265],
          [54, 1259],
        ],
      ],
    ]) {
      const { position } = buildingPose(
        b,
        'oblique',
        frame,
        viewport,
        41,
        occluded,
      );
      for (const [east, north] of points) {
        const point = new Vector3(east, b.elevation + 4, -north);
        assert.equal(
          occluded(position, point, b),
          false,
          [b.name, width, east].join(' '),
        );
      }
      if (b === sixteen) {
        const distance = (other) =>
          Math.hypot(
            position.x - other.center[0],
            position.z + other.center[1],
          );
        assert.ok(distance(sixteen) < distance(neighbour));
      }
    }
  }
});

await test('三教北面越过荟萃楼，八栋地标的两面在宽屏、窄屏都看得到低层外墙', () => {
  // Survey points are independent of camera.ts sampling. The laboratory
  // centre faces an inner court, the medical building has diagonal walls.
  const walls = {
    'way/759132933': [
      [
        [-111, -706],
        [-96, -710],
        [-68, -701],
      ],
      [
        [-111, -693],
        [-96, -683],
        [-68, -686],
      ],
    ],
    'relation/11970573': [[[-76, -807]], [[-72, -779]]],
    'relation/12875606': [
      [
        [-527, -864],
        [-489, -838],
      ],
      [[-504, -795]],
    ],
    'way/759337794': [[[-575, -584]], [[-575, -554]]],
    'way/759170267': [[[401, -277]], [[403, -243]]],
    'relation/20369638': [[[161, 572]], [[161, 617]]],
    'way/759193120': [[[661, 239]], [[661, 263]]],
    'north-campus/teaching-north-middle': [[[3, 1242]], [[3, 1265]]],
  };
  const third = index.featuredBuildings.find((b) => b.id === 'way/759132933');
  const huicui = buildings.find((b) => b.landmark === 'huicui');
  assert.ok(
    labelOcclusion([huicui])(
      new Vector3(-79, 60, 597),
      new Vector3(-96, third.elevation + 6, 683),
      third,
    ),
  );
  for (const [width, height, w, h] of [
    [1280, 720, 816, 572],
    [390, 844, 298, 310],
  ]) {
    const viewport = { width, height };
    const frame = { left: 0, top: 0, width: w, height: h };
    for (const b of index.featuredBuildings) {
      for (const [i, view] of ['front', 'back'].entries()) {
        const { position } = buildingPose(
          b,
          view,
          frame,
          viewport,
          41,
          blocked,
        );
        for (const [x, north] of walls[b.id][i]) {
          const point = new Vector3(x, b.elevation + b.height * 0.25, -north);
          assert.equal(
            blocked(position, point, b),
            false,
            `${width} ${b.name} ${view} ${x}`,
          );
        }
      }
    }
  }
});
