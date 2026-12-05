import assert from 'node:assert/strict';
import test from 'node:test';
import { BufferGeometry, Group, Mesh, MeshStandardMaterial } from 'three';

import { biasStackedFinishes } from '../lib/campus/scene-models.ts';

function finish(name) {
  return new MeshStandardMaterial({ name });
}

function chunk(name, ...materials) {
  const group = new Group();
  group.name = name;
  for (const material of materials)
    group.add(new Mesh(new BufferGeometry(), material));
  return group;
}

function bias(mesh) {
  const m = mesh.material;
  return m.polygonOffset ? m.polygonOffsetUnits : 0;
}

test('教师公寓与农学院屋面的叠层饰面按叠放顺序前移深度', () => {
  const root = new Group();
  const tower = chunk(
    'chunk-p0-p2',
    finish('white'),
    finish('slate'),
    finish('glass'),
    finish('stone'),
  );
  const roof = chunk('chunk-p0-n1', finish('paleRoof'), finish('dark'));
  root.add(tower, roof);
  biasStackedFinishes(root);
  const [, slate, glass, stone] = tower.children;
  assert.deepEqual([slate, glass, stone].map(bias), [-2, -4, -6]);
  for (const mesh of [slate, glass, stone]) {
    assert.ok(mesh.material.polygonOffset);
    assert.equal(mesh.material.polygonOffsetFactor, 0);
  }
  assert.equal(bias(tower.children[0]), 0);
  assert.equal(bias(roof.children[0]), 0);
  assert.equal(bias(roof.children[1]), -2);
});

test('其他分块共用同一材质时保持原有深度', () => {
  const slate = finish('slate');
  const dark = finish('dark');
  const root = new Group();
  const tower = chunk('chunk-p1-p2', slate);
  const roof = chunk('chunk-p0-n1', dark);
  const neighbour = chunk('chunk-n1-n1', slate, dark);
  root.add(tower, roof, neighbour);
  biasStackedFinishes(root);
  assert.notEqual(tower.children[0].material, slate);
  assert.notEqual(roof.children[0].material, dark);
  assert.equal(bias(neighbour.children[0]), 0);
  assert.equal(bias(neighbour.children[1]), 0);
  // Styling the same root again must keep the biased materials in place.
  const biased = [tower.children[0].material, roof.children[0].material];
  biasStackedFinishes(root);
  assert.deepEqual(
    [tower.children[0].material, roof.children[0].material],
    biased,
  );
});
