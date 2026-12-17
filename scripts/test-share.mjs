import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  encodeShare,
  decodeShare,
  cameraBearing,
  restoreSubjectPivot,
} from '../lib/campus/share.ts';
const landmarks = JSON.parse(
  await readFile(new URL('../public/data/landmarks.json', import.meta.url)),
);
const ids = landmarks.map((l) => l.id);
test('取景短链接支持改光、保留调整后的机位、排除未知镜头和地点冲突', () => {
  assert.equal(decodeShare('#shot=missing', ids), null);
  assert.equal(decodeShare('#shot=lamps&light=morning', ids).preset, 'morning');
  const moved = decodeShare(
    '#shot=south&camera=15,11,40,17,8,24&span=4.4',
    ids,
  );
  assert.deepEqual(moved.position, [15, 11, 40]);
  assert.equal(moved.viewpoint, 'south');
  assert.deepEqual(decodeShare('#place=library&shot=lamps', ids), {
    selected: 'library',
  });
});
test('分享保留地标、相机与光照，输入异常不会生成无效镜头', () => {
  const snapshot = {
    selected: 'library',
    view: 'back',
    preset: 'evening',
    position: [185, 85, 240],
    target: [204, 20, 480],
    span: 70,
  };
  assert.deepEqual(decodeShare(encodeShare(snapshot), ids), snapshot);
  assert.equal(
    decodeShare('#place=way/123&camera=NaN,0,0,0,0,0&span=4', ids),
    null,
  );
  assert.deepEqual(
    decodeShare('#place=library&light=unknown&camera=1,2,3,0,0,0&span=-3', ids),
    { selected: 'library' },
  );
  assert.equal(decodeShare('#camera=0,990000,0,0,0,0&span=10', ids), null);
  assert.equal(cameraBearing({ ...snapshot, position: [204, 85, 580] }), 0);
  assert.equal(cameraBearing({ ...snapshot, position: [304, 85, 480] }), 90);
});

test('东门手动取景可以从完整分享链接恢复，只分享地点时保留默认构图', () => {
  const snapshot = {
    selected: 'east-gate',
    view: null,
    preset: 'day',
    position: [105, 12, 90],
    target: [85, 4, 90],
    span: 12,
  };
  assert.deepEqual(decodeShare(encodeShare(snapshot), ids), snapshot);
  assert.deepEqual(decodeShare('#place=east-gate', ids), {
    selected: 'east-gate',
  });
});

test('手动缩放后仍以地标为支点，平移后仍是自由支点，旧链接仍可恢复', () => {
  const pose = {
    selected: 'donggao-gate',
    view: null,
    preset: 'day',
    position: [604.92, 7.69, -758.2],
    target: [597.55, 5.56, -755.99],
    span: 2.47,
  };
  for (const subjectPivot of [true, false]) {
    const saved = { ...pose, subjectPivot };
    const restored = decodeShare(encodeShare(saved), ids);
    assert.deepEqual(restored, saved);
    assert.equal(restoreSubjectPivot(restored), subjectPivot);
  }
  assert.deepEqual(decodeShare(encodeShare(pose), ids), pose);
  assert.equal(restoreSubjectPivot(pose), false);
  assert.equal(restoreSubjectPivot({ ...pose, view: 'oblique' }), true);
  assert.equal(
    decodeShare(
      encodeShare({ ...pose, selected: null, subjectPivot: true }),
      ids,
    ).subjectPivot,
    undefined,
  );
});
