import test from 'node:test';
import { readFileSync } from 'node:fs';
import { createPrimitiveDecoder } from './draco-geometry.mjs';
import { measureWindows } from '../lib/campus/window-finish.ts';
import assert from 'node:assert/strict';
import {
  BufferGeometry,
  Float32BufferAttribute,
  Uint8BufferAttribute,
  Matrix4,
  Mesh,
  MeshStandardMaterial,
  Texture,
  Vector2,
  Vector4,
} from 'three';
import { windowLights, createNightStyle } from '../lib/campus/night.ts';
import { finishLanding, northLobby } from '../lib/campus/portico.ts';

test('连续玻璃分格只在共用窗沿拆分角点，保留法线、颜色和原三角形', () => {
  const g = new BufferGeometry();
  g.setAttribute(
    'position',
    new Float32BufferAttribute(
      [0, 0, 0, 2, 0, 0, 2, 2, 0, 0, 2, 0, 2, 4, 0, 0, 4, 0],
      3,
    ),
  );
  g.setIndex([0, 1, 2, 0, 2, 3, 3, 2, 4, 3, 4, 5]);
  g.computeVertexNormals();
  g.setAttribute(
    'color',
    new Uint8BufferAttribute([35, 46, 62, 87, 94, 152], 1, true),
  );
  const before = g.clone(),
    attr = measureWindows(g);
  assert.equal(attr.count, 8);
  assert(g.attributes.color.normalized);
  for (let i = 0; i < g.index.count; i++) {
    const a = before.index.getX(i),
      b = g.index.getX(i);
    for (const name of ['position', 'color', 'normal']) {
      const source = before.attributes[name],
        result = g.attributes[name];
      assert.equal(result.itemSize, source.itemSize);
      for (let c = 0; c < source.itemSize; c++)
        assert.equal(result.getComponent(b, c), source.getComponent(a, c));
    }
    assert.equal(
      attr.getY(b),
      g.attributes.position.getY(b) / 2 - (i >= 6 ? 1 : 0),
    );
  }
  const index = g.index;
  assert.deepEqual(measureWindows(g).array, attr.array);
  assert.equal(g.index, index);
  g.dispose();
  before.dispose();
});

test('土木学院实体幕墙的两档网格无额外百叶，塔楼亮度低于一层门廊', async () => {
  for (const [lod, count] of [
    ['base', 312],
    ['chunk-n2-n3', 52],
  ]) {
    const buf = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + buf.readUInt32LE(12);
    const gltf = JSON.parse(buf.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, buf.subarray(end + 8));
    const node = gltf.nodes.find((o) => o.name === 'chunk-n2-n3');
    let tower = 0,
      door = 0;
    for (const q of gltf.meshes[node.mesh].primitives) {
      const mat = gltf.materials[q.material].name;
      if (mat !== 'glass' && mat !== 'residenceGlass') continue;
      const g = decode(q),
        pane = measureWindows(g),
        p = g.attributes.position,
        lamp = windowLights(g, new Matrix4());
      for (let i = 0; i < g.index.count; i += 3) {
        const ids = [0, 1, 2].map((j) => g.index.getX(i + j));
        const mean = (f) => ids.reduce((s, v) => s + f(v), 0) / 3;
        const x = mean((v) => p.getX(v)),
          y = mean((v) => p.getY(v)),
          z = mean((v) => p.getZ(v));
        if (z < 838.17 || z > 838.42 || x < -492 || x > -476.68) continue;
        const curtain = mat === 'residenceGlass' && y >= 8.9 && y < 33.45;
        const foyer = mat === 'glass' && y > 1.29 && y < 3.84;
        if (!curtain && !foyer) continue;
        if (curtain) tower++;
        else door++;
        for (const v of ids) {
          assert.equal(pane.getZ(v), 0);
          assert(
            Math.abs(lamp[v] - (curtain ? 0.054 : 0.207)) < 0.002,
            lod + ' ' + [x, y, z, lamp[v]],
          );
        }
      }
      g.dispose();
    }
    assert.equal(tower, count);
    assert(door >= 4);
  }
});

test('水塔灯光随距离衰减，保留砖墙、铜扶手和展柜本色', () => {
  const style = createNightStyle();
  for (const name of [
    'studentTowerMasonry',
    'studentTowerBrick',
    'studentTowerTank',
    'cafeCopperRail',
    'cafeStairSteel',
    'cafeChequerPlate',
    'campusExhibition',
  ]) {
    const material = new MeshStandardMaterial({ name });
    const mesh = new Mesh(new BufferGeometry(), material);
    const tower = name !== 'campusExhibition';
    style.apply(mesh, true);
    const key = material.customProgramCacheKey();
    const shader = {
      vertexShader: '#include <worldpos_vertex>',
      fragmentShader: '#include <emissivemap_fragment>',
    };
    material.onBeforeCompile(shader);
    assert.match(
      shader.fragmentShader,
      /totalEmissiveRadiance \*= diffuseColor\.rgb/,
    );
    assert.equal(
      shader.vertexShader.includes('vec3(239.9,6.54,-50.12)'),
      tower,
    );
    assert.equal(shader.fragmentShader.includes('length(towerOffset)'), tower);
    assert.equal(material.emissiveIntensity, tower ? 0.54 : 1.46);
    style.apply(mesh, false);
    assert.equal(material.emissiveIntensity, 0);
    style.apply(mesh, true);
    assert.equal(material.customProgramCacheKey(), key);
    mesh.geometry.dispose();
    material.dispose();
  }
});

test('汇学堂两档模型的七扇门厅高窗共享暖光，不叠加教室分格与卷帘', async () => {
  for (const lod of ['base', 'huixue']) {
    const buf = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + buf.readUInt32LE(12);
    const gltf = JSON.parse(buf.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, buf.subarray(end + 8));
    const hall = gltf.nodes.find((n) => n.name === 'landmark-huixue');
    const bays = new Set(),
      brightness = new Set();
    for (const p of gltf.meshes[hall.mesh].primitives) {
      if (gltf.materials[p.material].name !== 'glass') continue;
      const mesh = decode(p);
      const pos = mesh.attributes.position;
      const lights = windowLights(mesh, new Matrix4());
      const attrs = measureWindows(mesh);
      for (let i = 0; i < pos.count; i++) {
        const dz = pos.getZ(i) - 510.725;
        if (
          Math.abs(pos.getX(i) + 182.85) > 0.25 ||
          Math.abs(pos.getY(i) - 14.77) > 2.46 ||
          Math.abs(dz) > 9
        )
          continue;
        assert.equal(attrs.getZ(i), 0, lod);
        assert(lights[i] > 0.1 && lights[i] < 0.5, lod);
        bays.add(Math.round(dz / 2.545));
        brightness.add(lights[i]);
      }
      mesh.dispose();
    }
    assert.equal(bays.size, 7, lod);
    assert.equal(brightness.size, 1, lod);
  }
});

test('大礼堂间接光只影响南门石材和门框，关闭夜景后恢复底色', () => {
  const style = createNightStyle();
  for (const name of [
    'auditoriumAshlar',
    'auditoriumGranite',
    'auditoriumStone',
    'auditoriumFrame',
    'auditoriumIvory',
    'auditoriumBrass',
    'auditoriumRoof',
    'white',
  ]) {
    const material = new MeshStandardMaterial({ name });
    const mesh = new Mesh(new BufferGeometry(), material);
    const original = material.emissiveIntensity;
    const on = name !== 'white' && name !== 'auditoriumRoof';
    style.apply(mesh, true);
    const shader = {
      vertexShader: '#include <worldpos_vertex>',
      fragmentShader: '#include <emissivemap_fragment>',
    };
    material.onBeforeCompile(shader);
    assert.equal(
      shader.vertexShader.includes('vec3(-380.5105,7.58,666.58)'),
      on,
    );
    assert.equal(shader.fragmentShader.includes('dot(pier,pier)'), on);
    if (!on) assert.equal(material.emissive.getHex(), 0);
    assert.equal(material.emissiveIntensity, on ? 0.395 : original);
    style.apply(mesh, false);
    assert.equal(material.emissiveIntensity, on ? 0 : original);
    mesh.geometry.dispose();
    material.dispose();
  }
});

test('艺术学院西门三组门扇与上亮共用廊灯，办公室保留独立亮窗', async () => {
  for (const lod of ['base', 'chunk-p0-n1']) {
    const raw = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + raw.readUInt32LE(12);
    const gltf = JSON.parse(raw.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, raw.subarray(end + 8));
    const node = gltf.nodes.find((n) => n.name === 'chunk-p0-n1');
    const doors = new Set();
    const offices = new Set();
    for (const p of gltf.meshes[node.mesh].primitives) {
      if (gltf.materials[p.material].name !== 'artsCourtyardGlass') continue;
      const mesh = decode(p);
      const pos = mesh.attributes.position;
      const lights = windowLights(mesh, new Matrix4());
      const attrs = measureWindows(mesh);
      for (let i = 0; i < pos.count; i++) {
        const x = pos.getX(i) - 355.91149,
          z = pos.getZ(i) - 131.12173,
          y = pos.getY(i);
        const u = -0.228837 * x - 0.973465 * z;
        const v = -0.973465 * x + 0.228837 * z;
        if (y > 6.3) {
          offices.add(lights[i]);
          continue;
        }
        if (
          Math.abs(v - 0.08) > 0.104 ||
          Math.abs(u) > 4.67 ||
          y < 3.21 ||
          y > 5.9
        )
          continue;
        assert.equal(attrs.getZ(i), 0, lod);
        assert(Math.abs(lights[i] - 0.24) < 1e-6, lod);
        if (Math.abs(y - 5.42) > 0.02)
          doors.add(Math.round(u / 3.3) + (y < 5.42 ? '-door' : '-transom'));
      }
      mesh.dispose();
    }
    assert.equal(doors.size, 6, lod);
    assert(offices.has(0) && offices.size > 2, lod);
  }
});

test('大礼堂五开间共用门厅照明，门玻璃保留实物窗格，楼上独立照明', async () => {
  for (const lod of ['base', 'auditorium']) {
    const raw = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + raw.readUInt32LE(12);
    const gltf = JSON.parse(raw.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, raw.subarray(end + 8));
    const hall = gltf.nodes.find((n) => n.name === 'landmark-auditorium');
    const panes = gltf.meshes[hall.mesh].primitives.find(
      (p) => gltf.materials[p.material].name === 'glass',
    );
    const mesh = decode(panes);
    const pos = mesh.attributes.position;
    const lights = windowLights(mesh, new Matrix4());
    const attrs = measureWindows(mesh);
    const centre = new Set();
    let upper = 0;
    for (let j = 0; j < pos.count; j++) {
      const dx = pos.getX(j) + 380.5105;
      if (Math.abs(pos.getZ(j) - 665.03355) > 0.04 || Math.abs(dx) > 6.91)
        continue;
      if (pos.getY(j) > 5.45) {
        assert(Math.abs(lights[j] - 0.24) > 0.01);
        if (attrs.getZ(j) > 0) upper++;
        continue;
      }
      assert.equal(attrs.getZ(j), 0, lod);
      assert(Math.abs(lights[j] - 0.24) < 1e-5, lod);
      centre.add(Math.round(dx / 2.86));
    }
    assert.equal(centre.size, 5, lod);
    assert(upper >= 20, lod);
    mesh.dispose();
  }
});

test('机械学院两档模型的南门共用一组门厅照明，与外墙的教室相互独立', async () => {
  for (const lod of ['base', 'chunk-n1-n3']) {
    const raw = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + raw.readUInt32LE(12);
    const gltf = JSON.parse(raw.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, raw.subarray(end + 8));
    const zone = gltf.nodes.find((n) => n.name === 'chunk-n1-n3');
    const doors = new Set(),
      lights = new Set(),
      above = new Set();
    for (const prim of gltf.meshes[zone.mesh].primitives) {
      if (gltf.materials[prim.material].name !== 'tenGlass') continue;
      const part = decode(prim);
      const p = part.attributes.position,
        light = windowLights(part, new Matrix4()),
        panes = measureWindows(part);
      for (let i = 0; i < p.count; i++) {
        const dx = p.getX(i) + 268.35;
        if (Math.abs(dx) > 4.435 || Math.abs(p.getZ(i) - 1025.23) > 0.108)
          continue;
        if (Math.abs(p.getY(i) - 3.523) < 1.242) {
          doors.add(Math.round((dx * 100) / 10));
          assert.equal(panes.getZ(i), 0, lod + ' duplicate frames');
          assert(light[i] > 0.14 && light[i] < 0.38, lod + ' door light');
          lights.add(light[i]);
        } else if (p.getY(i) > 6.4) above.add(light[i]);
      }
      part.dispose();
    }
    assert.equal(doors.size, 8, lod);
    assert.equal(lights.size, 1, lod);
    assert(
      above.size > 1 && !above.has([...lights][0]),
      lod + ' upper windows',
    );
  }
});

test('工训中心车间的横排气窗跟随下方玻璃，保留卷帘门开间', async () => {
  for (const lod of ['base', 'chunk-n1-n3']) {
    const raw = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + raw.readUInt32LE(12);
    const gltf = JSON.parse(raw.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, raw.subarray(end + 8));
    const region = gltf.nodes.find((n) => n.name === 'chunk-n1-n3');
    const found = new Map();
    for (const prim of gltf.meshes[region.mesh].primitives) {
      if (gltf.materials[prim.material].name !== 'glass') continue;
      const mesh = decode(prim),
        light = windowLights(mesh, new Matrix4()),
        p = mesh.attributes.position,
        attr = measureWindows(mesh);
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i),
          z = p.getZ(i),
          y = p.getY(i);
        if (
          x < -257.16 ||
          x > -215.46 ||
          z < 1043.63 ||
          z > 1043.79 ||
          y < 2.65 ||
          y > 7.5
        )
          continue;
        const k = Math.floor((x + 257.3274) / (42.04 / 9)) + (y > 5.11 ? 9 : 0);
        if (found.has(k))
          assert.equal(found.get(k), light[i], lod + ' bay ' + k);
        assert.equal(attr.getZ(i), 0);
        found.set(k, light[i]);
      }
      mesh.dispose();
    }
    assert.equal(found.size, 17, lod);
    assert(!found.has(6));
    assert.equal(new Set(found.values()).size, 2);
  }
});

test('独立窗片固定抽样、同片两三角一致，亮窗比例30–60%', () => {
  const positions = [];
  for (let i = 0; i < 1000; i++) {
    const x = (i % 50) * 3,
      y = Math.floor(i / 50) * 3.6;
    positions.push(
      x,
      y,
      0,
      x + 1,
      y,
      0,
      x + 1,
      y + 1,
      0,
      x,
      y,
      0,
      x + 1,
      y + 1,
      0,
      x,
      y + 1,
      0,
    );
  }
  const geometry = new BufferGeometry().setAttribute(
    'position',
    new Float32BufferAttribute(positions, 3),
  );
  const a = windowLights(geometry, new Matrix4());
  assert.deepEqual(windowLights(geometry, new Matrix4()), a);
  let lit = 0;
  for (let i = 0; i < 1000; i++) {
    const pane = Array.from(a.slice(i * 6, i * 6 + 6));
    assert.equal(new Set(pane).size, 1);
    if (pane[0] > 0) lit++;
  }
  assert.ok(lit > 300 && lit < 600, `${lit}/1000`);
  geometry.dispose();
});

test('日夜往返不累积压暗，玻璃只在夜间启用亮窗属性', () => {
  const style = createNightStyle();
  const mat = new MeshStandardMaterial({ name: 'grass', color: '#829963' });
  const mesh = new Mesh(new BufferGeometry(), mat),
    original = mat.color.clone();
  for (let i = 0; i < 3; i++) {
    style.apply(mesh, true);
    style.apply(mesh, false);
    assert.ok(mat.color.equals(original));
  }
  const glass = new MeshStandardMaterial({ name: 'glass' });
  const geo = new BufferGeometry().setAttribute(
    'position',
    new Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0], 3),
  );
  const pane = new Mesh(geo, glass);
  style.apply(pane, false);
  assert.equal(geo.hasAttribute('windowLight'), false);
  assert.equal(glass.userData.nightWindows, false);
  const preparedVersion = glass.version;
  style.apply(pane, true);
  assert.equal(glass.userData.nightWindows, true);
  assert.equal(glass.version, preparedVersion);
  assert.equal(geo.hasAttribute('windowLight'), true);
  style.apply(pane, false);
  assert.equal(glass.emissiveIntensity, 0);
  assert.equal(glass.userData.nightWindows, false);
  assert.equal(glass.version, preparedVersion);
});

test('近景窗面复用天空、图层开关和树冠贴图，切换昼夜无需重建材质', () => {
  const sky = new Texture();
  const layers = {
    mask: new Texture(),
    bounds: new Vector4(-1200, -1600, 2400, 3200),
    contact: { value: new Vector2(0.56, 0.51) },
  };
  const style = createNightStyle(sky, layers);
  const mat = new MeshStandardMaterial({ name: 'tenGlass' });
  const pane = new Mesh(
    new BufferGeometry().setAttribute(
      'position',
      new Float32BufferAttribute([0, 0, 0, 1, 0, 0, 1, 1, 0], 3),
    ),
    mat,
  );
  style.apply(pane, false);
  const shader = {
    vertexShader: '#include <begin_vertex>',
    fragmentShader: '#include <color_fragment>\n#include <lights_fragment_end>',
    uniforms: {},
  };
  mat.onBeforeCompile(shader);
  const u = shader.uniforms;
  assert.equal(u.paneCover.value, layers.mask);
  assert.equal(u.paneSky.value, sky);
  assert.equal(u.paneBounds.value, layers.bounds);
  layers.contact.value.y = 0;
  assert.equal(u.paneLayers.value.y, 0);
  const ver = mat.version;
  style.apply(pane, true);
  assert.equal(u.uNightWindows.value, 1);
  style.apply(pane, false);
  assert.equal(u.uNightWindows.value, 0);
  assert.equal(mat.version, ver);
  const sash = new MeshStandardMaterial({ name: 'campusSash' });
  style.apply(new Mesh(pane.geometry, sash), true);
  assert.equal(sash.emissive.getHex(), 0);
  assert.equal(sash.userData.nightWindows, undefined);
  for (const el of [mat, pane.geometry, sky, layers.mask, sash]) el.dispose();
});

test('荟萃楼北门石材与玻璃共用入口坐标，白天反射和夜间灯光能往返切换', () => {
  const grain = new Texture(),
    sky = new Texture();
  assert.equal(northLobby(undefined, grain), undefined);
  const lobby = northLobby(
    {
      elevation: 7,
      architecture: {
        origin: [10, 25],
        angle: Math.PI / 2,
        bounds: [-20, -10, 20, 12],
      },
    },
    grain,
  );
  assert.deepEqual(lobby.origin, [-2, 25, 7.58]);
  // Column-major mat2 takes the east/north offset into lobby space.
  const [a, b, c, d] = lobby.axis;
  assert.ok(
    Math.abs(2 * a + 5 * c - 5) < 1e-9 && Math.abs(2 * b + 5 * d + 2) < 1e-9,
  );
  const context = {
    lobby,
    mask: new Texture(),
    bounds: new Vector4(-1200, -1600, 2400, 3200),
    contact: { value: new Vector2(0.55, 0.48) },
  };
  const style = createNightStyle(sky, context);
  const geo = new BufferGeometry();
  const keys = new Set();
  for (const name of [
    'huiDoorGlass',
    'huiMirror',
    'huiSkyGlass',
    'huiGranite',
  ]) {
    const mat = new MeshStandardMaterial({ name });
    const mesh = new Mesh(geo, mat);
    const floor = name === 'huiGranite';
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.previous = { value: 3 };
    };
    if (floor) finishLanding(mat, lobby);
    style.apply(mesh, false);
    const shader = {
      uniforms: {},
      vertexShader: '#include <begin_vertex>',
      fragmentShader:
        '#include <common>\n#include <lights_fragment_end>\n#include <opaque_fragment>',
    };
    mat.onBeforeCompile(shader);
    const u = shader.uniforms;
    assert.equal(u.previous.value, 3);
    assert.equal(u.lobbyAxis.value, lobby.axis);
    assert.equal(u.lobbyOrigin.value, lobby.origin);
    assert.equal(u.lobbyGrain.value, grain);
    const version = mat.version;
    const key = mat.customProgramCacheKey();
    keys.add(key);
    if (!floor) {
      assert.equal(u.paneSky.value, sky);
      assert.equal(u.paneLayers, context.contact);
      assert.equal(u.paneCover.value, context.mask);
      assert.equal(u.lobbyNight.value, 0);
      assert.equal(
        shader.fragmentShader.includes('diffuseColor.a = mix'),
        name === 'huiDoorGlass',
      );
    }
    style.apply(mesh, true);
    if (!floor) assert.equal(u.lobbyNight.value, 1);
    style.apply(mesh, false);
    if (!floor) assert.equal(u.lobbyNight.value, 0);
    assert.equal(mat.version, version);
    assert.equal(mat.customProgramCacheKey(), key);
    mat.dispose();
  }
  assert.equal(keys.size, 3);
  for (const item of [geo, grain, sky, context.mask]) item.dispose();
});

test('电气学院两个门厅的整片门玻璃和原有两侧窗同步，楼上单独处理', async () => {
  const values = new Set();
  for (const key of ['base', 'chunk-n1-n3', 'campus-fitments']) {
    const raw = readFileSync('public/models/' + key + '.glb');
    const end = 20 + raw.readUInt32LE(12);
    const doc = JSON.parse(raw.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(doc, raw.subarray(end + 8));
    const entry = key === 'campus-fitments';
    const node = doc.nodes.find((n) =>
      entry
        ? n.extras?.GXU_Fitment === 'college/electric/glass'
        : n.name === 'chunk-n1-n3',
    );
    const seen = new Set();
    for (const prim of doc.meshes[node.mesh].primitives) {
      if (
        doc.materials[prim.material].name !==
        (entry ? 'campusReturnGlass' : 'glass')
      )
        continue;
      const mesh = decode(prim),
        p = mesh.getAttribute('position'),
        lamps = windowLights(mesh, new Matrix4()),
        coords = measureWindows(mesh);
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i),
          y = p.getY(i),
          z = p.getZ(i);
        const western = x < -335,
          dx = x - (western ? -361.4 : -314.35);
        if (
          Math.abs(dx) > 3.53 ||
          Math.abs(z - 824.75) > 0.173 ||
          y > 4.812 ||
          y < 1.907
        )
          continue;
        seen.add([western, entry ? 'door' : Math.sign(dx)].join('/'));
        assert.equal(coords.getZ(i), 0, key);
        assert(
          lamps[i] > 0.19 && lamps[i] < 0.37,
          key + ' ' + [x, y, z, lamps[i]],
        );
        values.add(lamps[i]);
      }
      mesh.dispose();
    }
    assert.equal(seen.size, entry ? 2 : 4, key);
  }
  assert.equal(values.size, 1);
});

test('轻工学院六扇烟色玻璃共用门厅照明，保留楼上独立实验室的明暗变化', async () => {
  const raw = readFileSync('public/models/chunk-n2-n4.glb');
  const end = 20 + raw.readUInt32LE(12);
  const doc = JSON.parse(raw.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, raw.subarray(end + 8));
  const node = doc.nodes.find((n) => n.name === 'chunk-n2-n4');
  const doors = new Set(),
    hall = new Set(),
    lab = new Set();
  for (const prim of doc.meshes[node.mesh].primitives) {
    if (doc.materials[prim.material].name !== 'foodSmoke') continue;
    const g = decode(prim),
      p = g.attributes.position;
    const lights = windowLights(g, new Matrix4()),
      panes = measureWindows(g);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i),
        y = p.getY(i),
        s = p.getZ(i);
      if (
        Math.abs(x + 572.15) < 0.097 &&
        Math.abs(s - 1105) < 4.41 &&
        y < 3.01
      ) {
        assert.equal(panes.getZ(i), 0);
        assert(lights[i] > 0.2 && lights[i] < 0.4);
        hall.add(lights[i]);
        doors.add(Math.floor((s - 1105 + 4.38) / 1.46));
      } else if (y > 4.5 && panes.getZ(i) > 0) lab.add(lights[i]);
    }
    g.dispose();
  }
  assert.equal(doors.size, 6);
  assert.equal(hall.size, 1);
  assert(lab.size > 3 && !lab.has([...hall][0]));
});

test('农林动中心报告厅的两扇南门保留原有金属分格，背后是同一个门厅', async () => {
  for (const lod of ['base', 'chunk-p0-p1']) {
    const buf = readFileSync('public/models/' + lod + '.glb');
    const end = 20 + buf.readUInt32LE(12);
    const gltf = JSON.parse(buf.toString('utf8', 20, end));
    const decode = await createPrimitiveDecoder(gltf, buf.subarray(end + 8));
    const zone = gltf.nodes.find((n) => n.name === 'chunk-p0-p1');
    const jambs = new Set(),
      brightness = new Set();
    for (const prim of gltf.meshes[zone.mesh].primitives) {
      if (gltf.materials[prim.material].name !== 'glass') continue;
      const mesh = decode(prim),
        p = mesh.attributes.position;
      const light = windowLights(mesh, new Matrix4());
      const attr = measureWindows(mesh);
      for (let i = 0; i < p.count; i++) {
        if (
          Math.abs(p.getX(i) - 159.70631) > 2.5 ||
          Math.abs(p.getZ(i) + 523.984) > 0.092 ||
          Math.abs(p.getY(i) - 1.705) > 1.12
        )
          continue;
        jambs.add(Math.round(10 * p.getX(i)));
        brightness.add(light[i]);
        assert.equal(attr.getZ(i), 0, lod);
        assert(light[i] > 0.2 && light[i] < 0.3, lod);
      }
      mesh.dispose();
    }
    assert.equal(jambs.size, 4, lod);
    assert.equal(brightness.size, 1, lod);
  }
});

test('育林楼的两个入口各有四扇门和四块上亮，去除教室百叶，保留楼上独立窗光', async () => {
  const raw = readFileSync('public/models/chunk-n1-n3.glb');
  const end = 20 + raw.readUInt32LE(12);
  const doc = JSON.parse(raw.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, raw.subarray(end + 8));
  const node = doc.nodes.find((n) => n.name === 'chunk-n1-n3');
  const prim = doc.meshes[node.mesh].primitives.find(
    (p) => doc.materials[p.material].name === 'yulinGreyGlass',
  );
  const mesh = decode(prim);
  const pos = mesh.getAttribute('position'),
    lights = windowLights(mesh, new Matrix4()),
    blinds = measureWindows(mesh);
  const doors = new Set(),
    upper = new Set(),
    shared = new Set();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i),
      y = pos.getY(i),
      z = pos.getZ(i);
    if (y > 8 && z > 805) upper.add(lights[i]);
    for (const [u, n] of [
      [-100.565, 805.317],
      [-61.171, 804.366],
    ]) {
      if (Math.abs(x - u) > 2.41 || Math.abs(n - z) > 0.07 || y > 6.1) continue;
      const panel = Math.floor((x - u + 2.375) / 1.1875);
      doors.add([u, panel, y > 5.58 ? 'fanlight' : 'door'].join('/'));
      assert.equal(blinds.getZ(i), 0);
      assert(lights[i] > 0.19 && lights[i] < 0.37);
      shared.add(lights[i]);
    }
  }
  assert.equal(doors.size, 16);
  assert.equal(shared.size, 1);
  assert(upper.size > 1);
  mesh.dispose();
});
