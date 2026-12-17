import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { cloudField, compositeClouds } from '../lib/campus/clouds.ts';
import { createContextStyle } from '../lib/campus/context-style.ts';
import { finishPaving } from '../lib/campus/paving-finish.ts';
import { foyerLight } from '../lib/campus/window-finish.ts';
import { liftAboveGround, MIN_EYE_HEIGHT } from '../lib/campus/map-navigation.ts';
import { createNavigationGround } from '../lib/campus/navigation-ground.ts';
import { batchBaseCampus } from '../lib/campus/campus-batching.ts';
import { createNightStyle } from '../lib/campus/night.ts';
import { createSceneTrees } from '../lib/campus/scene-trees.ts';
import { createFacadeFittings } from '../lib/campus/facade-fittings.ts';
import { disposeObject } from '../lib/campus/resources.ts';

test('liftAboveGround skips BVH heightAt when above maxElevation + MIN_EYE_HEIGHT', () => {
  let heightCalls = 0;
  const mockTerrain = {
    maxElevation: 12,
    heightAt() {
      heightCalls++;
      return 10;
    },
    hitDistance: () => 100,
    ceilingDistance: () => Infinity,
    obstructionDistance: () => 100,
  };
  const pos = new THREE.Vector3(0, 14, 0);
  liftAboveGround(pos, mockTerrain);
  assert.equal(heightCalls, 0);
  assert.equal(pos.y, 14);

  const lowPos = new THREE.Vector3(0, 11, 0);
  liftAboveGround(lowPos, mockTerrain);
  assert.equal(heightCalls, 1);
  assert.equal(lowPos.y, 10 + MIN_EYE_HEIGHT);

  // Real createNavigationGround exposes maxElevation matching attached surface
  const ground = createNavigationGround(-22);
  const root = new THREE.Group();
  const terrain = new THREE.Mesh(
    new THREE.PlaneGeometry(40, 40).rotateX(-Math.PI / 2).translate(0, 8, 0),
    new THREE.MeshStandardMaterial({ name: 'grass' }),
  );
  terrain.userData.layer = 'terrain';
  root.add(terrain);
  ground.attach(root);
  assert.ok(ground.maxElevation !== undefined && ground.maxElevation >= 8);
  assert.equal(ground.heightAt(0, 0), 8);
  disposeObject(root);
});

test('cloudField, compositeClouds, and foyerLight remain deterministic', () => {
  const f1 = cloudField(128, 32);
  const f2 = cloudField(128, 32);
  assert.deepEqual(f1, f2);
  const buf1 = new Uint8ClampedArray(128 * 32 * 4).fill(100);
  const buf2 = new Uint8ClampedArray(128 * 32 * 4).fill(100);
  compositeClouds(buf1, 128, 64, f1, 'day');
  compositeClouds(buf2, 128, 64, f1, 'day');
  assert.deepEqual(buf1, buf2);

  const foyerA = foyerLight();
  const foyerB = foyerLight();
  assert.equal(foyerA.width, 512);
  assert.equal(foyerA.height, 384);
  assert.deepEqual(foyerA.pixels, foyerB.pixels);
});

test('contextStyle and finishPaving deduplicate shader cache keys across compatible materials', (t) => {
  const origDoc = globalThis.document;
  t.after(() => {
    globalThis.document = origDoc;
  });
  const stubDocument = {
    createElement: () => ({
      width: 0,
      height: 0,
      getContext: () => ({
        fillStyle: '',
        fillRect() {},
        createRadialGradient: () => ({ addColorStop() {} }),
        save() {},
        restore() {},
        drawImage() {},
        beginPath() {},
        moveTo() {},
        lineTo() {},
        closePath() {},
        fill() {},
        stroke() {},
      }),
    }),
  };
  Object.assign(globalThis, { document: stubDocument });
  const ctxStyle = createContextStyle([]);
  const mats = ['libraryTread', 'libraryLanding', 'libraryApproach'].map((name) => {
    const m = new THREE.MeshStandardMaterial({ name });
    ctxStyle.apply(m);
    return m;
  });
  // libraryTread, libraryLanding, libraryApproach share the exact same entranceWash profile and granite paving variant
  assert.equal(
    mats[0].customProgramCacheKey(),
    mats[1].customProgramCacheKey(),
  );
  assert.equal(
    mats[1].customProgramCacheKey(),
    mats[2].customProgramCacheKey(),
  );
  // Distinct variants (e.g. grass vs broom finish) stay separate
  const grass = new THREE.MeshStandardMaterial({ name: 'grass' });
  const broom = new THREE.MeshStandardMaterial({ name: 'libraryBroomFinish' });
  ctxStyle.apply(grass);
  ctxStyle.apply(broom);
  assert.notEqual(grass.customProgramCacheKey(), mats[0].customProgramCacheKey());
  assert.notEqual(broom.customProgramCacheKey(), mats[0].customProgramCacheKey());

  // finishPaving direct check
  const p1 = new THREE.MeshStandardMaterial({ name: 'rongjiangFlags' });
  const p2 = new THREE.MeshStandardMaterial({ name: 'timePlazaGranite' });
  assert.equal(finishPaving(p1), true);
  assert.equal(finishPaving(p2), true);
  assert.equal(p1.customProgramCacheKey(), p2.customProgramCacheKey());
  ctxStyle.dispose();
});

test('batchBaseCampus with spatialRoads batches terrain tiles and splits large solid-pbr buildings', async () => {
  const root = new THREE.Group();
  const nightStyle = createNightStyle();

  const terrainOwner = new THREE.Group();
  terrainOwner.name = 'terrain.001';
  terrainOwner.userData.layer = 'terrain';
  terrainOwner.userData.campusTerrainNormals = true;
  const grassMat = new THREE.MeshStandardMaterial({ name: 'grass' });
  for (let i = 0; i < 3; i++) {
    const g = new THREE.PlaneGeometry(50, 50).rotateX(-Math.PI / 2).translate(i * 60, 0, 0);
    g.clearGroups();
    terrainOwner.add(new THREE.Mesh(g, grassMat));
  }

  const bldA = new THREE.Group();
  bldA.name = 'chunk-a';
  bldA.userData.layer = 'buildings';
  const stoneA = new THREE.MeshStandardMaterial({ name: 'stone', color: '#cccccc' });
  // Large 400x400 grid exceeding 24,000 indices so spatial building tiling activates
  const bigGrid = new THREE.PlaneGeometry(400, 400, 75, 75).rotateX(-Math.PI / 2);
  bigGrid.clearGroups();
  bldA.add(new THREE.Mesh(bigGrid, stoneA));

  const bldB = new THREE.Group();
  bldB.name = 'chunk-b';
  bldB.userData.layer = 'buildings';
  const gB = new THREE.BoxGeometry(10, 10, 10);
  gB.clearGroups();
  bldB.add(new THREE.Mesh(gB, stoneA));

  root.add(terrainOwner, bldA, bldB);
  const ctrl = await batchBaseCampus(root, {
    spatialRoads: true,
    nightStyle,
    night: () => false,
    schedule: (cb) => cb(),
  });

  const terrainBatch = ctrl.meshes.find((m) => m.userData.layer === 'terrain');
  assert.ok(terrainBatch);
  assert.equal(terrainBatch.instanceCount, 3);

  const bldBatch = ctrl.meshes.find((m) => m.userData.layer === 'buildings');
  assert.ok(bldBatch);
  assert.ok(bldBatch.instanceCount > 2, 'large solid-pbr building chunk should be spatially tiled');
  disposeObject(root);
});

test('createSceneTrees routes distant broadleaf trees to distantCrown beyond canopyRange', async (t) => {
  const scene = new THREE.Scene();
  const trees = createSceneTrees({
    scene,
    lifetime: new AbortController().signal,
    nightStyle: { apply() {} },
    night: () => false,
    load: async () => {
      const obj = new THREE.Mesh(
        new THREE.SphereGeometry(2, 24, 16),
        new THREE.MeshStandardMaterial(),
      );
      obj.userData.template = 0;
      return { scene: new Group().add(obj) };
    },
    onLoaded() {},
    onSettled() {},
  });
  const { Group } = THREE;
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json([
      [0, 0, 9, 0, 0],
      [0, 1000, 9, 0, 0],
    ]),
  );
  await trees.load({ trees: {} });
  trees.configure(1, false);
  const camera = new THREE.PerspectiveCamera(45, 1.5, 1, 3000);
  camera.position.set(0, 20, 60);
  camera.lookAt(0, 0, -500);
  camera.updateMatrixWorld();
  trees.setVisible(true);
  trees.updateLOD(camera.position, 0);
  trees.prepare(camera, undefined, undefined, 1); // level 1 => canopyRange = 480m
  const nearFar = scene.getObjectByName('canopy-far-0');
  const distFar = scene.getObjectByName('distant-far-0');
  assert.ok(nearFar && distFar);
  assert.equal(nearFar.count, 1);
  assert.equal(distFar.count, 1);
  assert.ok(distFar.geometry.index.count < nearFar.geometry.index.count);
  disposeObject(scene);
});

test('createFacadeFittings updates matrices when switching between zones sharing a prefix', () => {
  const fittings = createFacadeFittings({
    templates: {
      unit: [100, [0, 0, 0, 10000, 0, 0, 0, 0, 10000], [0xffffff, 0, 1, 2]],
    },
    blocks: {
      a: ['chunk-a', [['unit', 10000, -20000, 0, 10000, 10000, 10000, 5000]]],
      b: ['chunk-b', [['unit', 30000, -40000, 0, 10000, 10000, 10000, 6000]]],
    },
  });
  const camera = new THREE.PerspectiveCamera(45, 1.5, 1, 500);
  camera.position.set(20, 15, 60);
  camera.lookAt(20, 5, 30);
  camera.updateMatrixWorld();

  const objA = new THREE.Group();
  const objB = new THREE.Group();
  const loaded = new Map([
    ['chunk-a', objA],
    ['chunk-b', objB],
  ]);

  objB.visible = false;
  fittings.prepare(camera, 0, loaded);
  const inst = fittings.group.getObjectByName('unit');
  assert.ok(inst instanceof THREE.InstancedMesh);
  assert.equal(inst.count, 1);
  assert.equal(inst.instanceMatrix.array[12], 10);
  assert.equal(inst.instanceMatrix.array[13], 5);
  assert.equal(inst.instanceMatrix.array[14], 20);

  objA.visible = false;
  objB.visible = true;
  fittings.prepare(camera, 0, loaded);
  assert.equal(inst.count, 1);
  assert.equal(inst.instanceMatrix.array[12], 30);
  assert.equal(inst.instanceMatrix.array[13], 6);
  assert.equal(inst.instanceMatrix.array[14], 40);
  disposeObject(fittings.group);
});
