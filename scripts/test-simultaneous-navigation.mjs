import assert from 'node:assert/strict';
import test from 'node:test';
import { PerspectiveCamera } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { bindMapNavigation } from '../lib/campus/scene-navigation.ts';
import { createNavigationGround } from '../lib/campus/navigation-ground.ts';

await test('WASD 平移和鼠标拖动可同时进行，先按键或先按鼠标都保留完整转角', (t) => {
  globalThis.window = new EventTarget();
  globalThis.document = new EventTarget();
  t.after(() => {
    delete globalThis.window;
    delete globalThis.document;
  });
  function run(order) {
    const canvas = Object.assign(new EventTarget(), {
      clientHeight: 700,
      style: {},
      dataset: {},
      getRootNode: () => document,
      ownerDocument: document,
      focus() {},
      setPointerCapture() {},
      releasePointerCapture() {},
    });
    const camera = new PerspectiveCamera(41, 1, 1, 30000);
    camera.position.set(0, 10, 50);
    const controls = new OrbitControls(camera, canvas);
    controls.enableDamping = true;
    controls.dampingFactor = 0.09;
    controls.target.set(0, 0, 20);
    controls.update();
    const lifetime = new AbortController();
    const nav = bindMapNavigation(
      canvas,
      camera,
      controls,
      createNavigationGround(0),
      () => undefined,
      () => {},
      () => {},
      () => false,
      lifetime.signal,
    );
    const key = (type, value = 'w') =>
      canvas.dispatchEvent(
        Object.assign(new Event(type, { cancelable: true }), { key: value }),
      );
    const pointer = (target, type, x) =>
      target.dispatchEvent(
        Object.assign(new Event(type, { cancelable: true }), {
          isPrimary: true,
          pointerType: 'mouse',
          pointerId: 1,
          button: 0,
          clientX: x,
          clientY: 300,
        }),
      );
    try {
      if (order === 'keys') key('keydown');
      pointer(canvas, 'pointerdown', 200);
      if (order === 'mouse') key('keydown');
      assert.equal('panning' in canvas.dataset, order !== 'mouseOnly');
      const start = performance.now();
      const initial = controls.target.clone();
      const angles = [];
      let stopped;
      for (let frame = 1; frame <= 80; frame++) {
        if (frame <= 20) pointer(document, 'pointermove', 200 + 4 * frame);
        if (frame === 21) pointer(document, 'pointerup', 280);
        if (frame === 36) {
          key('keyup');
          assert.equal('panning' in canvas.dataset, false);
          stopped = controls.target.clone();
        }
        nav.step(start + frame * 16);
        controls.update();
        angles.push(controls.getAzimuthalAngle());
      }
      assert.ok(controls.target.distanceTo(stopped) < 1e-7);
      const shift = controls.target.distanceTo(initial);
      key('keydown');
      key('keydown', 'd');
      key('keyup');
      assert.ok('panning' in canvas.dataset);
      canvas.dispatchEvent(new Event('blur'));
      assert.equal('panning' in canvas.dataset, false);
      return { angles, shift };
    } finally {
      lifetime.abort();
      controls.dispose();
    }
  }

  const drag = run('mouseOnly');
  assert.ok(Math.abs(drag.angles.at(-1)) > 0.7);
  for (const order of ['keys', 'mouse']) {
    const moving = run(order);
    assert.ok(moving.shift > 3);
    for (const [i, angle] of moving.angles.entries())
      assert.ok(
        Math.abs(angle - drag.angles[i]) < 1e-7,
        '转角在第 ' + i + ' 帧丢失',
      );
  }
});
