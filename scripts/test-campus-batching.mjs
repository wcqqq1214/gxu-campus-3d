import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {
  batchBaseCampus,
  batchDetailModel,
} from '../lib/campus/campus-batching.ts';
import { createNightStyle } from '../lib/campus/night.ts';
import { orbitSurfaceDistance } from '../lib/campus/orbit-surface.ts';
import { createPalette } from '../lib/campus/palette.ts';
import { disposeObject } from '../lib/campus/resources.ts';
import { createModelPipeline } from '../lib/campus/scene-models.ts';

function boxMesh(x, y, z, material, withVertexColor) {
  const g = new THREE.BoxGeometry(2, 4, 2);
  g.clearGroups();
  if (withVertexColor) {
    const count = g.getAttribute('position').count;
    const c = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      c[i * 3] = withVertexColor[0];
      c[i * 3 + 1] = withVertexColor[1];
      c[i * 3 + 2] = withVertexColor[2];
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  }
  const mesh = new THREE.Mesh(g, material);
  mesh.position.set(x, y, z);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

test('batchBaseCampus merges solid PBR, textured, and glass meshes into BatchedMesh with per-owner visibility', async () => {
  const root = new THREE.Group();
  const nightStyle = createNightStyle();
  let isNight = false;

  const ownerA = new THREE.Group();
  ownerA.name = 'chunk-a';
  ownerA.userData.layer = 'buildings';

  const ownerB = new THREE.Group();
  ownerB.name = 'chunk-b';
  ownerB.userData.layer = 'buildings';

  const stoneA = new THREE.MeshStandardMaterial({
    name: 'stone',
    color: new THREE.Color(0.8, 0.7, 0.6),
    roughness: 0.72,
    metalness: 0.05,
    vertexColors: true,
    side: THREE.DoubleSide,
  });
  const roofB = new THREE.MeshStandardMaterial({
    name: 'paleRoof',
    color: new THREE.Color(0.9, 0.9, 0.85),
    roughness: 0.9,
    metalness: 0.0,
    side: THREE.DoubleSide,
  });

  const tex = new THREE.Texture();
  const texMat = new THREE.MeshStandardMaterial({
    name: 'brick',
    map: tex,
    roughness: 0.85,
  });

  const glassA = new THREE.MeshStandardMaterial({
    name: 'officeGlass',
    color: '#6688aa',
    roughness: 0.23,
    metalness: 0.35,
  });
  const glassB = new THREE.MeshStandardMaterial({
    name: 'libraryGlass',
    color: '#557799',
    roughness: 0.23,
    metalness: 0.35,
  });

  // Excluded materials that must stay untouched.
  const excludedMatNames = [
    'teaching23Roof',
    'curb',
    'water',
    'lampGlass',
    'timeSilver',
    'timeLight',
  ];
  const excludedMeshes = excludedMatNames.map((name, i) =>
    boxMesh(i * 10, 0, 50, new THREE.MeshStandardMaterial({ name })),
  );
  const transparentMesh = boxMesh(
    60,
    0,
    50,
    new THREE.MeshStandardMaterial({
      name: 'glass',
      transparent: true,
      opacity: 0.5,
    }),
  );

  const solidMeshA = boxMesh(0, 2, 0, stoneA, [0.5, 0.5, 0.5]);
  const solidMeshB = boxMesh(20, 2, 0, roofB);
  const texMeshA = boxMesh(0, 2, 20, texMat);
  const texMeshB = boxMesh(20, 2, 20, texMat);
  const glassMeshA = boxMesh(0, 6, 0, glassA);
  const glassMeshB = boxMesh(20, 6, 0, glassB);

  ownerA.add(solidMeshA, texMeshA, glassMeshA, ...excludedMeshes);
  ownerB.add(solidMeshB, texMeshB, glassMeshB, transparentMesh);
  root.add(ownerA, ownerB);

  const controller = await batchBaseCampus(root, {
    nightStyle,
    night: () => isNight,
    schedule: (cb) => cb(),
  });

  assert.equal(controller.stats.batches, 3);
  assert.equal(controller.stats.removedDraws, 3);
  assert.equal(controller.meshes.length, 3);

  // Solid PBR batch has baked vertex colors (0.8*0.5=0.4) and campusRM.
  const solidBatch = controller.meshes.find(
    (b) =>
      b.material instanceof THREE.MeshStandardMaterial &&
      b.material.name === 'campusSolidPbr',
  );
  assert.ok(solidBatch);
  const colorAttr = solidBatch.geometry.getAttribute('color');
  const rmAttr = solidBatch.geometry.getAttribute('campusRM');
  assert.ok(colorAttr && rmAttr);
  assert.ok(colorAttr.array instanceof Uint16Array && colorAttr.normalized);
  assert.ok(rmAttr.array instanceof Uint8Array && rmAttr.normalized);
  assert.ok(Math.abs(colorAttr.getX(0) - 0.4) < 1e-4);
  assert.ok(Math.abs(rmAttr.getX(0) - 0.72) < 0.005);
  assert.ok(Math.abs(rmAttr.getY(0) - 0.05) < 0.005);

  // Textured batch keeps the original shared material instance.
  const texBatch = controller.meshes.find((b) => b.material === texMat);
  assert.ok(texBatch);

  // Glass batch participates in nightStyle toggling with zero shader recompile after preparation.
  const glassBatch = controller.meshes.find(
    (b) =>
      b.material instanceof THREE.MeshStandardMaterial &&
      b.material.name === 'glass',
  );
  assert.ok(glassBatch);
  const glassMat = glassBatch.material;
  const preparedVersion = glassMat.version;
  isNight = true;
  nightStyle.apply(glassBatch, true);
  assert.equal(glassMat.userData.nightWindows, true);
  assert.equal(glassMat.version, preparedVersion);
  assert.ok(glassBatch.geometry.hasAttribute('windowLight'));
  isNight = false;
  nightStyle.apply(glassBatch, false);
  assert.equal(glassMat.userData.nightWindows, false);
  assert.equal(glassMat.version, preparedVersion);

  // Excluded & transparent meshes stayed under their owners.
  for (const m of excludedMeshes) assert.equal(m.parent, ownerA);
  assert.equal(transparentMesh.parent, ownerB);

  // Visibility sync hides ownerA's instances without hiding ownerB's instances.
  const down = new THREE.Vector3(0, -1, 0);
  const hitA1 = orbitSurfaceDistance(
    new THREE.Vector3(0, 20, 0),
    down,
    30,
    root.children,
  );
  const hitB1 = orbitSurfaceDistance(
    new THREE.Vector3(20, 20, 0),
    down,
    30,
    root.children,
  );
  assert.ok(hitA1 !== undefined && hitB1 !== undefined);

  ownerA.visible = false;
  controller.syncVisibility();
  const hitA2 = orbitSurfaceDistance(
    new THREE.Vector3(0, 20, 0),
    down,
    30,
    root.children,
  );
  const hitB2 = orbitSurfaceDistance(
    new THREE.Vector3(20, 20, 0),
    down,
    30,
    root.children,
  );
  assert.equal(hitA2, undefined);
  assert.equal(hitB2, hitB1);

  // disposeObject calls BatchedMesh.dispose() and releases geometry & material.
  let batchDisposed = false;
  let batchGeomDisposed = false;
  let batchMatDisposed = false;
  const origDispose = glassBatch.dispose.bind(glassBatch);
  glassBatch.dispose = () => {
    batchDisposed = true;
    origDispose();
  };
  glassBatch.geometry.addEventListener('dispose', () => {
    batchGeomDisposed = true;
  });
  glassMat.addEventListener('dispose', () => {
    batchMatDisposed = true;
  });
  disposeObject(root);
  assert.deepEqual(
    [batchDisposed, batchGeomDisposed, batchMatDisposed],
    [true, true, true],
  );
});

test('batchDetailModel merges compatible meshes and disposes retired geometries', () => {
  const root = new THREE.Group();
  root.name = 'landmark-test';
  root.userData.layer = 'buildings';
  const nightStyle = createNightStyle();

  const mat1 = new THREE.MeshStandardMaterial({
    name: 'stone',
    color: '#c8bfb0',
    roughness: 0.8,
  });
  const mat2 = new THREE.MeshStandardMaterial({
    name: 'dark',
    color: '#222428',
    roughness: 0.4,
    metalness: 0.3,
  });
  const m1 = boxMesh(0, 2, 0, mat1);
  const m2 = boxMesh(5, 2, 0, mat2);
  let g1Disposed = 0;
  let g2Disposed = 0;
  m1.geometry.addEventListener('dispose', () => g1Disposed++);
  m2.geometry.addEventListener('dispose', () => g2Disposed++);
  root.add(m1, m2);

  const result = batchDetailModel(root, { nightStyle, night: () => false });
  assert.equal(result.batches, 1);
  assert.equal(result.removedDraws, 1);
  assert.equal(g1Disposed, 1);
  assert.equal(g2Disposed, 1);
  assert.equal(root.children.length, 1);
  const merged = root.children[0];
  const reference = merged.geometry.clone();
  reference.computeBoundingSphere();
  assert.deepEqual(merged.geometry.boundingSphere, reference.boundingSphere);
  assert.ok(merged.geometry.hasAttribute('campusRM'));
  assert.ok(merged.geometry.hasAttribute('color'));
  disposeObject(root);
});

test('createModelPipeline skips batchDetailModel for trees and trees-near', async () => {
  for (const key of ['trees', 'trees-near']) {
    const root = new THREE.Group();
    const g0 = new THREE.BoxGeometry(1, 2, 1);
    g0.clearGroups();
    const g1 = new THREE.BoxGeometry(1, 2, 1);
    g1.clearGroups();
    const tpl0 = new THREE.Mesh(
      g0,
      new THREE.MeshStandardMaterial({ name: 'leaf', color: '#3f7049' }),
    );
    tpl0.name = 'Tree-template-0';
    tpl0.userData.template = 0;
    const tpl1 = new THREE.Mesh(
      g1,
      new THREE.MeshStandardMaterial({ name: 'bark', color: '#6e6650' }),
    );
    tpl1.name = 'Tree-template-1';
    tpl1.userData.template = 1;
    root.add(tpl0, tpl1);

    const lifecycle = new AbortController();
    const models = createModelPipeline({
      loader: { parseAsync: async () => ({ scene: root }) },
      palette: createPalette([]),
      contextStyle: { apply() {} },
      nightStyle: createNightStyle(),
      landmarks: [],
      preset: () => 'day',
      lifetime: lifecycle.signal,
      onProgress() {},
      schedule: (cb) => cb(),
    });
    const gltf = await models.load(
      { url: `${key}.glb`, bytes: 1 },
      key,
      undefined,
      { base: Promise.resolve(new ArrayBuffer(0)), onProgress: () => () => {} },
    );
    assert.equal(gltf.scene.children.length, 2);
    assert.equal(gltf.scene.getObjectByName('Tree-template-0'), tpl0);
    assert.equal(gltf.scene.getObjectByName('Tree-template-1'), tpl1);
    disposeObject(gltf.scene);
  }
});
