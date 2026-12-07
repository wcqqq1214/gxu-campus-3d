import assert from 'node:assert/strict';
import test from 'node:test';
import {
  BufferGeometry,
  Float32BufferAttribute,
  Group,
  Mesh,
  PerspectiveCamera,
  PlaneGeometry,
  Vector3,
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { bindMapNavigation } from '../lib/campus/scene-navigation.ts';
import { overviewPose, viewPose } from '../lib/campus/camera.ts';
import { readFile } from 'node:fs/promises';
import { createPrimitiveDecoder } from './draco-geometry.mjs';
import { createNavigationGround } from '../lib/campus/navigation-ground.ts';
import { orbitSurfaceDistance } from '../lib/campus/orbit-surface.ts';
import { freezeStaticTransforms } from '../lib/campus/resources.ts';
import {
  dollyAlongView,
  keyboardPan,
  liftAboveGround,
  safeTravel,
  MIN_EYE_HEIGHT,
} from '../lib/campus/map-navigation.ts';
import {
  encodeShare,
  decodeShare,
  restoreSubjectPivot,
} from '../lib/campus/share.ts';

function slopingPlane(height) {
  const g = new PlaneGeometry(500, 500).rotateX(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, height(p.getX(i), p.getZ(i)));
  const mesh = new Mesh(g);
  mesh.userData.layer = 'terrain';
  const terrain = createNavigationGround(-100);
  terrain.attach(mesh);
  return terrain;
}

test('沿斜向视线推进，可穿过旧焦点，近地减速且分享可还原近景', () => {
  const height = (x) => 0.15 * x;
  const terrain = slopingPlane(height);
  const eye = new Vector3(0, 30, 0);
  const direction = new Vector3(1, -0.5, 0.5).normalize();
  const original = eye.clone();
  const target = eye.clone().addScaledVector(direction, 3);
  let previous = Infinity;
  let subject = true;
  for (let i = 0; i < 35; i++) {
    const before = eye.clone();
    subject = dollyAlongView(eye, target, 0.75, terrain, subject);
    const step = eye.distanceTo(before);
    assert.ok(step <= previous + 0.003);
    assert.ok(eye.y >= height(eye.x, eye.z) + MIN_EYE_HEIGHT - 1e-6);
    assert.ok(target.clone().sub(eye).normalize().distanceTo(direction) < 1e-8);
    previous = step;
  }
  assert.ok(!subject && eye.distanceTo(original) > 3);
  assert.ok(eye.clone().sub(original).normalize().distanceTo(direction) < 1e-8);
  const snapshot = {
    position: eye.toArray(),
    target: target.toArray(),
    span: 0.8,
    preset: 'day',
  };
  assert.ok(decodeShare(encodeShare(snapshot), []).position);
  const before = eye.clone();
  dollyAlongView(eye, target, 1.33, terrain, false);
  assert.ok(eye.clone().sub(before).dot(direction) < 0);
});

test('WASD 与方向键沿镜头方位等速贴地平移，保留焦距和俯角', () => {
  const ground = (x, z) => 0.1 * x - 0.2 * z;
  const terrain = slopingPlane(ground);
  for (const [right, ahead] of [
    [0, 1],
    [0, -1],
    [1, 0],
    [-1, 0],
    [1, 1],
  ]) {
    const eye = new Vector3(20, 12, 0),
      target = new Vector3(25, 9, 0);
    const before = eye.clone(),
      offset = target.clone().sub(eye);
    keyboardPan(eye, target, right, ahead, 1, terrain);
    const delta = eye.clone().sub(before);
    assert.ok(Math.abs(Math.hypot(delta.x, delta.z) - 8.5) < 1e-8);
    assert.ok(Math.abs(eye.y - ground(eye.x, eye.z) - 10) < 1e-8);
    assert.ok(offset.distanceTo(target.clone().sub(eye)) < 1e-8);
    assert.equal(Math.sign(delta.x), ahead);
    assert.equal(Math.sign(delta.z), right);
  }
});

test('右键保持按下时，滚轮缩放后的平移继续沿坡面移动', (t) => {
  const terrain = slopingPlane((x) => x * 0.4);
  globalThis.window = new EventTarget();
  globalThis.document = new EventTarget();
  const canvas = Object.assign(new EventTarget(), {
    clientHeight: 700,
    style: {},
    getRootNode: () => document,
    ownerDocument: document,
  });
  const camera = new PerspectiveCamera(41, 1, 1, 30000);
  camera.position.set(0, 3, 50);
  const controls = new OrbitControls(camera);
  const lifecycle = new AbortController();
  t.after(() => {
    lifecycle.abort();
    controls.dispose();
    delete globalThis.window;
    delete globalThis.document;
  });
  controls.enableDamping = true;
  controls.screenSpacePanning = false;
  controls.target.set(0, 0, 20);
  controls.update();
  bindMapNavigation(
    canvas,
    camera,
    controls,
    terrain,
    () => undefined,
    () => {},
    () => {},
    lifecycle.signal,
  );

  controls.connect(canvas);
  const height = () =>
    camera.position.y - terrain.heightAt(camera.position.x, camera.position.z);
  controls.dispatchEvent({ type: 'start' });
  controls.pan(-80, 0);
  const beforeZoom = camera.position.clone();
  canvas.dispatchEvent(
    Object.assign(new Event('wheel', { cancelable: true }), {
      deltaY: 100,
      deltaMode: 0,
    }),
  );
  assert.ok(camera.position.distanceTo(beforeZoom) > 0.1);
  const clearance = height(),
    radius = controls.getDistance(),
    startX = camera.position.x;
  controls.pan(-400, 0);
  controls.dispatchEvent({ type: 'end' });
  for (let i = 0; i < 90; i++) controls.update();
  assert.ok(camera.position.x > startX + 5);
  assert.ok(
    Math.abs(height() - clearance) < 1e-7,
    JSON.stringify({ height: height(), clearance }),
  );
  assert.ok(Math.abs(controls.getDistance() - radius) < 1e-7);
});

test('全景长按 D 平移后，分享保留相机位置、目标和距离', () => {
  const terrain = createNavigationGround(-22);
  const viewport = { width: 1280, height: 800 };
  const frame = { left: 50, top: 60, width: 1000, height: 680 };
  const { position, target } = overviewPose(null, frame, viewport);
  for (let i = 0; i < 150; i++)
    keyboardPan(position, target, 1, 0, 1 / 60, terrain);
  assert.ok(target.x > 6000);
  const span =
    (position.distanceTo(target) *
      Math.tan((41 * Math.PI) / 360) *
      frame.height) /
    viewport.height;
  const saved = decodeShare(
    encodeShare({
      position: position.toArray(),
      target: target.toArray(),
      span,
      preset: 'day',
    }),
    [],
  );
  assert.ok(position.distanceTo(new Vector3(...saved.position)) < 0.01);
  assert.ok(target.distanceTo(new Vector3(...saved.target)) < 0.01);
  assert.ok(Math.abs(saved.span - span) < 0.005);
});

test('推进和拉远都停在沿途第一道窄坡前，即使请求的终点已越过坡顶', () => {
  for (const sign of [1, -1]) {
    const xs = [-100, -4.1, -4, -3.9, 3.9, 4, 4.1, 100];
    const vertices = [];
    for (let i = 1; i < xs.length; i++) {
      const face = (x, z) => [x, x === 4 * sign ? 6 : 0, z];
      const a = xs[i - 1],
        b = xs[i];
      vertices.push(
        ...face(a, -5),
        ...face(a, 5),
        ...face(b, -5),
        ...face(b, -5),
        ...face(a, 5),
        ...face(b, 5),
      );
    }
    const mesh = new Mesh(
      new BufferGeometry().setAttribute(
        'position',
        new Float32BufferAttribute(vertices, 3),
      ),
    );
    mesh.userData.layer = 'terrain';
    const terrain = createNavigationGround(0);
    terrain.attach(mesh);
    const eye = new Vector3(0, sign === 1 ? 9.5 : 5, 0),
      dir = new Vector3(1, -0.5, 0).normalize();
    // Keep the unshifted sightline above the ridge but intersect the clearance envelope.
    const target = eye.clone().addScaledVector(dir, 10);
    dollyAlongView(eye, target, sign === 1 ? 0.1 : 3, terrain, false);
    assert.ok(eye.x * sign > 3.9 && eye.x * sign < 4, JSON.stringify(eye));
    assert.ok(eye.y - terrain.heightAt(eye.x, eye.z) >= MIN_EYE_HEIGHT - 1e-7);
    const stopped = eye.clone();
    dollyAlongView(eye, target, sign === 1 ? 0.1 : 3, terrain, false);
    assert.ok(eye.distanceTo(stopped) < 0.001);
    dollyAlongView(eye, target, sign === 1 ? 1.4 : 0.7, terrain, false);
    assert.ok(eye.x * sign < 3.9);
  }
});

test('发布模型的修整地面、后退上坡和东校园普通楼栋使用真实三角面', async () => {
  const bytes = await readFile(
    new URL('../public/models/base.glb', import.meta.url),
  );
  const end = 20 + bytes.readUInt32LE(12);
  const doc = JSON.parse(bytes.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, bytes.subarray(end + 8));
  function loadNode(name) {
    const node = doc.nodes.find((n) => n.name === name);
    const root = new Group();
    root.userData = node.extras;
    for (const primitive of doc.meshes[node.mesh].primitives)
      root.add(new Mesh(decode(primitive)));
    return root;
  }
  const terrain = createNavigationGround(-22);
  const supports = new Group();
  supports.add(loadNode('terrain'), loadNode('terrain-liangfeng-bed'));
  terrain.attach(supports);
  for (const [east, south] of [
    [-158, 819],
    [-158, 805],
  ]) {
    const bed = terrain.heightAt(east, south);
    assert.ok(bed > 1 && bed < (south === 819 ? 2.87 : 3.34));
  }
  const crossing = loadNode('navigation-liangfeng-deck');
  crossing.visible = false;
  supports.add(crossing);
  terrain.attach(supports);
  assert.ok(Math.abs(terrain.heightAt(-158, 812) - 3.725) < 0.02);
  for (const direction of [-1, 1]) {
    const x = direction === 1 ? -186 : -133;
    const position = new Vector3(x, terrain.heightAt(x, 812) + 3, 812);
    const target = position.clone().add(new Vector3(direction * 10, -1, 0));
    for (let step = 0; step < 270; step++) {
      const last = position.y;
      keyboardPan(position, target, 0, 1, 0.05, terrain);
      assert.ok(Math.abs(position.y - last) < 0.09);
      assert.ok(
        Math.abs(position.y - terrain.heightAt(position.x, 812) - 3) < 1e-6,
      );
    }
  }
  assert.ok(Math.abs(terrain.heightAt(-551.4, -848.6) - -4.033035) < 0.05);
  const eye = new Vector3(-734, terrain.heightAt(-734, 782) + 2.001, 782);
  const dir = new Vector3(Math.SQRT1_2, -0.08, -Math.SQRT1_2).normalize();
  const target = eye.clone().addScaledVector(dir, 25),
    start = eye.clone();
  dollyAlongView(eye, target, 1 / 0.75, terrain, false);
  for (let i = 0; i <= 100; i++) {
    const p = start.clone().lerp(eye, i / 100);
    assert.ok(p.y - terrain.heightAt(p.x, p.z) >= 1.9999);
  }
  // At this East Gate approach a level turn to face north ends inside the slope.
  const startEye = new Vector3(510, terrain.heightAt(510, -832) + 2.01, -832);
  const pivot = new Vector3(468.01627, -5.65185, -904.71795);
  const north = viewPose('north', pivot, startEye);
  assert.ok(
    north.position.y < terrain.heightAt(north.position.x, north.position.z),
  );
  for (let i = 0; i <= 20; i++) {
    const frame = startEye.clone().lerp(north.position, i / 20);
    liftAboveGround(frame, terrain);
    assert.ok(
      frame.y - terrain.heightAt(frame.x, frame.z) >= MIN_EYE_HEIGHT - 1e-9,
    );
  }
  assert.deepEqual(north.target, pivot);
  const b = JSON.parse(
    await readFile(new URL('../public/data/buildings.json', import.meta.url)),
  ).find((b) => b.id === 'east-north/faculty-1');
  const buildingRoot = loadNode(b.chunk);
  const above = new Vector3(b.center[0], 180, -b.center[1]),
    down = new Vector3(0, -1, 0);
  const roof = orbitSurfaceDistance(above, down, 180, [buildingRoot]);
  assert.ok(
    roof > 0 &&
      above.y - roof > 80 &&
      above.y - roof > terrain.heightAt(above.x, above.z) + 70,
  );
  freezeStaticTransforms(buildingRoot);
  assert.equal(orbitSurfaceDistance(above, down, 180, [buildingRoot]), roof);
  assert.equal(
    orbitSurfaceDistance(above, down, roof - 1, [buildingRoot]),
    undefined,
  );
  buildingRoot.visible = false;
  assert.equal(
    orbitSurfaceDistance(above, down, 180, [buildingRoot]),
    undefined,
  );
});

test('拉远时也会停在没有垂直侧壁的地形边缘', () => {
  const terrain = createNavigationGround(-22);
  const patch = new Mesh(new PlaneGeometry(10, 10).rotateX(-Math.PI / 2));
  patch.position.set(10, 4, 0);
  patch.userData.layer = 'terrain';
  terrain.attach(patch);
  const eye = new Vector3(0, 1, 0);
  const dir = new Vector3(1, 0.08, 0).normalize();
  // The end is already past the entire elevated patch.
  const distance = safeTravel(eye, dir, 25, terrain);
  const last = eye.clone().addScaledVector(dir, distance);
  assert.ok(last.x >= 4.999 && last.x < 5);
  assert.ok(last.y - terrain.heightAt(last.x, last.z) >= MIN_EYE_HEIGHT);
});

test('同一东高门近景继续缩放，分享前后保留各自的自由或建筑支点', () => {
  const g = createNavigationGround(0);
  for (const subjectPivot of [true, false]) {
    const pose = {
      selected: 'donggao-gate',
      view: null,
      subjectPivot,
      preset: 'day',
      position: [613.36, 10.14, -760.73],
      target: [597.55, 5.56, -755.99],
      span: 5.29,
    };
    const restored = decodeShare(encodeShare(pose), ['donggao-gate']);
    const eye = new Vector3(...pose.position),
      target = new Vector3(...pose.target);
    const sharedEye = new Vector3(...restored.position),
      sharedTarget = new Vector3(...restored.target);
    dollyAlongView(eye, target, 1.33, g, subjectPivot);
    dollyAlongView(
      sharedEye,
      sharedTarget,
      1.33,
      g,
      restoreSubjectPivot(restored),
    );
    assert.ok(
      eye.distanceTo(sharedEye) < 0.001 &&
        target.distanceTo(sharedTarget) < 0.001,
    );
    assert.equal(
      target.distanceTo(new Vector3(...pose.target)) < 0.001,
      subjectPivot,
    );
  }
});
