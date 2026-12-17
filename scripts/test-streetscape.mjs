import { readdirSync, readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import { foliageTile } from '../lib/campus/foliage.ts';
import { disposeObject } from '../lib/campus/resources.ts';
import { decodeShare, encodeShare } from '../lib/campus/share.ts';
import { viewpointTitle } from '../lib/campus/i18n/viewpoints.ts';
import {
  adjacentViewpoint,
  lightingSlots,
  previewKey,
  viewpoints,
} from '../lib/campus/viewpoints.ts';
import {
  createStreetscape,
  lightHeads,
  streetTemplates,
} from '../lib/campus/streetscape.ts';

const read = (name) =>
  JSON.parse(readFileSync(new URL('../' + name + '.json', import.meta.url)));
const layout = read('public/data/streetscape');

test('东、西、北校园在树木、照明及绿篱三个图层都有独立细节', () => {
  const regions = [
    (x, n) => n < -500 && x < 0,
    (x, n) => x > 160 && n > -500 && n < 710,
    (_, n) => n > 1150,
  ];
  for (const rows of [layout.trees, layout.beds, layout.lamps]) {
    for (const region of regions)
      assert.ok(rows.some(([x, n]) => region(x, n)));
    assert.ok(rows.every((row) => row.every(Number.isFinite)));
    assert.equal(new Set(rows.map(([x, n]) => x + '/' + n)).size, rows.length);
  }
  const groups = streetTemplates(layout);
  const instances = (keys) =>
    groups
      .filter((g) => keys.includes(g.name))
      .reduce((n, g) => n + g.instances.length, 0);
  assert.equal(
    instances(['lamps', 'gateStandards', 'avenue']),
    layout.lamps.length,
  );
  assert.equal(
    instances(['shade', 'upright', 'palm']),
    layout.trees.length +
      layout.wells.length +
      layout.pits.length +
      layout.frontage.length +
      layout.island.filter((i) => i[5]).length,
  );
  assert.equal(
    instances(['hedge', 'bougainvillea']),
    layout.beds.length + layout.island.filter((i) => !i[5]).length,
  );
  assert.equal(
    instances(['cycle0', 'cycle1', 'cycle2', 'cycle3', 'cycle4']),
    layout.cycles.length,
  );
  assert.equal(
    instances(['shuttle0', 'shuttle1', 'shuttle2']),
    layout.shuttles?.length ?? 0,
  );
  for (const group of groups) {
    const keys = group.instances.map(
      (p) => p.center.x.toFixed(1) + '/' + p.center.z.toFixed(1),
    );
    assert.equal(new Set(keys).size, keys.length, group.name);
    for (const p of group.instances)
      assert.ok(p.matrix.determinant() > 0, group.name);
  }
});

test('棕榈两档都按净空半径建模，羽叶有实体叶轴且远景保持冠幅', () => {
  const group = streetTemplates(layout).find((g) => g.name === 'palm');
  const measures = [false, true].map((near) => {
    const g = group.build(near);
    const p = g.attributes.position;
    const radii = Array.from({ length: p.count }, (_, i) =>
      Math.hypot(p.getX(i), p.getZ(i)),
    );
    const radius = Math.max(...radii);
    g.computeBoundingBox();
    const height = g.boundingBox.max.y;
    assert.ok(height > 8.45 && height <= 9);
    assert.ok(radius > 2 && radius <= 9 * 0.251);
    assert.ok(g.index.count / 3 < (near ? 3000 : 320));
    g.dispose();
    return [radius, height];
  });
  measures[0].forEach((value, i) =>
    assert.ok(Math.abs(value - measures[1][i]) < 0.05),
  );
});

test('五球庭灯和单臂灯的夜灯中心落在各自的玻璃网格内', () => {
  const groups = streetTemplates(layout).filter(
    (g) => lightHeads(g.name).length,
  );
  assert.equal(groups.length, 3);
  for (const group of groups) {
    const g = group.build(true),
      heads = lightHeads(group.name);
    assert.equal(g.userData.bulbs.length, heads.length);
    for (const [i, [a, b]] of g.userData.bulbs.entries()) {
      const box = new THREE.Box3();
      for (let k = 3 * a; k < 3 * b; k++)
        box.expandByPoint(
          new THREE.Vector3().fromBufferAttribute(
            g.attributes.position,
            g.index.getX(k),
          ),
        );
      assert.ok(box.containsPoint(new THREE.Vector3(...heads[i])), group.name);
      assert.ok(box.getSize(new THREE.Vector3()).length() < 1.1);
    }
    g.dispose();
  }
});

test('近景和远景切换没有重复树冠，隐藏道路同时熄灭灯头与地面亮斑', () => {
  const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(41, 16 / 9, 1, 12000);
  let lights;
  const street = createStreetscape(
    scene,
    {
      trees: [
        [0, 0, 10, 0, 0],
        [0, 1200, 12, 0, 0],
        [4, 0, 9, 2, 0],
      ],
      lamps: [
        [1, 0, 0, 0, 0],
        [2, 3, 0, 1, 1],
        [5, 6, 0, 3, 2],
      ],
      beds: [[1, 3, 0, 0, 0, 1]],
      cycles: [[1, 2, 0, 0, 0, 0]],
      shuttles: [[-2, 0, 0, 0, 0.05, -0.036, 1]],
      pits: [[2, 0, 0, 0, 0, 0, 9]],
      drains: [[5, 1, 0, 1, 0, 0]],
    },
    {
      foliage: foliageTile(),
      setStreetTrees: () => {},
      setRoadLights: (points) => {
        lights = points;
      },
    },
  );
  const get = (n) => scene.getObjectByName(n);
  const count = (n) => get(n).count;
  street.sync(true, true, true, 1.75);
  assert.equal(lights.visible, true);
  assert.equal(lights.geometry.attributes.position.count, 7);
  assert.equal(lights.material.uniforms.pixelRatio.value, 1.75);
  camera.position.set(0, 5, 28);
  street.prepare(camera, 0);
  assert.equal(count('palm-near'), 1);
  assert.equal(count('shuttle1-near'), 1);
  assert.equal(count('shuttle1-far'), 0);
  assert.equal(get('shuttle1-near').parent, get('cycle0-near').parent);
  assert.equal(get('palm-near').material, get('palm-far').material);
  assert.notEqual(get('palm-near').material, get('shade-near').material);
  for (const type of ['near', 'far']) {
    const shader = {
      uniforms: {},
      vertexShader: '',
      fragmentShader: '#include <color_fragment>',
    };
    get('palm-' + type).material.onBeforeCompile(shader);
    assert.ok(!('leaves' in shader.uniforms));
    get('shade-' + type).material.onBeforeCompile(shader);
    assert.ok('leaves' in shader.uniforms);
  }
  assert.equal(count('shade-near'), 2);
  assert.equal(count('shade-sprigs'), 2);
  assert.equal(count('shade-far'), 0);
  assert.equal(count('shade-distant'), 1);
  assert.equal(count('cycle0-near'), 1);
  const version = get('shade-near').instanceMatrix.version;
  street.prepare(camera, 0);
  assert.equal(get('shade-near').instanceMatrix.version, version);
  camera.position.z = 200;
  street.prepare(camera, 1);
  assert.equal(count('shade-near') + count('shade-sprigs'), 0);
  assert.equal(count('shade-far'), 2);
  assert.equal(count('shade-distant'), 1);
  assert.equal(count('cycle0-near') + count('cycle0-far'), 0);
  street.sync(true, false, true, 1);
  assert.equal(lights.visible, false);
  assert.equal(get('lamps-far').parent.visible, false);
  assert.equal(get('drains-far').parent.visible, false);
  assert.equal(get('cycle0-far').parent.visible, false);
  assert.equal(get('treeGrates-far').parent.visible, true);
  street.sync(false, true, false, 1);
  assert.equal(get('treeGrates-far').parent.visible, false);
  assert.equal(get('shade-far').parent.visible, false);
  assert.equal(get('lamps-far').parent.visible, true);
  assert.equal(lights.visible, false);
  disposeObject(scene);
});

test('全校取景同时适用于网页定位链接和 Blender，覆盖四时段', () => {
  const catalogue = read('data/campus-views');
  assert.deepEqual(
    viewpoints.map((v) => v.id),
    Object.keys(catalogue),
  );
  const presets = new Set();
  for (const view of viewpoints) {
    const { id, position, target, preset } = view;
    const [name, v, light] = catalogue[id];
    assert.equal(preset, light);
    assert.doesNotMatch(viewpointTitle(view, 'en'), /\p{Script=Han}/u);
    assert.match(viewpointTitle(view, 'zh'), /\p{Script=Han}/u);
    const direct = decodeShare('#shot=' + id, []);
    assert.equal(direct.viewpoint, id);
    assert.deepEqual(direct.position, position);
    assert.deepEqual(direct.target, target);
    assert.equal(direct.preset, preset);
    const span =
      Math.tan((41 * Math.PI) / 360) *
      Math.hypot(...position.map((x, i) => x - target[i]));
    const point = decodeShare(
      encodeShare({ position, target, preset, span, viewpoint: id }),
      [],
    );
    assert.equal(point?.preset, preset, name);
    assert.equal(point?.viewpoint, id);
    assert.ok(point?.position && point?.target, name);
    assert.ok(
      [...point.position, ...point.target].every(
        (x, i) => Math.abs(x - v[i]) < 0.0051,
      ),
      name,
    );
    presets.add(preset);
  }
  assert.deepEqual(presets, new Set(['morning', 'day', 'evening', 'night']));
});

test('机位可以从首尾进入并连续切换，不依赖地点游览顺序', () => {
  assert.equal(adjacentViewpoint(null, 1), viewpoints[0]);
  assert.equal(adjacentViewpoint(null, -1), viewpoints.at(-1));
  for (const [i, v] of viewpoints.entries()) {
    assert.equal(
      adjacentViewpoint(v.id, 1),
      viewpoints[(i + 1) % viewpoints.length],
    );
    assert.equal(adjacentViewpoint(v.id, -1), viewpoints.at(i - 1));
  }
});

test('每个独立视角都有一组四时段预览，重合镜头共用资源', () => {
  assert.deepEqual(lightingSlots, ['morning', 'day', 'evening', 'night']);
  const dir = new URL('../public/images/views/', import.meta.url);
  const expected = new Set();
  const poses = new Set();
  for (const { id, position, target } of viewpoints) {
    const key = previewKey(id);
    const source = viewpoints.find((v) => v.id === key);
    assert.deepEqual(source?.position, position, id);
    assert.deepEqual(source?.target, target, id);
    poses.add(JSON.stringify([position, target]));
    expected.add(key + '.webp');
  }
  assert.ok(expected.has(previewKey(null) + '.webp'));
  assert.equal(expected.size, poses.size);
  assert.deepEqual(
    new Set(readdirSync(dir).filter((f) => f.endsWith('.webp'))),
    expected,
  );
  for (const name of expected) {
    const buf = readFileSync(new URL(name, dir));
    assert.equal(buf.toString('ascii', 0, 4), 'RIFF', name);
    assert.equal(buf.readUInt32LE(4) + 8, buf.length, name);
    assert.equal(buf.toString('ascii', 8, 12), 'WEBP', name);
  }
});
