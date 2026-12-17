import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import * as THREE from 'three';
import { cloudField } from '../lib/campus/clouds.ts';
import { foliageTile, shapeCrown } from '../lib/campus/foliage.ts';
import { createLake, mirrorView } from '../lib/campus/lake.ts';
import { jinghuLotus } from '../lib/campus/lotus.ts';
import { createNightStyle, roadIllumination } from '../lib/campus/night.ts';
import { createPalette } from '../lib/campus/palette.ts';
import { shoreMask } from '../lib/campus/shore.ts';
import { fogRange } from '../lib/campus/sky.ts';

test('图书馆感应门保留透视，门厅照明和阅览窗分别切换', () => {
  const sky = new THREE.Texture();
  const style = createNightStyle(sky);
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(1.1, 2.25, 0.02),
    ['libraryDoorPane', 'libraryReadingLamp', 'libraryRibbon'].map(
      (name) => new THREE.MeshStandardMaterial({ name }),
    ),
  );
  const [glass, lamp, reading] = mesh.material;
  for (const dark of [false, true, false]) {
    style.apply(mesh, dark);
    assert(glass.transparent && !glass.depthWrite);
    assert.equal(glass.userData.nightWindows, undefined);
    const shader = {
      uniforms: {},
      fragmentShader: '#include <lights_fragment_end>',
    };
    glass.onBeforeCompile(shader);
    assert.equal(shader.uniforms.porchSky.value, sky);
    assert.equal(lamp.emissiveIntensity, dark ? 2.26 : 0.45);
    assert.equal(reading.emissiveIntensity, dark ? 0.76 : 0);
  }
  for (const mat of mesh.material) mat.dispose();
  mesh.geometry.dispose();
  sky.dispose();
});

test('报告厅的灯光沿幕墙分层，昼夜切换复用贴图，离场时释放', () => {
  const sky = new THREE.Texture();
  const style = createNightStyle(sky);
  const glass = new THREE.MeshStandardMaterial({ name: 'agriFoyerGlass' });
  const mesh = new THREE.Mesh(new THREE.BufferGeometry(), glass);
  const compile = () => {
    const shader = {
      uniforms: {},
      fragmentShader: '#include <lights_fragment_end>',
    };
    glass.onBeforeCompile(shader);
    return shader.uniforms.foyerGlow.value;
  };
  style.apply(mesh, true);
  const glow = compile();
  assert(glass.transparent && !glass.depthWrite);
  assert.equal(glass.side, THREE.FrontSide);
  const { width, height, data } = glow.image;
  const light = (z) =>
    data[Math.floor((height * z) / 32) * width + Math.floor(width / 2) + 1];
  for (let i = 0; i < 5; i++) {
    assert.ok(light(10.58 + 4.856 * i) > light(8.61 + 4.856 * i) + 38);
  }
  assert.ok(light(7.8) > light(22.4));
  assert.ok(glass.emissiveIntensity > 0);
  style.apply(mesh, false);
  assert.equal(glass.emissiveIntensity, 0);
  style.apply(mesh, true);
  assert.equal(glow, compile());
  let releases = 0;
  glow.addEventListener('dispose', () => releases++);
  glass.dispose();
  assert.equal(releases, 1);
  mesh.geometry.dispose();
  sky.dispose();
});

test('夜间路灯的暖光落在对应路缘，覆盖范围有限且不沿纹理边界延伸', () => {
  const positions = new THREE.Float32BufferAttribute(
    [-40, 6, 8, 35, 7, -29],
    3,
  );
  const lamps = new THREE.Points(
    new THREE.BufferGeometry().setAttribute('position', positions),
  );
  const { texture, extent } = roadIllumination(lamps);
  const { data, width, height } = texture.image;
  const read = (x, z) =>
    data[
      Math.floor(((z - extent.y) / extent.w) * height) * width +
        Math.floor(((x - extent.x) / extent.z) * width)
    ];
  assert.ok(read(-40, 8) > 240 && read(35, -29) > 240);
  assert.ok(read(-36, 8) > read(-31, 8));
  assert.equal(read(-26, 8), 0);
  assert.equal(read(0, 0), 0);
  assert.equal(data[0], 0);
  assert.equal(data.at(-1), 0);
  lamps.material.dispose();
  lamps.geometry.dispose();
  texture.dispose();
});

test('十一教两处门灯覆盖各自平台，灯光不延伸至整面墙', () => {
  const lamps = new THREE.Points(
    new THREE.BufferGeometry().setAttribute(
      'position',
      new THREE.Float32BufferAttribute([400, 6, 211, 489, 7, 257], 3),
    ),
  );
  const { texture, extent } = roadIllumination(lamps);
  const { data, width, height } = texture.image;
  const read = (x, z) =>
    data[
      Math.floor(((z - extent.y) / extent.w) * height) * width +
        Math.floor(((x - extent.x) / extent.z) * width)
    ];
  for (const [x, z] of [
    [424.73, 237.27],
    [457.03, 238.62],
  ]) {
    assert(read(x, z) > 152);
    assert(read(x, z - 2.25) > 26);
    assert.equal(read(x + 4.6, z), 0);
  }
  lamps.geometry.dispose();
  lamps.material.dispose();
  texture.dispose();
});

test('艺术学院斜廊两排灯光跟随开间，不越过两侧停车位', () => {
  const lamps = new THREE.Points(
    new THREE.BufferGeometry().setAttribute(
      'position',
      new THREE.Float32BufferAttribute([325, 6, 110, 369, 6, 156], 3),
    ),
  );
  const { texture, extent } = roadIllumination(lamps);
  const { data, width, height } = texture.image;
  const read = (u, v) => {
    const x = 348.5625 - 0.228837 * u - 0.973465 * v,
      z = 132.8493 - 0.973465 * u + 0.228837 * v;
    return data[
      Math.floor(((z - extent.y) * height) / extent.w) * width +
        Math.floor(((x - extent.x) * width) / extent.z)
    ];
  };
  for (const v of [-1.64, -5.97]) {
    for (const u of [-3.3, 0, 3.3]) assert(read(u, v) > 141);
    for (const u of [-9, 9]) assert.equal(read(u, v), 0);
  }
  assert(read(0, 3) < read(0, 0));
  texture.dispose();
  lamps.material.dispose();
  lamps.geometry.dispose();
});

test('礼堂柱廊和东侧入口的光斑在台阶外自然消退', () => {
  const lamps = new THREE.Points(
    new THREE.BufferGeometry().setAttribute(
      'position',
      new THREE.Float32BufferAttribute([-401, 5, 684, -341, 5, 610], 3),
    ),
  );
  const { texture, extent } = roadIllumination(lamps);
  const { data, width, height } = texture.image;
  const read = (x, z) =>
    data[
      Math.floor(((z - extent.y) * height) / extent.w) * width +
        Math.floor(((x - extent.x) * width) / extent.z)
    ];
  for (const x of [-388.626, -382.108, -375.716, -372.395]) {
    assert(read(x, 667) > 140);
    assert(read(x, 671) < read(x, 667));
    assert.equal(read(x, 677), 0);
  }
  assert(read(-365.57, 635.057) > 150);
  assert.equal(read(-364, 624.8), 0);
  texture.dispose();
  lamps.geometry.dispose();
  lamps.material.dispose();
});

test('活动中心的塔下灯环、展廊和两处门灯照亮各自地面', () => {
  const lamps = new THREE.Points(
    new THREE.BufferGeometry().setAttribute(
      'position',
      new THREE.Float32BufferAttribute([206, 6, -8, 344, 6, -73], 3),
    ),
  );
  const { texture, extent } = roadIllumination(lamps);
  const { data, width, height } = texture.image;
  const read = (x, n) =>
    data[
      Math.floor(((-n - extent.y) / extent.w) * height) * width +
        Math.floor(((x - extent.x) / extent.z) * width)
    ];
  for (let i = 0; i < 10; i++) {
    const angle = ((i + 0.25) * Math.PI) / 5;
    assert(
      read(239.9 + Math.cos(angle) * 5.29, 50.12 + Math.sin(angle) * 5.29) >
        150,
    );
  }
  for (const [x, n] of [
    [255.05, 53.16],
    [280.5, 23.28],
    [319.4, 36.88],
  ])
    assert(read(x, n) > 150);
  assert.equal(read(239.9, 50.12), 0);
  assert.equal(read(280.5, 17.9), 0);
  lamps.geometry.dispose();
  lamps.material.dispose();
  texture.dispose();
});

test('偏移构图下水平倒影与岸线逐点相接，水下物体被裁掉', () => {
  for (const [width, height, left, top] of [
    [1500, 800, -170, 30],
    [390, 844, 20, -185],
  ]) {
    const camera = new THREE.PerspectiveCamera(41, width / height, 1, 30000);
    camera.position.set(-438, 10, 712);
    camera.lookAt(-403, 3, 658);
    camera.setViewOffset(width, height, left, top, width, height);
    camera.updateMatrixWorld();
    const mirror = new THREE.PerspectiveCamera();
    const level = 1.52;
    mirrorView(camera, mirror, level);
    for (const y of [level, 7, 13]) {
      const source = new THREE.Vector3(-403, y, 658);
      const reflected = source.clone().project(mirror);
      source.y = 2 * level - y;
      source.project(camera);
      assert.ok(Math.abs(source.x - reflected.x) < 1e-6);
      assert.ok(Math.abs(source.y + reflected.y) < 1e-6);
      assert.ok(reflected.z >= -1.000001 && reflected.z <= 1);
    }
    assert.ok(new THREE.Vector3(-403, level - 0.5, 658).project(mirror).z < -1);
  }
});

test('精细画质只在近水时多画一次，异常后还原水材质和渲染目标', () => {
  const tile = foliageTile();
  const lake = createLake(tile);
  const scene = new THREE.Scene();
  const water = new THREE.MeshStandardMaterial({ name: 'water' });
  const surface = new THREE.Mesh(
    new THREE.PlaneGeometry(24, 24).rotateX(-Math.PI / 2),
    water,
  );
  surface.position.y = 3;
  scene.add(surface);
  scene.updateMatrixWorld();
  lake.attach(scene);
  const eye = new THREE.PerspectiveCamera(41, 1, 1, 30000);
  eye.position.set(0, 10, 21);
  eye.lookAt(0, 3, 0);
  let target = null,
    calls = 0;
  const renderer = {
    getRenderTarget: () => target,
    setRenderTarget: (t) => {
      target = t;
    },
    render: (s, c) => {
      calls++;
      assert.equal(s, scene);
      assert.ok(Math.abs(c.position.y + 4) < 1e-6);
      assert.equal(water.visible, false);
      assert.ok(target);
    },
  };
  lake.render(renderer, scene, eye, false);
  assert.equal(calls, 0);
  lake.render(renderer, scene, eye, true);
  assert.equal(calls, 1);
  assert.equal(water.visible, true);
  assert.equal(target, null);
  eye.position.y = 1000;
  lake.render(renderer, scene, eye, true);
  assert.equal(calls, 1);
  eye.position.y = 10;
  renderer.render = () => {
    throw new Error('interrupted');
  };
  assert.throws(() => lake.render(renderer, scene, eye, true), /interrupted/);
  assert.equal(water.visible, true);
  assert.equal(target, null);
  lake.dispose();
  tile.dispose();
  water.dispose();
  surface.geometry.dispose();
});

test('自动档的近水停留只刷新一次，移动、高空、背对水面或禁用水层时跳过倒影', () => {
  const tile = foliageTile();
  const lake = createLake(tile);
  const scene = new THREE.Scene();
  const water = new THREE.MeshStandardMaterial({ name: 'water' });
  const sheet = new THREE.Mesh(
    new THREE.PlaneGeometry(60, 48).rotateX(-Math.PI / 2),
    water,
  );
  scene.add(sheet);
  scene.updateMatrixWorld();
  lake.attach(scene);
  const eye = new THREE.PerspectiveCamera(41, 1, 1, 30000);
  eye.position.set(0, 108, 56);
  eye.lookAt(0, 0, 0);
  const rest = (t, moving = false, enabled = true) =>
    lake.updateRest(t, eye, moving, enabled);
  let count = 0;
  const renderer = {
    getRenderTarget: () => null,
    setRenderTarget() {},
    render() {
      count++;
    },
  };
  const draw = () => lake.render(renderer, scene, eye, lake.settled);
  assert.equal(rest(0), false);
  assert.equal(lake.pending, true);
  assert.equal(rest(460, true), false);
  draw();
  assert.equal(count, 0);
  assert.equal(rest(480), false);
  assert.equal(rest(950), false);
  assert.equal(rest(960), true);
  assert.equal(lake.pending, false);
  draw();
  assert.ok(lake.strength > 0.9);
  assert.equal(count, 1);
  assert.equal(rest(5000), false);
  assert.equal(rest(5001, true), true);
  draw();
  assert.equal(lake.strength, 0);
  assert.equal(count, 1);
  eye.position.y = 500;
  eye.lookAt(0, 0, 0);
  assert.equal(rest(5010), false);
  assert.equal(rest(5510), false);
  assert.equal(lake.pending, false);
  eye.position.y = 5;
  eye.lookAt(0, 0, 150);
  rest(5550, true);
  rest(5600);
  assert.equal(rest(6400), false);
  eye.lookAt(0, 0, 0);
  rest(6500, true);
  rest(6550);
  assert.equal(rest(7100), true);
  assert.equal(rest(7150, false, false), true);
  assert.equal(rest(9800, false, false), false);
  assert.equal(lake.settled, false);
  assert.equal(lake.pending, false);
  lake.dispose();
  sheet.geometry.dispose();
  water.dispose();
  tile.dispose();
});

test('水面拼接内边不生成岸线，离岸后浅水过渡连续减弱', () => {
  const corners = [
    [-20, -20],
    [-20, 20],
    [20, 20],
    [20, -20],
  ];
  const faces = [
    [0, 1, 2],
    [0, 2, 3],
  ].map((indices) => {
    // Independent vertices as in a GLB with split UV seams.
    const p = indices.map(
      (i) => new THREE.Vector3(corners[i][0], 2, corners[i][1]),
    );
    return {
      triangle: new THREE.Triangle(...p),
      box: new THREE.Box3().setFromPoints(p),
    };
  });
  const { texture, extent } = shoreMask(faces);
  const { data, width, height } = texture.image;
  const strength = (x, z) =>
    data[
      Math.floor(((z - extent.y) / extent.w) * height) * width +
        Math.floor(((x - extent.x) / extent.z) * width)
    ];
  assert.ok(strength(19, 0) > 200);
  assert.ok(
    strength(19, 0) > strength(16, 0) && strength(16, 0) > strength(13, 0),
  );
  for (let i = -10; i <= 10; i++) assert.equal(strength(i, i), 0);
  texture.dispose();
});

test('镜湖荷叶和花瓣全部位于真实水面边界内，几何开销固定', () => {
  const mesh = jinghuLotus();
  const { vertices, waterLevel } = JSON.parse(
    readFileSync(new URL('../public/data/surfaces.json', import.meta.url)),
  ).find((s) => s.id === 'way/685589481');
  assert.equal(mesh.position.y, waterLevel);
  const position = mesh.geometry.getAttribute('position');
  const normals = mesh.geometry.getAttribute('normal');
  const coords = mesh.geometry.getAttribute('uv');
  assert.ok(mesh.geometry.index.count / 3 < 30000);
  for (let k = 0; k < position.count; k++) {
    const x = position.getX(k),
      y = -position.getZ(k);
    let inside = false;
    for (let i = 0, j = vertices.length - 1; i < vertices.length; j = i++) {
      const [a, b] = vertices[i],
        [c, d] = vertices[j];
      if (b > y !== d > y && x < a + ((c - a) * (y - b)) / (d - b))
        inside = !inside;
    }
    assert.ok(inside);
    const length = Math.hypot(
      normals.getX(k),
      normals.getY(k),
      normals.getZ(k),
    );
    assert.ok(Math.abs(length - 1) < 1e-5);
    if (coords.getY(k) > -2) assert.ok(position.getY(k) > 0);
  }
  mesh.geometry.dispose();
  mesh.material.dispose();
});

test('荷塘按需生成与复用，水纹在恢复游览时不会跳过整段暂停', () => {
  const tile = foliageTile();
  const lake = createLake(tile);
  const scene = new THREE.Scene();
  const eye = new THREE.Vector3(-436, 3, 714);
  const water = new THREE.MeshStandardMaterial({ name: 'water' });
  const sheet = new THREE.Mesh(
    new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2),
    water,
  );
  sheet.position.set(-435, 1.52, 700);
  sheet.updateMatrixWorld();
  assert.equal(lake.syncPlanting(scene, eye, true), false);
  lake.attach(sheet);
  assert.equal(lake.syncPlanting(scene, eye, false), false);
  assert.equal(scene.children.length, 0);
  assert.equal(lake.syncPlanting(scene, eye, true), true);
  const lotus = scene.children[0];
  assert.equal(lake.syncPlanting(scene, eye, true), false);
  assert.equal(lake.syncPlanting(scene, eye, false), true);
  assert.equal(lotus.visible, false);
  assert.equal(lake.syncPlanting(scene, new THREE.Vector3(), true), false);
  assert.equal(lake.syncPlanting(scene, eye, true), true);
  assert.equal(scene.children.length, 1);
  assert.equal(lotus.visible, true);
  const shader = { uniforms: {}, vertexShader: '', fragmentShader: '' };
  water.onBeforeCompile(shader);
  const drift = shader.uniforms.lakeDrift;
  assert.equal(drift.value, 0);
  lake.advance(16);
  assert.ok(drift.value > 0);
  const oneFrame = drift.value;
  lake.advance(60000);
  assert.ok(drift.value > oneFrame && drift.value < 8 * oneFrame);
  lotus.geometry.dispose();
  lotus.material.dispose();
  sheet.geometry.dispose();
  water.dispose();
  lake.dispose();
  tile.dispose();
});

test('普通楼的墙脚按本楼标高着色，地标保持原材质', () => {
  const palette = createPalette([
    {
      id: 'hall',
      name: '教学楼',
      insideCampus: true,
      category: 'academic',
      elevation: 12,
      bounds: [0, 0, 10, 10],
    },
  ]);
  const group = new THREE.Group();
  const stone = new THREE.MeshStandardMaterial({ name: 'stone' });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(6, 8), stone);
  mesh.position.set(5, 16, -5);
  const landmark = new THREE.Mesh(mesh.geometry.clone(), stone);
  landmark.name = 'landmark-own';
  group.add(mesh, landmark);
  palette.buildings(group, 'chunk-test');
  const tint = mesh.geometry.getAttribute('color');
  assert.ok(tint.getX(2) < tint.getX(0));
  assert.ok(tint.getZ(2) / tint.getZ(0) > tint.getX(2) / tint.getX(0));
  assert.equal(landmark.material, stone);
  assert.equal(landmark.geometry.hasAttribute('color'), false);
  for (const item of group.children) {
    item.geometry.dispose();
    item.material.dispose();
  }
});

test('云层与叶纹可复现，宽叶树细化不扩张水平净空', () => {
  assert.deepEqual(cloudField(128, 32), cloudField(128, 32));
  const a = foliageTile(),
    b = foliageTile();
  assert.deepEqual(a.image.data, b.image.data);
  a.dispose();
  b.dispose();
  const geometry = new THREE.SphereGeometry(2, 12, 8).translate(1, 5, 1);
  const positions = geometry.getAttribute('position');
  const original = positions.clone();
  geometry.setAttribute(
    'color',
    new THREE.Float32BufferAttribute(
      new Float32Array(positions.count * 3).fill(1),
      3,
    ),
  );
  shapeCrown(geometry);
  for (let i = 0; i < positions.count; i++) {
    assert.ok(
      Math.hypot(positions.getX(i), positions.getZ(i)) <=
        Math.hypot(original.getX(i), original.getZ(i)),
    );
  }
  geometry.dispose();
});

test('低视角能见远景层次，跨校取景恢复全景雾效', () => {
  for (const preset of ['day', 'morning', 'evening', 'night']) {
    const local = fogRange(preset, 80, 10);
    assert.ok(local.near >= 80 && local.near < 300 && local.far > 1500);
    assert.deepEqual(fogRange(preset, 4000, 10), fogRange(preset, 4000));
    assert.deepEqual(fogRange(preset, 1000, 800), fogRange(preset, 1000));
  }
});
