import assert from 'node:assert/strict';
import test from 'node:test';
import { Mesh, MeshStandardMaterial, PlaneGeometry } from 'three';
import { createNightStyle } from '../lib/campus/night.ts';
import { studyAtlas, studyMaterials } from '../lib/campus/study-rooms.ts';
import { studyWindows } from '../lib/campus/study-windows.ts';

test('图书馆和六教按房间成组亮灯，南北立面的灯位与各自的窗洞对齐', () => {
  const { pixels, width, height, metres, fronts } = studyAtlas();
  const sample = (strip, x, z) => {
    const col = Math.floor(width * (0.5 + x / metres[0]));
    const row = Math.floor((height * (strip[5] + z)) / metres[1]);
    const start = (row * width + col) * 4;
    return Array.from(pixels.slice(start, start + 3));
  };
  const [lib, vi] = fronts;
  const [south, north] = vi.strips;
  const dark = [5, 9, 14];
  for (const strip of [...lib.strips, ...vi.strips]) {
    assert.deepEqual(sample(strip, 0, 0), dark);
    assert.ok(strip[2] < metres[0] / 2 && strip[5] + strip[4] < metres[1]);
  }
  for (const x of [-2.31, 0, 2.31]) {
    const [r, , b] = sample(south, -25.65 + x, 10.5);
    assert.ok(r > b && r > 85);
    assert.deepEqual(sample(south, -17.1 + x, 10.5), dark);
    assert.deepEqual(sample(north, -8.55 + x, 10.5), dark);
    assert.notDeepEqual(sample(north, -8.55 + x, 14.15), dark);
  }
  const blue = sample(south, -25.65, 14.15);
  assert.ok(blue[2] > blue[0]);
  assert.deepEqual(sample(south, -25.65, 12.73), dark);
  const curtain = lib.strips[0];
  assert.deepEqual(sample(curtain, -9.62, 12), dark);
  assert.notDeepEqual(sample(curtain, -5, 12), dark);
  assert.notDeepEqual(sample(curtain, -9.62, 21), dark);
  assert.deepEqual(sample(curtain, -5, 21), dark);
  assert.notDeepEqual(sample(lib.strips[1], -5, 21), sample(curtain, -5, 21));
});

test('昼间不创建窗灯图，六教与图书馆夜间共享一张，其他专用窗材质不采样', () => {
  const study = studyWindows();
  const style = createNightStyle(undefined, { study });
  let resource, daylight;
  for (const name of ['tenGlass', ...studyMaterials]) {
    const mat = new MeshStandardMaterial({ name });
    const mesh = new Mesh(new PlaneGeometry(2, 2), mat);
    style.apply(mesh, false);
    const shader = {
      uniforms: {},
      vertexShader: '#include <begin_vertex>',
      fragmentShader:
        '#include <color_fragment>\n#include <emissivemap_fragment>',
    };
    mat.onBeforeCompile(shader);
    const version = mat.version;
    if (name !== 'tenGlass') {
      daylight ??= study.sampler.value;
      assert.equal(shader.uniforms.studyRooms.value, daylight);
      assert.equal(daylight.image.width, 512);
    }
    style.apply(mesh, true);
    if (name === 'tenGlass') {
      assert.equal(shader.uniforms.studyRooms, undefined);
      assert.equal(study.sampler.value, null);
    } else {
      resource ??= study.sampler.value;
      assert.ok(resource.isDataTexture && resource.generateMipmaps);
      assert.equal(shader.uniforms.studyRooms.value, resource);
      assert.equal(shader.uniforms.uNightWindows.value, 1);
      assert.equal(resource.image.width, 1024);
      assert.match(shader.fragmentShader, /textureLod\(studyRooms,/);
      assert.match(shader.fragmentShader, /studySample\*studySample/);
    }
    style.apply(mesh, false);
    assert.equal(shader.uniforms.uNightWindows.value, 0);
    assert.equal(mat.version, version);
    mat.dispose();
    mesh.geometry.dispose();
  }
  let released = 0;
  resource.addEventListener('dispose', () => released++);
  daylight.addEventListener('dispose', () => released++);
  study.dispose();
  assert.equal(study.sampler.value, null);
  assert.equal(released, 2);
});

test('限于图书馆的发光字保持金色，日间恢复深色字', () => {
  const style = createNightStyle();
  const mat = new MeshStandardMaterial({ name: 'libraryInk' });
  const label = new Mesh(new PlaneGeometry(1, 1), mat);
  style.apply(label, true);
  const shader = {
    vertexShader: '#include <worldpos_vertex>',
    fragmentShader: '#include <emissivemap_fragment>',
  };
  mat.onBeforeCompile(shader);
  assert.equal(mat.emissive.getHex(), 0xffd484);
  assert.equal(mat.emissiveIntensity, 2.21);
  assert.match(shader.fragmentShader, /length\(libraryLetter\)/);
  assert.doesNotMatch(
    shader.fragmentShader,
    /totalEmissiveRadiance \*= diffuseColor/,
  );
  style.apply(label, false);
  assert.equal(mat.emissiveIntensity, 0);
  label.geometry.dispose();
  mat.dispose();
});
