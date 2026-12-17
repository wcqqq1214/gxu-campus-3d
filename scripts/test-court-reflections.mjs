import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { createNightStyle } from '../lib/campus/night.ts';
import { courtReflections } from '../lib/campus/court-reflections.ts';
import positions from '../data/campus-reflections.json' with { type: 'json' };

function rig(t) {
  const events = [];
  let redraws = 0;
  t.mock.method(
    THREE.TextureLoader.prototype,
    'load',
    (url, finish, _, fail) => {
      const map = new THREE.Texture();
      const dispose = t.mock.method(map, 'dispose');
      events.push({ url, map, finish: () => finish(map), fail, dispose });
      return map;
    },
  );
  const reflections = courtReflections(() => redraws++);
  const load = (on, ...names) =>
    reflections.setActive(
      on,
      new Map(names.map((n) => ['landmark-' + n, { visible: true }])),
    );
  return { reflections, load, events, redraws: () => redraws };
}

test('地标远近景合批后仍共用一张校园全景，按窗面位置投影，不同楼之间不闪烁', (t) => {
  const { reflections, events, load, redraws } = rig(t);
  const style = createNightStyle(
    new THREE.Texture(),
    {
      mask: new THREE.Texture(),
      bounds: new THREE.Vector4(),
      contact: { value: new THREE.Vector2(1, 1) },
    },
    undefined,
    reflections,
  );
  const meshes = Array.from({ length: 2 }, () => {
    const mat = new THREE.MeshStandardMaterial();
    mat.name = 'glass';
    return new THREE.Mesh(new THREE.PlaneGeometry(), mat);
  });
  const programs = meshes.map((mesh) => {
    style.apply(mesh, false);
    style.apply(mesh, true);
    style.apply(mesh, false);
    const shader = { ...THREE.ShaderLib.standard, uniforms: {} };
    mesh.material.onBeforeCompile(shader);
    for (const [x, n, z] of Object.values(positions)) {
      assert.ok(
        shader.fragmentShader.includes(
          [x, z, -n].map((p) => p.toFixed(3)).join(','),
        ),
      );
    }
    assert.equal(shader.uniforms.courtReady.value, 0);
    return shader.uniforms;
  });
  load(false, 'library');
  load(true, 'time-gate');
  reflections.setActive(
    true,
    new Map([['landmark-stadium', { visible: false }]]),
  );
  assert.equal(events.length, 0);
  assert.equal(reflections.ready(), true);
  load(true, 'stadium');
  assert.equal(reflections.ready(), false);
  load(true, 'teaching-six');
  load(false, 'library');
  assert.equal(reflections.ready(), true);
  const [atlas] = events;
  assert.match(atlas.url, /campus-glass\.webp$/);
  atlas.finish();
  assert.equal(redraws(), 1);
  assert.equal(atlas.map.wrapS, THREE.RepeatWrapping);
  assert.equal(atlas.map.colorSpace, THREE.SRGBColorSpace);
  for (const id of [
    'library',
    'teaching-six',
    'stadium',
    'student-center',
    'huicui',
    'huixue',
  ]) {
    for (const p of programs) assert.equal(p.courtReady.value, 0);
    load(true, id);
    assert.equal(reflections.ready(), true);
    for (const p of programs) {
      assert.equal(p.courtReady.value, 1);
      assert.equal(p.courtStrip.value, atlas.map);
    }
    load(true);
  }
  reflections.dispose();
  assert.equal(events.length, 1);
  assert.equal(atlas.dispose.mock.callCount(), 1);
  for (const p of programs) assert.equal(p.courtStrip.value, null);
});

test('反光纹理丢失时保留基础窗面，允许继续拍摄', (t) => {
  const { load, reflections, events, redraws } = rig(t);
  load(true, 'student-center');
  events[0].fail();
  load(true, 'library');
  assert.equal(reflections.ready(), true);
  assert.equal(redraws(), 1);
  assert.equal(events.length, 1);
  assert.equal(reflections.program.uniforms.courtReady.value, 0);
  reflections.dispose();
});

test('延迟到达的图集不会重启已释放的场景', (t) => {
  const { load, reflections, events, redraws } = rig(t);
  load(true, 'stadium');
  reflections.dispose();
  events[0].finish();
  assert.equal(events[0].dispose.mock.callCount(), 1);
  assert.equal(redraws(), 0);
  assert.equal(reflections.program.uniforms.courtStrip.value, null);
});
