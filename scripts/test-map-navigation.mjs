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
  dollyMeters,
  keyboardPan,
  liftAboveGround,
  safeTravel,
  sightDistance,
  MIN_EYE_HEIGHT,
} from '../lib/campus/map-navigation.ts';
import {
  encodeShare,
  decodeShare,
  restoreSubjectPivot,
} from '../lib/campus/share.ts';

// 比例步长换算成米数：滚轮与手势仍是等比缩放。
function dollyScale(eye, target, scale, terrain, keepSubject) {
  return dollyMeters(
    eye,
    target,
    sightDistance(eye, target, terrain) * (1 - scale),
    terrain,
    keepSubject,
  );
}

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
  const contact = new Vector3(10, terrain.heightAt(10, 0) + MIN_EYE_HEIGHT, 0);
  assert.equal(safeTravel(contact, direction, 1, terrain), 0);

  const original = eye.clone();
  const target = eye.clone().addScaledVector(direction, 3);
  let previous = Infinity;
  let subject = true;
  for (let i = 0; i < 35; i++) {
    const before = eye.clone();
    subject = dollyScale(eye, target, 0.75, terrain, subject);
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
  dollyScale(eye, target, 1.33, terrain, false);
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
    () => false,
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

test('缩放按钮单击缓动一步，按住按视距恒速推进，松开即停', (t) => {
  const terrain = slopingPlane(() => 0);
  globalThis.window = new EventTarget();
  globalThis.document = new EventTarget();
  const canvas = Object.assign(new EventTarget(), {
    clientHeight: 700,
    style: {},
    getRootNode: () => document,
    ownerDocument: document,
  });
  const camera = new PerspectiveCamera(41, 1, 1, 30000);
  camera.position.set(0, 300, 200);
  const controls = new OrbitControls(camera);
  controls.target.set(0, 0, 0);
  controls.update();
  controls.connect(canvas);
  const lifecycle = new AbortController();
  t.after(() => {
    lifecycle.abort();
    controls.dispose();
    delete globalThis.window;
    delete globalThis.document;
  });
  let reduced = false;
  const navigation = bindMapNavigation(
    canvas,
    camera,
    controls,
    terrain,
    () => undefined,
    () => {},
    () => {},
    () => reduced,
    lifecycle.signal,
  );
  const sight = () => sightDistance(camera.position, controls.target, terrain);
  const axis = controls.target.clone().sub(camera.position).normalize();
  // 每帧沿视线推进的米数。
  const frame = (time) => {
    const before = camera.position.clone();
    navigation.step(time);
    controls.update();
    return camera.position.clone().sub(before).dot(axis);
  };

  // 单击：一步走完，先快后慢，250 ms 内结束。
  const start = sight();
  navigation.zoomPress(1, 0);
  navigation.zoomRelease();
  const travels = [];
  for (let time = 16; time <= 400; time += 16) travels.push(frame(time));
  const fraction = travels.reduce((sum, v) => sum + v, 0) / start;
  assert.ok(fraction > 0.1 && fraction < 0.5, `一步占视距 ${fraction}`);
  assert.ok(travels[0] > travels[1] && travels[1] > travels[2]);
  assert.ok(Math.abs(travels.slice(15).reduce((sum, v) => sum + v, 0)) < 1e-9);

  // 按住：一步结束后按视距比例恒速推进。
  navigation.zoomPress(1, 500);
  const rates = [];
  let previous = 500;
  for (let time = 516; time <= 900; time += 16) {
    const distance = sight();
    const moved = frame(time);
    if (time > 700) rates.push(moved / ((distance * (time - previous)) / 1000));
    previous = time;
  }
  assert.ok(rates.length > 5 && rates[0] > 0);
  assert.ok(
    Math.max(...rates) - Math.min(...rates) < 1e-9,
    `速度应与视距成正比：${rates.join(', ')}`,
  );

  // 松开即停。
  navigation.zoomRelease();
  const still = camera.position.clone();
  for (let time = 916; time <= 1100; time += 16) frame(time);
  assert.ok(camera.position.distanceTo(still) < 1e-9);

  // 连点两次：距离累加为两步。
  const pose = sight();
  navigation.zoomPress(1, 2000);
  navigation.zoomPress(1, 2000);
  navigation.zoomRelease();
  let doubled = 0;
  for (let time = 2016; time <= 2200; time += 16) doubled += frame(time);
  assert.ok(Math.abs(doubled - 2 * pose * fraction) < 1e-6);

  // 键盘与按钮同步，自动重复不再叠加。
  const key = (type, repeat = false) =>
    canvas.dispatchEvent(
      Object.assign(new Event(type, { cancelable: true }), {
        key: '+',
        repeat,
      }),
    );
  const beforeKey = sight();
  key('keydown');
  key('keydown', true);
  key('keyup');
  let keyed = 0;
  for (let time = 3000; time <= 3200; time += 16) keyed += frame(time);
  assert.ok(Math.abs(keyed - beforeKey * fraction) < 1e-6);

  // 减少动态效果：按下即到位，不等帧。
  reduced = true;
  const beforeJump = sight();
  const eye = camera.position.clone();
  navigation.zoomPress(1, 5000);
  assert.ok(
    Math.abs(eye.distanceTo(camera.position) - beforeJump * fraction) < 1e-6,
  );
  navigation.zoomRelease();

  // Q / E 绕枢轴偏航：一步 15°，按住恒速，松开即停，重复事件不叠加。
  reduced = false;
  const bearing = () =>
    Math.atan2(
      camera.position.x - controls.target.x,
      camera.position.z - controls.target.z,
    );
  const yawKey = (type, key, repeat = false) =>
    canvas.dispatchEvent(
      Object.assign(new Event(type, { cancelable: true }), { key, repeat }),
    );
  const tick = (time) => {
    navigation.step(time);
    controls.update();
  };
  const radius = controls.getDistance();
  const turned = bearing();
  yawKey('keydown', 'q');
  yawKey('keydown', 'q', true);
  yawKey('keyup', 'q');
  for (let time = 4000; time <= 4200; time += 16) tick(time);
  assert.ok(Math.abs(bearing() - turned - Math.PI / 12) < 1e-9);
  assert.ok(Math.abs(controls.getDistance() - radius) < 1e-9);

  // 按住 Q：一步之后按恒定角速度推进。
  yawKey('keydown', 'q');
  const deltas = [];
  let lastBearing = bearing();
  for (let time = 4216; time <= 4400; time += 16) {
    tick(time);
    const now = bearing();
    deltas.push(now - lastBearing);
    lastBearing = now;
  }
  const held = deltas.slice(1);
  assert.ok(held.length > 5 && held[0] > 0);
  assert.ok(Math.max(...held) - Math.min(...held) < 1e-9, '角速度恒定');

  // 松开即停；E 方向相反。
  yawKey('keyup', 'q');
  const stillBearing = bearing();
  for (let time = 4416; time <= 4600; time += 16) tick(time);
  assert.ok(Math.abs(bearing() - stillBearing) < 1e-12);
  const beforeE = bearing();
  yawKey('keydown', 'e');
  yawKey('keyup', 'e');
  for (let time = 5000; time <= 5200; time += 16) tick(time);
  assert.ok(Math.abs(beforeE - bearing() - Math.PI / 12) < 1e-9);

  // 减少动态效果：按下即转到位。
  reduced = true;
  const beforeJumpYaw = bearing();
  yawKey('keydown', 'q');
  assert.ok(Math.abs(bearing() - beforeJumpYaw - Math.PI / 12) < 1e-9);
  yawKey('keyup', 'q');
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
    dollyScale(eye, target, sign === 1 ? 0.1 : 3, terrain, false);
    assert.ok(eye.x * sign > 3.9 && eye.x * sign < 4, JSON.stringify(eye));
    assert.ok(eye.y - terrain.heightAt(eye.x, eye.z) >= MIN_EYE_HEIGHT - 1e-7);
    const stopped = eye.clone();
    dollyScale(eye, target, sign === 1 ? 0.1 : 3, terrain, false);
    assert.ok(eye.distanceTo(stopped) < 0.001);
    dollyScale(eye, target, sign === 1 ? 1.4 : 0.7, terrain, false);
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
  function loadNode(node) {
    const root = new Group();
    root.userData = node.extras;
    for (const primitive of doc.meshes[node.mesh].primitives)
      root.add(new Mesh(decode(primitive)));
    return root;
  }
  const terrain = createNavigationGround(-22);
  const supports = new Group();
  const groundNodes = doc.nodes.filter(
    (node) => node.extras?.layer === 'terrain',
  );
  assert.ok(groundNodes.some((node) => node.name === 'terrain-liangfeng-bed'));
  supports.add(...groundNodes.map(loadNode));
  terrain.attach(supports);
  for (const [east, south] of [
    [-158, 819],
    [-158, 805],
  ]) {
    const bed = terrain.heightAt(east, south);
    assert.ok(bed > 1 && bed < (south === 819 ? 2.87 : 3.34));
  }
  const crossing = loadNode(
    doc.nodes.find((node) => node.name === 'navigation-liangfeng-deck'),
  );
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
  dollyScale(eye, target, 1 / 0.75, terrain, false);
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
  const buildingRoot = loadNode(doc.nodes.find((node) => node.name === b.chunk));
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

test('立交下层可平穿，拉远再推进仍在桥下，从上方下降则停在桥面', () => {
  const road = new Mesh(new PlaneGeometry(20, 20).rotateX(-Math.PI / 2));
  road.userData.layer = 'navigation';
  const deck = road.clone();
  deck.name = 'navigation-overpass-test';
  deck.scale.x = 0.2;
  deck.position.y = 4;
  const terrain = createNavigationGround(-22);
  terrain.attach(new Group().add(road, deck));
  assert.equal(terrain.heightAt(0, 0), 4);

  const eye = new Vector3(-3, 2, 0);
  assert.equal(safeTravel(eye, new Vector3(1, 0, 0), 6, terrain), 6);
  keyboardPan(eye, new Vector3(), 0, 1, 0.75, terrain);
  liftAboveGround(eye, terrain);
  assert.deepEqual(eye.toArray(), [0, 2, 0]);

  const target = new Vector3(1, 0, 0);
  dollyMeters(eye, target, -3, terrain, false);
  const stop = eye.y;
  liftAboveGround(eye, terrain, target);
  dollyMeters(eye, target, 1, terrain, false);
  assert.ok(2 < stop && stop < 4 && eye.y < stop);

  eye.set(0, 10, 0);
  dollyMeters(eye, new Vector3(), 10, terrain, false);
  assert.ok(Math.abs(eye.y - 6) < 0.001);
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
    dollyScale(eye, target, 1.33, g, subjectPivot);
    dollyScale(sharedEye, sharedTarget, 1.33, g, restoreSubjectPivot(restored));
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

test('yaw over non-monotonic terrain ridge maintains eye clearance and ignores modifier combos', (t) => {
  // Narrow ridge sits midway along the yaw arc to verify continuous clearance checks.
  const ridge = (x, z) => (x > 2 && x < 8 && z > 2 && z < 8 ? 15 : 0);
  const terrain = slopingPlane(ridge);
  globalThis.window = new EventTarget();
  globalThis.document = new EventTarget();
  const canvas = Object.assign(new EventTarget(), {
    clientHeight: 700,
    style: {},
    getRootNode: () => document,
    ownerDocument: document,
  });
  const camera = new PerspectiveCamera(41, 1, 1, 30000);
  camera.position.set(0, 6, 8);
  const controls = new OrbitControls(camera);
  controls.target.set(0, 0, 0);
  controls.update();
  controls.connect(canvas);
  const lifecycle = new AbortController();
  let interacted = 0;
  t.after(() => {
    lifecycle.abort();
    controls.dispose();
    delete globalThis.window;
    delete globalThis.document;
  });
  const nav = bindMapNavigation(
    canvas,
    camera,
    controls,
    terrain,
    () => undefined,
    () => {
      interacted++;
    },
    () => {},
    () => false,
    lifecycle.signal,
  );

  // Browser shortcuts with Ctrl/Meta/Alt must never be hijacked.
  for (const mod of ['ctrlKey', 'metaKey', 'altKey']) {
    for (const key of ['q', 'e', 'w', '+', '-', 'Home']) {
      const ev = Object.assign(new Event('keydown', { cancelable: true }), {
        key,
        [mod]: true,
        repeat: false,
      });
      canvas.dispatchEvent(ev);
      assert.equal(ev.defaultPrevented, false, `${mod}+${key} was hijacked`);
    }
  }
  assert.equal(interacted, 0);

  // Hold Q across the narrow ridge and verify every frame keeps >= MIN_EYE_HEIGHT clearance.
  let now = 100;
  const origNow = performance.now.bind(performance);
  performance.now = () => now;
  try {
    canvas.dispatchEvent(
      Object.assign(new Event('keydown', { cancelable: true }), {
        key: 'q',
        repeat: false,
      }),
    );
    for (let i = 0; i < 60; i++) {
      now += 16;
      nav.step(now);
      controls.update();
      const { x, y, z } = camera.position;
      assert.ok(
        y >= terrain.heightAt(x, z) + MIN_EYE_HEIGHT - 1e-6,
        `Yaw clipped terrain at (${x.toFixed(2)}, ${y.toFixed(2)}, ${z.toFixed(2)})`,
      );
    }
    canvas.dispatchEvent(
      Object.assign(new Event('keyup', { cancelable: true }), { key: 'q' }),
    );
  } finally {
    performance.now = origNow;
  }
});
