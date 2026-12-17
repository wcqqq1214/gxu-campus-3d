import test from 'node:test';
import assert from 'node:assert/strict';
import {
  BoxGeometry,
  Frustum,
  Group,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  PerspectiveCamera,
  Scene,
  Vector3,
} from 'three';
import { branchDetail, crownLobes } from '../lib/campus/crown-detail.ts';
import { createSceneTrees } from '../lib/campus/scene-trees.ts';
import { foliageTile } from '../lib/campus/foliage.ts';
import { disposeObject } from '../lib/campus/resources.ts';

test('a single source lobe contains every corner of each new branch or leaf triangle', () => {
  const a = new Vector3();
  const inner = Math.cos(Math.PI / 12) * Math.cos(Math.PI / 16) - 0.006;
  for (const type of [0, 1]) {
    const lobes = crownLobes(type);
    const part = branchDetail(type);
    for (const geom of [part.body, part.shoots]) {
      const {
        index,
        attributes: { position },
      } = geom;
      assert.ok(index.count > 0 && index.count < 10000);
      for (let i = 0; i < index.count; i += 3)
        assert.ok(
          lobes.some(({ center, radius }) =>
            [i, i + 1, i + 2].every(
              (j) =>
                a
                  .fromBufferAttribute(position, index.getX(j))
                  .sub(center)
                  .divide(radius)
                  .length() < inner,
            ),
          ),
        );
      geom.dispose();
    }
  }
});

test('twigs follow the active tree slots and leave memory when detail is disabled', async (t) => {
  const scene = new Scene(),
    tile = foliageTile();
  const trees = createSceneTrees({
    scene,
    lifetime: new AbortController().signal,
    foliage: tile,
    nightStyle: { apply() {} },
    night: () => false,
    load: async () => {
      const obj = new Mesh(new BoxGeometry(), new MeshStandardMaterial());
      obj.userData.template = 0;
      return { scene: new Group().add(obj) };
    },
    onLoaded() {},
    onSettled() {},
  });
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json([
      [0, 0, 9, 0, 0],
      [0, 173, 9, 0, 0],
    ]),
  );
  const manifest = { trees: {}, treesNear: {} };
  await trees.load(manifest);
  await trees.nearLoader(manifest)(new AbortController().signal);
  const camera = new PerspectiveCamera(51, 1.5, 0.1, 2000);
  const refresh = () => {
    trees.updateLOD(camera.position, 850);
    trees.prepare(camera);
  };
  camera.position.z = 12;
  refresh();
  const stems = scene.getObjectByName('canopy-wood-0'),
    leaves = scene.getObjectByName('canopy-shoots-0');
  assert.equal(stems.count, 1);
  assert.equal(leaves.count, 1);
  assert.equal(stems.instanceMatrix, leaves.instanceMatrix);
  const version = stems.instanceMatrix.version;
  refresh();
  assert.equal(version, stems.instanceMatrix.version);
  camera.position.z = 132;
  refresh();
  assert.equal(stems.count, 0);
  assert.equal(leaves.visible, false);
  let textures = 0;
  leaves.material.map.addEventListener('dispose', () => textures++);
  trees.configure(0.5, false);
  assert.equal(textures, 1);
  assert.equal(scene.getObjectByName('canopy-shoots-0'), undefined);
  assert.ok(trees.nearLoader(manifest));
  disposeObject(scene);
  tile.dispose();
});

test('主视图、倒影与阳光各自保留可见树，缓存阴影后不再投送树冠', async (t) => {
  const scene = new Scene();
  const trees = createSceneTrees({
    scene,
    lifetime: new AbortController().signal,
    nightStyle: { apply() {} },
    night: () => false,
    load: async () => {
      const template = new Mesh(new BoxGeometry(), new MeshStandardMaterial());
      template.userData.template = 0;
      return { scene: new Group().add(template) };
    },
    onLoaded() {},
    onSettled() {},
  });
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json([
      [0, 26, 8, 0, 0],
      [45, 26, 8, 0, 0],
      [90, 26, 8, 0, 0],
      [120, 26, 8, 0, 0],
    ]),
  );
  await trees.load({ trees: {} });
  const view = (x) => {
    const eye = new PerspectiveCamera(44, 1, 0.1, 150);
    eye.position.x = x;
    eye.updateMatrixWorld();
    return eye;
  };
  const camera = view(0),
    mirror = view(45),
    sun = view(90);
  const shadow = new Frustum().setFromProjectionMatrix(
    new Matrix4().multiplyMatrices(
      sun.projectionMatrix,
      sun.matrixWorldInverse,
    ),
  );
  trees.updateLOD(camera.position, 0);
  trees.prepare(camera, shadow, mirror);
  const crowns = scene.getObjectByName('canopy-far-0');
  const cast = scene.getObjectByName('caster-far-0');
  const positions = (m) =>
    Array.from(
      { length: m.count },
      (_, i) => m.instanceMatrix.array[16 * i + 12],
    ).sort((a, b) => a - b);
  const reflected = scene.getObjectByName('reflection-far-0');
  assert.deepEqual(positions(crowns), [0]);
  assert.deepEqual(positions(reflected), [45]);
  assert.equal(crowns.geometry, reflected.geometry);
  assert.equal(crowns.material, reflected.material);
  assert.ok(
    camera.layers.test(crowns.layers) && !mirror.layers.test(crowns.layers),
  );
  assert.ok(
    mirror.layers.test(reflected.layers) &&
      !camera.layers.test(reflected.layers),
  );
  assert.ok(camera.layers.test(cast.layers) && mirror.layers.test(cast.layers));
  assert.equal(reflected.castShadow, false);
  const mainVersion = crowns.instanceMatrix.version;
  const refVersion = reflected.instanceMatrix.version;
  trees.prepare(camera, shadow, mirror);
  assert.equal(crowns.instanceMatrix.version, mainVersion);
  assert.equal(reflected.instanceMatrix.version, refVersion);
  assert.equal(crowns.castShadow, false);
  assert.equal(cast.count, 0);
  assert.equal(cast.visible, true);
  cast.onBeforeShadow();
  assert.deepEqual(positions(cast), [90]);
  cast.onAfterShadow();
  assert.equal(cast.count, 0);
  trees.prepare(camera, undefined, camera);
  assert.equal(cast.visible, false);
  assert.equal(reflected.visible, false);
  assert.deepEqual(positions(crowns), [0]);
  trees.prepare(mirror);
  assert.deepEqual(positions(crowns), [45]);
  assert.ok(
    mirror.layers.test(crowns.layers) && !mirror.layers.test(reflected.layers),
  );
  trees.setVisible(false);
  assert.equal(crowns.parent.parent.visible, false);
  disposeObject(scene);
});
