import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { createNightStyle } from '../lib/campus/night.ts';
import { plazaReflection } from '../lib/campus/time-reflection.ts';
import { createPalette } from '../lib/campus/palette.ts';
import { disposeObject } from '../lib/campus/resources.ts';
import { createModelPipeline } from '../lib/campus/scene-models.ts';

// Run the real model pipeline without a WebGL context. Only transport, the
// decoder and task scheduling are replaced; each styling slice is observable.
function makeLoader({ root, initialPreset, onYield }) {
  const scene = new THREE.Scene();
  const lifecycle = new AbortController();
  let preset = initialPreset,
    yields = 0;
  const models = createModelPipeline({
    loader: { parseAsync: async () => ({ scene: root }) },
    palette: createPalette([]),
    contextStyle: { apply() {} },
    nightStyle: createNightStyle(),
    landmarks: [],
    preset: () => preset,
    lifetime: lifecycle.signal,
    onProgress() {},
    schedule: (resume) =>
      setTimeout(() => {
        onYield(++yields, {
          // Like the scene, a preset change restyles only attached models.
          setPreset(value) {
            preset = value;
            models.applyLighting(scene);
          },
          abort: () => lifecycle.abort(),
        });
        resume();
      }, 0),
  });
  const download = {
    base: Promise.resolve(new ArrayBuffer(0)),
    onProgress: () => () => {},
  };
  return async (key) => {
    const gltf = await models.load(
      { url: 'fixture.glb', bytes: 1 },
      key,
      undefined,
      download,
    );
    scene.add(gltf.scene);
    return { preset, yields };
  };
}
test('汇学堂匾额的补光不改变同场景共用的白色墙面', async () => {
  const root = new THREE.Group();
  const hall = new THREE.Group();
  hall.name = 'landmark-huixue';
  const white = new THREE.MeshStandardMaterial({ name: 'white' });
  const label = new THREE.Mesh(new THREE.BoxGeometry(), white);
  const wall = new THREE.Mesh(new THREE.BoxGeometry(), white);
  root.add(hall, wall);
  hall.add(label);
  try {
    const run = makeLoader({ root, initialPreset: 'night', onYield: () => {} });
    await run('base');
    assert.notEqual(label.material, wall.material);
    assert.equal(label.material.emissiveIntensity, 0.38);
    assert.equal(wall.material.emissive.getHex(), 0);
    const shader = {
      vertexShader: '#include <begin_vertex>',
      fragmentShader: '#include <emissivemap_fragment>',
    };
    label.material.onBeforeCompile(shader);
    assert(shader.vertexShader.includes('hallLabel'));
    assert(
      shader.fragmentShader.includes('totalEmissiveRadiance *= hallLabel'),
    );
    createNightStyle().apply(label, false);
    assert.equal(label.material.emissiveIntensity, 0);
  } finally {
    disposeObject(root);
  }
});

function model() {
  const root = new THREE.Group();
  const materials = {};
  for (const name of [
    'glass',
    'grass',
    'path',
    'lampGlass',
    'timeLight',
    'timeSilver',
  ]) {
    const material = new THREE.MeshStandardMaterial({ name });
    materials[name] = material;
    root.add(new THREE.Mesh(new THREE.BoxGeometry(), material));
  }
  return { root, materials };
}

for (const key of ['base', 'landmark-test'])
  for (const initialPreset of ['day', 'night'])
    for (const switchAt of [1, 2, 3])
      test(`${key}: ${initialPreset} switches during loading slice ${switchAt}`, async () => {
        const { root, materials } = model();
        const target = initialPreset === 'day' ? 'night' : 'day';
        const night = target === 'night';
        try {
          const run = makeLoader({
            root,
            initialPreset,
            onYield(index, controls) {
              if (index === switchAt) controls.setPreset(target);
            },
          });
          assert.equal((await run(key)).preset, target);
          assert.equal(materials.glass.emissiveIntensity, night ? 1.5 : 0);
          assert.equal(materials.glass.userData.nightWindows, night);
          if (night)
            assert.ok(root.children[0].geometry.hasAttribute('windowLight'));
          assert.equal(materials.lampGlass.emissiveIntensity, night ? 3.5 : 0);
          assert.equal(materials.timeLight.emissiveIntensity, night ? 1.8 : 0);
          assert.equal(
            materials.timeSilver.emissiveIntensity,
            night ? 0.16 : 0,
          );
          assert.equal(materials.grass.color.r, 1.02 * (night ? 0.6 : 1));
          assert.equal(materials.path.color.r, 1.13 * (night ? 0.6 : 1));
        } finally {
          disposeObject(root);
        }
      });

test('cancellation during the last slice still disposes the unpublished model', async () => {
  const { root } = model();
  let released = 0;
  root.children.forEach((mesh) =>
    mesh.geometry.addEventListener('dispose', () => released++),
  );
  const run = makeLoader({
    root,
    initialPreset: 'day',
    onYield(index, controls) {
      if (index === 3) {
        controls.setPreset('night');
        controls.abort();
      }
    },
  });
  await assert.rejects(run('landmark-test'), { name: 'AbortError' });
  assert.equal(root.parent, null);
  assert.equal(released, root.children.length);
});

test('时光广场保留独立的石材分缝，普通人行路继续共用材质', async () => {
  const root = new THREE.Group();
  function sheet(key, name) {
    const tile = new THREE.MeshStandardMaterial({ vertexColors: true });
    tile.name = name;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(), tile);
    Object.assign(mesh.userData, {
      GXU_Fitment: 'grounds/' + key,
      layer: 'roads',
    });
    root.add(mesh);
    return mesh;
  }
  const ring = sheet('time-ring', 'campusPavement');
  const axis = sheet('time-axis', 'timePlazaGranite');
  const wells = sheet('time-wells', 'campusPavement');
  const load = makeLoader({ root, initialPreset: 'day', onYield() {} });
  await load('campus-fitments');
  assert.equal(ring.material, wells.material);
  assert.equal(axis.material.name, 'timePlazaGranite');
  assert.equal(ring.material.name, 'path');
  disposeObject(root);
});

test('图书馆北广场的石材在加载中切换昼夜仍与普通人行道分开', async () => {
  for (const preset of ['night', 'day']) {
    const root = new THREE.Group();
    for (const name of ['campusPavement', 'libraryApproach']) {
      const mesh = new THREE.Mesh(
        new THREE.PlaneGeometry(),
        new THREE.MeshStandardMaterial({ name, vertexColors: true }),
      );
      Object.assign(mesh.userData, {
        GXU_Fitment:
          name === 'libraryApproach'
            ? 'college/library-court'
            : 'college/library-sidewalk',
        layer: 'roads',
      });
      root.add(mesh);
    }
    const load = makeLoader({
      root,
      initialPreset: preset === 'day' ? 'night' : 'day',
      onYield(_, c) {
        c.setPreset(preset);
      },
    });
    const result = await load('campus-fitments');
    assert.equal(result.preset, preset);
    assert.deepEqual(
      root.children.map((o) => o.material.name),
      ['path', 'libraryApproach'],
    );
    disposeObject(root);
  }
});

test('时光之门的远近景共用一张校园倒影，切换光影及卸载时不重载', (t) => {
  let wakeups = 0,
    finish;
  const probe = plazaReflection(() => wakeups++);
  const texture = new THREE.Texture();
  const release = t.mock.method(texture, 'dispose');
  const requests = t.mock.method(
    THREE.TextureLoader.prototype,
    'load',
    (_, ready) => {
      finish = ready;
      return texture;
    },
  );
  const style = createNightStyle(undefined, undefined, probe);
  const meshes = ['timeSilver', 'timeSilver'].map((name) => {
    const m = new THREE.MeshStandardMaterial();
    m.name = name;
    return new THREE.Mesh(new THREE.PlaneGeometry(), m);
  });
  const uniforms = meshes.map((o) => {
    style.apply(o, false);
    style.apply(o, true);
    const shader = {
      uniforms: {},
      fragmentShader: THREE.ShaderLib.standard.fragmentShader,
    };
    o.material.onBeforeCompile(shader);
    assert.equal(shader.uniforms.plazaReady.value, 0);
    return shader.uniforms;
  });
  assert.equal(requests.mock.callCount(), 1);
  probe.setPreset('night');
  finish(texture);
  assert.equal(wakeups, 1);
  for (const [name, value] of Object.entries({
    night: 0.125,
    evening: 0.375,
    day: 0.625,
    morning: 0.875,
  })) {
    probe.setPreset(name);
    for (const row of uniforms) {
      assert.equal(row.plazaReady.value, 1);
      assert.equal(row.plazaAtlas.value, texture);
      assert.equal(row.plazaRow.value, value);
    }
  }
  probe.dispose();
  assert.equal(release.mock.callCount(), 1);
  assert.equal(uniforms[0].plazaAtlas.value, null);
  for (const o of meshes) disposeObject(o);
});

test('六教的修补砖保留米制贴图，不继承相邻道路的顶点色', async () => {
  const root = new THREE.Group();
  const tile = new THREE.MeshStandardMaterial({ map: new THREE.Texture() });
  tile.name = 'sixthTilepale';
  const path = new THREE.MeshStandardMaterial({ vertexColors: true });
  path.name = 'campusPavement';
  for (const order of [
    [path, tile],
    [tile, path],
  ]) {
    const meshes = order.map((m) => {
      const o = new THREE.Mesh(new THREE.BoxGeometry(), m);
      Object.assign(o.userData, {
        GXU_Fitment: m === tile ? 'college/six-infill' : 'college/six-north',
        layer: 'roads',
      });
      root.add(o);
      return o;
    });
    const load = makeLoader({ root, initialPreset: 'day', onYield() {} });
    await load('campus-fitments');
    assert.equal(meshes[order.indexOf(tile)].material, tile);
    const stone = meshes[order.indexOf(path)].material;
    assert.equal(stone.name, 'path');
    assert.equal(stone.vertexColors, true);
    assert.equal(stone.map, null);
    disposeObject(root);
    root.clear();
  }
  path.dispose();
});

test('北广场的单通道轮影保留石材名称并随场景释放', async () => {
  const root = new THREE.Group();
  const slab = new THREE.Mesh(
    new THREE.BoxGeometry(115, 0.2, 42),
    new THREE.MeshStandardMaterial({ vertexColors: true }),
  );
  slab.material.name = 'labCourtGranite';
  Object.assign(slab.userData, {
    GXU_Fitment: 'college/lab-square',
    layer: 'roads',
    GXU_Parking: JSON.stringify({
      cycles: [
        [1, 2, 0, 0, 0, 1],
        [-2, -9, 0, 1.65, 0, 3],
      ],
    }),
  });
  const original = slab.material;
  root.add(slab);
  const load = makeLoader({ root, initialPreset: 'night', onYield() {} });
  await load('campus-fitments');
  const { map } = slab.material;
  assert.equal(slab.material.name, 'labCourtGranite');
  assert.equal(original.map, null);
  assert.equal(map.format, THREE.RedFormat);
  assert.equal(map.image.data.length, map.image.width * map.image.height);
  assert.ok(map.image.width < 300 && map.image.height < 560);
  const shader = {
    uniforms: {},
    vertexShader: THREE.ShaderLib.standard.vertexShader,
    fragmentShader: THREE.ShaderLib.standard.fragmentShader,
  };
  slab.material.onBeforeCompile(shader);
  assert(!shader.fragmentShader.includes('#include <map_fragment>'));
  assert.match(shader.fragmentShader, /texture2D\(map,\s*vMapUv\)\.r/);
  assert.match(shader.fragmentShader, /1\.-vMapUv/);
  let released = 0;
  map.addEventListener('dispose', () => released++);
  disposeObject(root);
  assert.equal(released, 1);
  original.dispose();
});

test('综合实验楼的门灯只作用于穿堂内墙，切换日景复原', async () => {
  const root = new THREE.Group();
  const wall = new THREE.MeshStandardMaterial();
  wall.name = 'laboratory_shell';
  root.add(new THREE.Mesh(new THREE.BoxGeometry(), wall));
  const load = makeLoader({ root, initialPreset: 'night', onYield() {} });
  await load('landmark-laboratory');
  const shader = {
    uniforms: {},
    vertexShader: THREE.ShaderLib.standard.vertexShader,
    fragmentShader: THREE.ShaderLib.standard.fragmentShader,
  };
  wall.onBeforeCompile(shader);
  assert.match(shader.fragmentShader, /totalEmissiveRadiance\s*\*=\s*glow/);
  assert.ok(wall.emissiveIntensity > 0 && wall.emissiveIntensity < 0.2);
  createNightStyle().apply(root.children[0], false);
  assert.equal(wall.emissiveIntensity, 0);
  disposeObject(root);
});
