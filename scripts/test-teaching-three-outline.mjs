import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import * as THREE from 'three';
import {
  buildingSelectionEdges,
  THIRD_TEACHING,
} from '../lib/campus/teaching-three-outline.ts';
import {
  navigationFootprints,
  searchBuildings,
} from '../lib/campus/navigation.ts';
import { footprintGeometry } from '../lib/campus/scene-pointer.ts';
import { runtimeBuildings } from './runtime-data.mjs';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const read = (path) => readFile(new URL('../public/' + path, import.meta.url));
const json = async (name) => JSON.parse(await read('data/' + name + '.json'));
const buildings = runtimeBuildings(await json('buildings'));
const landmarks = await json('landmarks');
const b = searchBuildings(buildings, landmarks, '第三教学楼')[0];
const manifest = await json('models');
const zone = manifest.zones.find((z) => z.featureIds.includes(THIRD_TEACHING));

async function publishedSurfaces(asset, names = ['teaching23Roof']) {
  const raw = await read(asset.url);
  const end = 20 + raw.readUInt32LE(12);
  const doc = JSON.parse(raw.subarray(20, end));
  const node = doc.nodes.find((n) => n.name === zone.id);
  const surfaces = doc.meshes[node.mesh].primitives.filter((p) =>
    names.includes(doc.materials[p.material].name),
  );
  const decode = await createPrimitiveDecoder(doc, raw.subarray(end + 8));
  const chunk = new THREE.Group();
  chunk.name = zone.id;
  for (const primitive of surfaces) {
    const material = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    material.name = doc.materials[primitive.material].name;
    chunk.add(new THREE.Mesh(decode(primitive), material));
  }
  return chunk;
}

function roofAt(chunk, x, z) {
  const ray = new THREE.Raycaster(
    new THREE.Vector3(x, 100, z),
    new THREE.Vector3(0, -1, 0),
  );
  return ray.intersectObjects(chunk.children)[0]?.point.y ?? b.elevation;
}

function checkRims(edges, chunk) {
  const pos = edges.getAttribute('position');
  const west = roofAt(chunk, -114.65, 696.72),
    east = roofAt(chunk, -65, 695);
  assert.ok(Math.abs(east - west - 3.6) < 0.02);
  const rimLength = { west: 0, east: 0 };
  for (let i = 0; i < pos.count; i += 2) {
    const p = new THREE.Vector3().fromBufferAttribute(pos, i);
    const q = new THREE.Vector3().fromBufferAttribute(pos, i + 1);
    if (p.y !== q.y) {
      assert.equal(p.x, q.x);
      assert.equal(p.z, q.z);
      continue;
    }
    const dx = q.x - p.x,
      dz = q.z - p.z,
      length = Math.hypot(dx, dz);
    const nx = (-dz / length) * 0.08,
      nz = (dx / length) * 0.08;
    // A real edge separates different roof heights, or a roof from the outside.
    for (const fraction of [0.1, 0.5, 0.9]) {
      const x = p.x + dx * fraction,
        z = p.z + dz * fraction;
      const a = roofAt(chunk, x + nx, z + nz),
        c = roofAt(chunk, x - nx, z - nz);
      assert.ok(Math.abs(a - c) > 0.1, 'interior seam at ' + [x, p.y, z]);
      assert.ok(
        Math.min(Math.abs(p.y - a), Math.abs(p.y - c)) < 0.02,
        'floating edge at ' + [x, p.y, z],
      );
    }
    if (Math.abs(p.y - west) < 0.02) rimLength.west += length;
    if (Math.abs(p.y - east) < 0.02) rimLength.east += length;
  }
  // Full outer and step returns, independently measured from the modelling layout.
  assert.ok(Math.abs(rimLength.west - 69.86) < 0.1, String(rimLength.west));
  assert.ok(Math.abs(rimLength.east - 184.73) < 0.1, String(rimLength.east));
}

test('三教近远模型均为东段七层、西翼六层，东梯六处转向平台上方另设雨篷', async () => {
  assert.equal(b.levels, 7);
  assert.equal(b.height, 25.2);
  for (const asset of [manifest.base, zone]) {
    const roof = await publishedSurfaces(asset);
    assert.ok(Math.abs(roofAt(roof, -65, 695) - b.elevation - 25.2) < 0.02);
    assert.ok(
      Math.abs(roofAt(roof, -114.65, 696.72) - b.elevation - 21.6) < 0.02,
    );
    const stairs = await publishedSurfaces(asset, [
      'teaching23Ivory',
      'teaching23Ceramic-ivory',
    ]);
    const ray = new THREE.Raycaster(
      new THREE.Vector3(-32.58, 60, 693.08),
      new THREE.Vector3(0, -1, 0),
    );
    const tops = ray
      .intersectObjects(stairs.children)
      .filter((hit) => hit.face.normal.y > 0.99)
      .map((hit) => hit.point.y - b.elevation)
      .sort((a, b) => a - b)
      .filter((v, i, h) => !i || v - h[i - 1] > 0.01);
    assert.equal(tops.length, 7, asset.url + ' ' + tops.join(', '));
    for (let i = 0; i < 6; i++) {
      assert.ok(Math.abs(tops[i] - (1.98 + 3.6 * i)) < 0.02);
    }
    assert.ok(Math.abs(tops[6] - 25.2) < 0.02);
  }
});

test('搜索三教的轮廓逐边贴合近远实模，换起点或绕向仍相同', async () => {
  assert.equal(b.id, THIRD_TEACHING);
  const picks = navigationFootprints(buildings, landmarks);
  const third = picks.filter((place) => place.id === b.id);
  assert.equal(third.length, 1);
  assert.equal(third[0].landmark, b.id);
  assert.deepEqual(third[0].polygons, b.polygons);
  assert.ok(picks.some((place) => place.landmark === 'teaching-two'));
  const base = await publishedSurfaces(manifest.base),
    near = await publishedSurfaces(zone);
  const edges = buildingSelectionEdges(b, base, manifest.zones);
  checkRims(edges, base);
  checkRims(edges, near);
  const ring = b.polygons[0][0].slice(0, -1).reverse();
  const reordered = [...ring.slice(3), ...ring.slice(0, 3), ring[3]];
  const same = buildingSelectionEdges(
    { ...b, polygons: [[reordered]] },
    base,
    manifest.zones,
  );
  assert.deepEqual(
    same.attributes.position.array,
    edges.attributes.position.array,
  );

  // Refresh only the published mesh, retaining the same OSM and scalar Building data.
  for (const mesh of base.children) mesh.geometry.translate(0, 1, 0);
  const moved = buildingSelectionEdges(b, base, manifest.zones);
  assert.throws(() => checkRims(edges, base), /floating edge/);
  checkRims(moved, base);
});

test('首载前等待三教屋面，旧清单、无专用屋面及其他建筑沿用已有足迹', async () => {
  assert.equal(buildingSelectionEdges(b, null, manifest.zones), null);
  const base = await publishedSurfaces(manifest.base);
  const empty = new THREE.Group();
  empty.name = zone.id;
  for (const [building, root, zones] of [
    [b, base, []],
    [b, empty, manifest.zones],
    [buildings.find((p) => p.name === '电气工程学院'), base, manifest.zones],
  ]) {
    const original = new THREE.EdgesGeometry(footprintGeometry(building), 30);
    original.translate(0, building.elevation, 0);
    assert.deepEqual(
      buildingSelectionEdges(building, root, zones).attributes.position.array,
      original.attributes.position.array,
    );
  }
});
