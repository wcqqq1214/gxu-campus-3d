import test from 'node:test';
import assert from 'node:assert/strict';
import { Vector3 } from 'three';
import { ShadowFrustum } from '../lib/campus/shadow-frustum.ts';

test('orbiting a static scene retains the same light volume despite roundoff', () => {
  const volume = new ShadowFrustum();
  const offset = new Vector3(89, 186, 444);
  const size = offset.length() * 0.8;
  assert.equal(volume.changed(205, 24, 490, size, 'day'), true);
  for (let frame = 0; frame < 3600; frame++) {
    offset.applyAxisAngle(new Vector3(0, 1, 0), 0.13 / 60);
    assert.equal(
      volume.changed(205, 24, 490, offset.length() * 0.8, 'day'),
      false,
    );
  }
});

test('pan, zoom, lighting and cumulative small movement invalidate the light volume', () => {
  const volume = new ShadowFrustum();
  for (const state of [
    [0, 0, 0, 100, 'day'],
    [1, 0, 0, 100, 'day'],
    [1, 2, 0, 100, 'day'],
    [1, 2, 3, 100, 'day'],
    [1, 2, 3, 150, 'day'],
    [1, 2, 3, 150, 'evening'],
  ]) {
    assert.equal(volume.changed(...state), true);
    assert.equal(volume.changed(...state), false);
  }
  assert.equal(volume.changed(1 + 0.4e-6, 2, 3, 150, 'evening'), false);
  assert.equal(volume.changed(1 + 1.2e-6, 2, 3, 150, 'evening'), true);
});

test('local shadows keep the wheel and step contacts within a texel', async () => {
  const { DirectionalLight } = await import('three');
  const sun = new DirectionalLight();
  sun.shadow.mapSize.set(2048, 2048);
  const frustum = new ShadowFrustum();
  const target = new Vector3(-201, 6, 735);
  const { shadow } = sun;
  for (const preset of ['day', 'morning', 'evening', 'night']) {
    assert.equal(frustum.fit(sun, target, 18, preset), true);
    const texel = (shadow.camera.right - shadow.camera.left) / shadow.mapSize.x;
    assert(texel < 0.1);
    const bias = -shadow.bias * (shadow.camera.far - shadow.camera.near);
    assert(bias > 0 && bias < texel * (preset === 'evening' ? 1.5 : 0.75));
    assert(shadow.normalBias > 0 && shadow.normalBias < texel * 2);
    assert.equal(frustum.fit(sun, target, 18, preset), false);
    assert.equal(frustum.fit(sun, target, 2200, preset), true);
    assert(shadow.normalBias <= 1.2);
    assert(-shadow.bias * (shadow.camera.far - shadow.camera.near) <= 1.25);
  }
});

test('reapplying a light preset preserves the fitted target and releases disabled maps', async () => {
  const { Scene, WebGLRenderTarget } = await import('three');
  const { createSceneLighting } =
    await import('../lib/campus/scene-lighting.ts');
  const scene = new Scene();
  const renderer = { shadowMap: {} };
  const lights = createSceneLighting(scene, renderer);
  const sun = scene.children.find((o) => o.castShadow);
  const target = new Vector3(-123, 15, 511);
  lights.setPreset('morning');
  lights.fit(target, 90, 'morning');
  assert.ok(renderer.shadowMap.needsUpdate);
  renderer.shadowMap.needsUpdate = false;
  const pos = sun.position.clone();
  lights.setPreset('morning');
  lights.fit(target, 90, 'morning');
  assert.ok(pos.equals(sun.position));
  assert.ok(sun.target.position.equals(target));
  assert.equal(renderer.shadowMap.needsUpdate, false);
  lights.setPreset('evening');
  lights.fit(target, 90, 'evening');
  assert.equal(renderer.shadowMap.needsUpdate, true);
  assert.ok(!pos.equals(sun.position));
  let freed = 0;
  sun.shadow.map = new WebGLRenderTarget(4, 4);
  sun.shadow.map.addEventListener('dispose', () => freed++);
  lights.setShadows(false);
  assert.equal(freed, 1);
  assert.equal(sun.shadow.map, null);
  lights.setShadows(true);
  assert.ok(sun.castShadow && renderer.shadowMap.enabled);
});
