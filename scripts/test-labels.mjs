import test from 'node:test';
import assert from 'node:assert/strict';
import { BoxGeometry, Group, Mesh, Vector3 } from 'three';
import { labelOcclusion, landmarkLabelAnchor } from '../lib/campus/labels.ts';
import { readFileSync } from 'node:fs';
const landmark = {
  center: [-50, 30],
  bounds: [0, 0, 20, 40],
  elevation: 0,
  height: 30,
};
test('锚点以高处主体而非入口铺装或错误中心定位', () => {
  const model = new Group();
  const body = new Mesh(new BoxGeometry(20, 30, 40));
  body.position.set(10, 15, -20);
  model.add(body);
  const apron = new Mesh(new BoxGeometry(120, 1, 120));
  apron.position.set(-35, 0, 0);
  model.add(apron);
  assert.deepEqual(
    landmarkLabelAnchor(landmark, model).toArray(),
    [10, 30.6, -20],
  );
  assert.deepEqual(landmarkLabelAnchor(landmark).toArray(), [10, 30.6, -20]);
  model.position.x = 25;
  assert.deepEqual(
    landmarkLabelAnchor(landmark, model).toArray(),
    [35, 30.6, -20],
  );
});

test('三教东北角看不到后方二教和综合实验楼的标签，升高视点后恢复', () => {
  const blocks = JSON.parse(
    readFileSync(new URL('../public/data/buildings.json', import.meta.url)),
  );
  const third = blocks.find((b) => b.id === 'way/759132933');
  const blocked = labelOcclusion([third]);
  const camera = new Vector3(-6, 21, 660);
  for (const [id, x, y, z] of [
    ['teaching-two', -83.12, 26.55, 754.91],
    ['laboratory', -377.65, 49.23, 907.61],
  ]) {
    const anchor = new Vector3(x, y, z);
    assert.ok(blocked(camera, anchor, { id }));
    assert.ok(!blocked(new Vector3(-6, 85, 660), anchor, { id }));
    assert.ok(!blocked(camera, anchor, { id, osmId: third.id }));
  }
});

test('标签视线能穿过内院和楼顶上方，屋面、外墙及内墙都能遮挡', () => {
  const square = (r) => [
    [-r, -r],
    [r, -r],
    [r, r],
    [-r, r],
    [-r, -r],
  ];
  const blocked = labelOcclusion([
    {
      id: 'body',
      landmark: 'hall',
      elevation: 1,
      height: 9,
      polygons: [[square(8), square(4)]],
    },
  ]);
  const sight = (a, b, id = 'other') =>
    blocked(new Vector3(...a), new Vector3(...b), { id });
  assert.equal(sight([0, 15, 0], [0, 3, 0]), false);
  assert.equal(sight([0, 15, 6], [0, 3, 6]), true);
  assert.equal(sight([-20, 7, 0], [21, 7, 0]), true);
  assert.equal(sight([0, 5, 0], [0, 4, 5]), true);
  assert.equal(sight([-20, 11, 0], [21, 11, 0]), false);
  assert.equal(sight([-20, 7, 0], [-10, 7, 0]), false);
  assert.equal(sight([-20, 1, 0], [0, 8, 0], 'hall'), false);
});
