import assert from 'node:assert/strict';
import test from 'node:test';
import { Group } from 'three';
import { statusText } from '../lib/campus/i18n/index.ts';
import { createModelLayers } from '../lib/campus/scene-layers.ts';
import { foregroundProgress } from '../lib/campus/scene-models.ts';

function group(name, layer) {
  const model = new Group();
  model.name = name;
  model.userData.layer = layer;
  return model;
}

test('show the base whenever a replacement leaves view or smooth mode hides a zone', () => {
  const { syncModels } = createModelLayers([]);
  const base = new Group();
  const zone = group('chunk-center', 'buildings');
  const library = group('landmark-library', 'buildings');
  const terrain = group('walk-surface', 'navigation');
  base.add(zone, library, terrain);
  const loaded = new Map(
    [zone, library].map((root) => [root.name, new Group()]),
  );
  const wanted = new Set(loaded.keys());
  const anchors = [];
  const sync = (smooth) => {
    syncModels(
      base,
      { loaded, isWanted: (key) => wanted.has(key) },
      smooth,
      (id) => anchors.push(id),
    );
    for (const root of [zone, library])
      assert.notEqual(root.visible, loaded.get(root.name).visible);
    assert.equal(terrain.visible, false);
  };
  sync(false);
  assert.equal(library.visible, false);
  assert.equal(zone.visible, false);
  sync(true);
  assert.equal(library.visible, false);
  assert.equal(zone.visible, true);
  wanted.delete(library.name);
  sync(false);
  assert.equal(library.visible, true);
  assert.equal(zone.visible, false);
  sync(false);
  wanted.add(library.name);
  sync(false);
  assert.deepEqual(anchors, ['library', 'library']);
});

test('bridge details use the road switch and retain landmark orbit selection', () => {
  const { layers, detailLayer, orbitRoots, syncModels } = createModelLayers([
    { id: 'chongzuo-bridge', placeKind: 'bridge' },
  ]);
  const bridge = group('landmark-chongzuo-bridge', 'roads');
  const base = new Group();
  base.add(bridge, group('road', 'roads'));
  const detail = new Group();
  const loaded = new Map([[bridge.name, detail]]);
  const details = { loaded, isWanted: () => true };
  assert.equal(detailLayer(bridge.name), 'roads');
  assert.equal(detailLayer('infra-south'), 'roads');
  assert.equal(detailLayer('basketball-bank-east'), 'sports');
  assert.equal(detailLayer('landmark-library'), 'buildings');
  assert.deepEqual(orbitRoots(base, loaded), [bridge, detail]);
  layers.roads = false;
  syncModels(base, details, false, assert.fail);
  assert.equal(bridge.visible, false);
  assert.equal(detail.visible, false);
  assert.equal(createModelLayers([]).layers.roads, true);
});

test('selected landmark progress takes priority over base and tree requests', () => {
  const requests = new Map([
    ['trees', { label: '正在加载树木', fraction: 0 }],
    ['base', { label: '正在加载校园', fraction: 0.475 }],
    [
      'landmark-library',
      { label: '正在加载{name}', name: '图书馆', fraction: 0.62 },
    ],
  ]);
  const read = (selected, locale = 'zh') =>
    statusText(locale, foregroundProgress(requests, selected).message);
  assert.equal(read('library'), '正在加载图书馆 62%');
  assert.equal(read(null), '正在加载校园 48%');
  requests.delete('landmark-library');
  assert.equal(read('library'), '正在加载校园 48%');
  requests.delete('base');
  assert.equal(read('library'), '正在加载树木');
  assert.equal(read(null, 'en'), 'Loading trees');
  requests.clear();
  assert.equal(foregroundProgress(requests, null), undefined);
});
