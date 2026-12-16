import test from 'node:test';
import assert from 'node:assert/strict';
import { Group, Matrix4, Vector3, PerspectiveCamera } from 'three';
import { createFacadeFittings } from '../lib/campus/facade-fittings.ts';

function fixtures() {
  const fittings = createFacadeFittings({
    templates: {
      sill: [48, [0, 0, 0, 10000, 0, 0, 0, 10000, 0], [0xe3d9c6, 0, 1, 2]],
    },
    blocks: {
      hall: [
        'west',
        [['sill', 1200, 2000, 157080, 14000, 3000, 4000, 1500, 4500]],
      ],
      east: ['east', [['sill', -1200, 2000, 0, 14000, 3000, 4000, 1500]]],
    },
  });
  const camera = new PerspectiveCamera(56, 1.5, 0.1, 900);
  camera.position.set(0, 3, 30);
  const loaded = new Map([
    ['west', new Group()],
    ['east', new Group()],
  ]);
  return { ...fittings, camera, loaded, mesh: fittings.group.children[0] };
}

test('joinery follows the visibility and residency of each detail chunk', () => {
  const model = fixtures();
  const { camera, loaded, mesh } = model;
  model.prepare(camera, 0, loaded);
  assert.equal(mesh.count, 3);
  loaded.get('east').visible = false;
  model.prepare(camera, 0, loaded);
  assert.equal(mesh.count, 2);
  loaded.delete('west');
  model.prepare(camera, 0, loaded);
  assert.equal(mesh.visible, false);
  assert.equal(mesh.count, 0);
  loaded.get('east').visible = true;
  model.prepare(camera, 0, loaded);
  assert.equal(mesh.visible, true);
  assert.equal(mesh.count, 1);
  model.prepare(camera, 2, loaded);
  assert.equal(mesh.count, 0);
  camera.lookAt(0, 3, 100);
  model.prepare(camera, 0, loaded);
  assert.equal(mesh.count, 0);
});

test('Blender millimetres, azimuth and stacked floor elevations reach WebGL once', () => {
  const model = fixtures();
  const { camera, loaded, mesh } = model;
  model.prepare(camera, 0, loaded);
  const matrix = new Matrix4();
  for (const [i, y] of [
    [0, 1.5],
    [1, 4.5],
  ]) {
    mesh.getMatrixAt(i, matrix);
    const point = new Vector3(1, 1, -1).applyMatrix4(matrix);
    assert.ok(point.distanceTo(new Vector3(0.9, y + 0.4, -3.4)) < 1e-5);
  }
  assert.deepEqual(mesh.instanceMatrix.updateRanges, [{ start: 0, count: 48 }]);
  const attr = mesh.geometry.attributes.position;
  assert.equal(attr.getZ(2), -1);
  assert.equal(attr.getX(1), 1);
});
