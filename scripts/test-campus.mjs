import {
  searchLandmarks,
  navigableBuildings,
  navigationFootprints,
} from '../lib/campus/navigation.ts';
import {
  landmarkDirection,
  landmarkBox,
  entranceBox,
} from '../lib/campus/camera.ts';
import { ShapeUtils, Vector2, Vector3 } from 'three';
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import {
  project,
  unproject,
  isTap,
  nextTourIndex,
} from '../lib/campus/math.ts';
const json = async (name) =>
  JSON.parse(
    await readFile(
      new URL(`../public/data/${name}.json`, import.meta.url),
      'utf8',
    ),
  );
const buildings = await json('buildings'),
  landmarks = await json('landmarks'),
  manifest = await json('models');
const geo = JSON.parse(
  await readFile(
    new URL('../public/data/geography.geojson', import.meta.url),
    'utf8',
  ),
);
function glbJson(buffer) {
  assert.equal(buffer.toString('ascii', 0, 4), 'glTF');
  assert.equal(buffer.readUInt32LE(4), 2);
  assert.equal(buffer.readUInt32LE(8), buffer.length);
  return JSON.parse(buffer.toString('utf8', 20, 20 + buffer.readUInt32LE(12)));
}
test('米制坐标往返与南北方向', () => {
  for (const p of [
    [108.28453, 22.83677],
    [108.297, 22.859],
    [108.279, 22.849],
  ]) {
    const q = unproject(...project(...p));
    assert.ok(Math.abs(q[0] - p[0]) < 1e-10 && Math.abs(q[1] - p[1]) < 1e-10);
  }
  assert.ok(project(108.2882, 22.84715 + 0.001)[1] > 111);
  assert.ok(Math.abs(project(108.2892, 22.84715)[0] - 102.6) < 0.5);
});
test('拖拽、长按和双指不触发点选', () => {
  const p = { x: 100, y: 200, time: 0 };
  assert.ok(isTap(p, { x: 102, y: 203, time: 200 }, 4));
  assert.ok(!isTap(p, { ...p, time: 200 }, 70));
  assert.ok(!isTap(p, { ...p, time: 700 }, 0));
  assert.ok(!isTap(p, { ...p, time: 200 }, 999));
  assert.equal(nextTourIndex(9, 10), 0);
  assert.equal(nextTourIndex(0, 0), 0);
});
test('关系去重、要素 ID 与目录互相对应', async () => {
  const ids = buildings.map((b) => b.id);
  assert.equal(new Set(ids).size, ids.length);
  const raw = JSON.parse(
    gunzipSync(
      await readFile(
        new URL('../data/snapshots/osm-2026-09-09.json.gz', import.meta.url),
      ),
    ),
  );
  for (const e of raw.elements.filter(
    (e) => e.type === 'relation' && ids.includes(`relation/${e.id}`),
  )) {
    for (const member of e.members.filter((m) => m.type === 'way'))
      assert.ok(
        !ids.includes(`way/${member.ref}`),
        `重复关系成员 ${member.ref}`,
      );
  }
  const sources = (await json('sources')).sources;
  for (const b of buildings) {
    const f = geo.features.find((f) => f.id === b.id);
    assert.ok(f);
    assert.equal(f.properties.osmEditedAt, b.osmEditedAt);
    assert.ok(b.height > 0 && Number.isFinite(b.elevation));
    let sourceId;
    if (b.geometrySource === 'university-site-plan') {
      sourceId = 'infillPlan';
    } else if (b.geometrySource === 'ortho-located-typology') {
      sourceId = 'oldHighLayout';
    } else if (b.geometrySource === 'university-design-and-construction-photos') {
      sourceId = 'eastGraduateTopping';
    } else if (b.geometrySource === 'manual-imagery-trace') {
      sourceId = b.id.startsWith('north-campus/')
        ? 'northCampusImagery2024'
        : 'studentDormImagery';
    } else {
      assert.match(b.id, /^(way|relation)\/\d+$/);
      assert.equal(b.sourceUrl, `https://www.openstreetmap.org/${b.id}`);
      continue;
    }
    assert.equal(b.osmEditedAt, null);
    assert.ok(b.sourceRefs.includes(sourceId), b.id);
    assert.equal(
      b.sourceUrl,
      sources.find((source) => source.id === sourceId).url,
    );
  }
});
test('庭院内环、三角面与真实轮廓保留', () => {
  let holes = 0;
  for (const b of buildings) {
    b.polygons.forEach((poly, i) => {
      holes += poly.length - 1;
      const vertices = poly.reduce((n, r) => n + r.length - 1, 0);
      for (const ring of poly) assert.deepEqual(ring[0], ring.at(-1));
      assert.equal(b.roofTriangles[i].length % 3, 0);
      assert.ok(
        b.roofTriangles[i].every(
          (v) => Number.isInteger(v) && v >= 0 && v < vertices,
        ),
      );
    });
  }
  assert.ok(holes >= 15, `内院数量异常 ${holes}`);
  assert.ok(
    buildings
      .find((b) => b.landmark === 'teaching-six')
      .polygons.some((p) => p.length > 1),
  );
});
test('地标定位与校园南北关系', () => {
  assert.ok(
    landmarks.find((l) => l.id === 'south-gate').center[1] <
      landmarks.find((l) => l.id === 'laboratory').center[1],
  );
  assert.ok(
    landmarks.find((l) => l.id === 'library').center[0] >
      landmarks.find((l) => l.id === 'stadium').center[0],
  );
  for (const l of landmarks) {
    assert.ok(l.sourceUrl.startsWith('https://'));
    assert.ok(l.reference);
    if (l.osmId && !['gate', 'bridge', 'sculpture'].includes(l.placeKind))
      assert.equal(buildings.find((b) => b.id === l.osmId)?.landmark, l.id);
  }
});
test('现南门绑定真实门楼且不重复导出，汇学堂从东侧进入', async () => {
  const gate = landmarks.find((l) => l.id === 'south-gate');
  const mapped = buildings.find((b) => b.id === gate.osmId);
  assert.equal(mapped.tags.man_made, 'ceremonial_gate');
  assert.deepEqual(gate.bounds, mapped.bounds);
  assert.deepEqual(gate.center, mapped.center);
  assert.equal(mapped.landmark, gate.id);
  assert.equal(gate.reference, 'gate2026');
  assert.ok(gate.additionalReferences.includes('gate2024'));
  assert.ok(!manifest.zones.some((z) => z.featureIds.includes(gate.osmId)));
  const base = glbJson(
    await readFile(new URL('../public/models/base.glb', import.meta.url)),
  );
  assert.equal(
    base.nodes.filter((n) => n.extras?.landmark === gate.id).length,
    1,
  );
  for (const gltf of [
    base,
    glbJson(
      await readFile(
        new URL('../public/models/south-gate.glb', import.meta.url),
      ),
    ),
  ]) {
    const node = gltf.nodes.find((n) => n.extras?.landmark === gate.id);
    // The editable landmark also contains the photo-based approach paving.
    // Check the gate architecture itself against its mapped building footprint.
    const architecture = new Set([
      'gateStone',
      'gateTrim',
      'gateRecess',
      'gateJoint',
      'gateRed',
    ]);
    const positions = gltf.meshes[node.mesh].primitives
      .filter((p) => architecture.has(gltf.materials[p.material].name))
      .map((p) => gltf.accessors[p.attributes.POSITION]);
    assert.ok(positions.length > 0, '南门建筑主体材质不能缺失');
    const minX = Math.min(...positions.map((p) => p.min[0]));
    const maxX = Math.max(...positions.map((p) => p.max[0]));
    assert.ok(
      Math.abs(minX - gate.bounds[0]) < 0.2 &&
        Math.abs(maxX - gate.bounds[2]) < 0.2,
      '基础与近景南门建筑主体均须保持真实轮廓宽度',
    );
  }
  const hui = landmarks.find((l) => l.id === 'huixue');
  assert.equal(hui.frontBearing, 90);
  assert.ok(hui.cameraOffset[0] > Math.abs(hui.cameraOffset[2]));
});
test('GLB 资源、压缩、自包含纹理和分区映射', async () => {
  for (const a of [
    manifest.base,
    manifest.trees,
    manifest.treesNear,
    ...manifest.zones,
    ...manifest.landmarks,
    ...manifest.infrastructure,
    ...manifest.sports,
  ]) {
    const bytes = await readFile(
      new URL(`../public/${a.url}`, import.meta.url),
    );
    assert.equal(bytes.length, a.bytes);
    assert.equal(createHash('sha256').update(bytes).digest('hex'), a.sha256);
    const d = glbJson(bytes);
    assert.ok(d.extensionsRequired.includes('KHR_draco_mesh_compression'));
    assert.ok(d.nodes?.length);
    for (const image of d.images ?? [])
      assert.ok(image.bufferView !== undefined, '纹理必须嵌入 GLB');
    if (a.id && manifest.landmarks.includes(a))
      assert.ok(d.nodes.some((n) => n.extras?.landmark === a.id));
  }
  const assigned = manifest.zones.flatMap((z) => z.featureIds);
  assert.equal(new Set(assigned).size, assigned.length);
  assert.deepEqual(
    new Set(assigned),
    new Set(
      buildings.filter((b) => b.insideCampus && !b.landmark).map((b) => b.id),
    ),
  );
});
const modelBudget = JSON.parse(
  await readFile(
    new URL('../data/initial-model-budget.json', import.meta.url),
    'utf8',
  ),
);
test('首屏模型与嵌入纹理符合配置的体积预算', (t) => {
  const total = manifest.base.bytes + manifest.trees.bytes;
  if (total > modelBudget.targetBytes)
    t.diagnostic(
      `WARNING: ${total} bytes exceeds target ${modelBudget.targetBytes}`,
    );
  assert.ok(
    total <= modelBudget.hardLimitBytes,
    `${total} bytes exceeds hard limit ${modelBudget.hardLimitBytes}`,
  );
});
test('基础模型逐节点压缩几何预算，阻止远景节点继续膨胀', async () => {
  const doc = glbJson(
    await readFile(new URL('../public/models/base.glb', import.meta.url)),
  );
  // These are containment limits for the existing assets, not completed LOD
  // targets. Lower the exceptions together with reviewed Blender exports.
  const exceptions = {
    'chunk-p1-n2': 400_000,
    'landmark-new-east-gate': 275_000,
    'landmark-library': 275_000,
  };
  for (const node of doc.nodes) {
    if (node.mesh === undefined) continue;
    const views = new Set(
      doc.meshes[node.mesh].primitives.map(
        (p) => p.extensions.KHR_draco_mesh_compression.bufferView,
      ),
    );
    const bytes = [...views].reduce(
      (sum, i) => sum + doc.bufferViews[i].byteLength,
      0,
    );
    const limit =
      exceptions[node.name] ??
      modelBudget.baseLayerLimitBytes[node.extras?.layer] ??
      300_000;
    assert.ok(bytes <= limit, `${node.name}: ${bytes} bytes exceeds ${limit}`);
  }
});
test('来源日期字段和高程原始值可追溯', async () => {
  const sources = await json('sources');
  for (const s of sources.sources) {
    assert.ok(
      'publishedAt' in s && 'capturedAt' in s && s.retrievedAt && s.url,
    );
  }
  const terrain = await json('terrain');
  assert.equal(terrain.heights.length, terrain.cols * terrain.rows);
  assert.equal(terrain.rawHeights.length, terrain.heights.length);
  assert.ok(terrain.heights.every(Number.isFinite));
});

test('索引、搜索和拾取仅使用精选地标目录', () => {
  assert.deepEqual(searchLandmarks(landmarks, ''), landmarks);
  for (const [query, expected] of [
    [' 图书馆 ', ['library', 'time-gate']],
    ['留学生', ['international-residence']],
    ['六教', ['teaching-six']],
    ['新东园门', ['new-east-gate']],
    ['南宁楼', ['teaching-two']],
  ]) {
    assert.deepEqual(
      searchLandmarks(landmarks, query).map((p) => p.id),
      expected,
      query,
    );
  }
  const ordinary = buildings.find(
    (b) => !b.landmark && b.name.startsWith('校内建筑'),
  );
  assert.equal(searchLandmarks(landmarks, ordinary.name).length, 0);
  assert.equal(searchLandmarks(landmarks, ordinary.id).length, 0);
  const picks = navigableBuildings(buildings, landmarks);
  assert.equal(
    picks.length,
    landmarks.filter(
      (l) => l.osmId && !['gate', 'bridge', 'sculpture'].includes(l.placeKind),
    ).length,
  );
  assert.ok(picks.every((b) => landmarks.some((l) => l.id === b.landmark)));
  assert.ok(!picks.some((b) => b.id === ordinary.id));
});
test('新公寓绑定现有 24 层轮廓，图书馆局部裁剪保留内院', () => {
  const residence = landmarks.find((l) => l.id === 'international-residence');
  assert.equal(residence.osmId, 'way/1076517227');
  const b = buildings.find((b) => b.id === residence.osmId);
  assert.equal(b.levels, 24);
  assert.equal(b.category, 'living');
  const library = buildings.find((b) => b.landmark === 'library');
  assert.ok(
    Math.abs((library.architecture.angle * 180) / Math.PI - 11.615) < 0.01,
  );
  const parts = library.architecture.parts;
  assert.equal(parts.length, 5);
  const profile = library.architecture.courtyard;
  const galleries = profile.galleries;
  assert.deepEqual(galleries.map((g) => g.level), [2, 3, 4, 5, 6, 7, 8, 9, 10]);
  for (const [index, g] of galleries.entries()) {
    assert.ok(g.floor > g.soffit);
    assert.ok(g.edgeY - g.glassY > 2.4 && g.edgeY - g.glassY < 3.2);
    if (index) assert.ok(g.soffit - galleries[index - 1].floor > 2.7);
  }
  const lips = galleries.map((g) => g.edgeY);
  assert.ok(Math.max(...lips) - Math.min(...lips) < 0.6);
  const fifth = galleries.find((g) => g.level === 5);
  assert.ok(Math.abs(profile.northGlassY - fifth.edgeY - 19.37) < 0.65);
  assert.ok(Math.abs(profile.northGlassY - profile.shellRing[2][1] - 9.145) < 0.05);
  assert.ok(Math.abs(profile.northDoorY - profile.southDoorY - 22.0) < 1);
  const south = profile.floorSections[0];
  const north = profile.floorSections.at(-1);
  assert.ok(Math.abs(north.y - south.y - 17) < 0.01);
  for (const [i, h] of north.heights.entries()) {
    const gradeDrop = h - south.heights[i];
    assert.ok(gradeDrop > 0.17 && gradeDrop < 0.30);
  }
  // Roof sections surround the scanned well. The published OSM geometry
  // separately retains the original mapped building and courtyard.
  const { origin, angle } = library.architecture;
  assert.equal(library.polygons[0].length, 2);
  const court = profile.shellRing.slice(0, -1).map(([x, y]) => new Vector2(x, y));
  const courtTriangles = ShapeUtils.triangulateShape(court, []).map((ids) => ids.map((i) => court[i]));
  assert.ok(courtTriangles.length > 0);
  function disjoint(a, b) {
    return [a, b].some((triangle) => triangle.some((p, i) => {
      const q = triangle[(i + 1) % 3];
      const axis = new Vector2(q.y - p.y, p.x - q.x).normalize();
      const u = a.map((v) => v.dot(axis)), v = b.map((v) => v.dot(axis));
      return Math.min(Math.max(...u), Math.max(...v)) -
        Math.max(Math.min(...u), Math.min(...v)) <= 1e-5;
    }));
  }
  for (const part of parts) {
    part.polygons.forEach((rings, i) => {
      const points = rings.flatMap((r) => r.slice(0, -1).map(([x, y]) => new Vector2(x, y)));
      const indices = part.triangles[i];
      assert.ok(indices.length >= 3);
      for (let j = 0; j < indices.length; j += 3) {
        const triangle = indices.slice(j, j + 3).map((k) => points[k]);
        assert.ok(courtTriangles.every((ct) => disjoint(ct, triangle)), part.name);
      }
    });
  }
  const ringArea = (ring) =>
    ring
      .slice(1)
      .reduce((sum, b, i) => sum + ring[i][0] * b[1] - b[0] * ring[i][1], 0) /
    2;
  const area = (polys) =>
    polys.reduce(
      (sum, p) =>
        sum +
        Math.abs(ringArea(p[0])) -
        p.slice(1).reduce((s, r) => s + Math.abs(ringArea(r)), 0),
      0,
    );
  const outer = library.polygons[0][0].map(([x, y]) => {
    const v = new Vector2(x - origin[0], y - origin[1]).rotateAround(new Vector2(), -angle);
    return [v.x, v.y];
  });
  const shifted = outer.map((p) => [...p]);
  assert.equal(profile.wingReturns.length, 2);
  for (const wing of profile.wingReturns) {
    const expected = wing.side === 'west' ? 3.55 : 2.65;
    for (const [i, point] of wing.oldEdge.entries()) {
      const at = outer.findIndex((p) => Math.hypot(p[0]-point[0], p[1]-point[1]) < 0.001);
      assert.ok(at >= 0);
      const next = wing.newEdge[i];
      assert.ok(Math.abs(point[0] - next[0]) < 1e-6);
      assert.ok(Math.abs(point[1] - next[1] - expected) < 1e-6);
      shifted[at] = next;
    }
  }
  const released = Math.abs(ringArea(outer)) - Math.abs(ringArea(shifted));
  assert.ok(released > 80 && released < 96);
  assert.ok(Math.abs(
    parts.reduce((sum, part) => sum + area(part.polygons), 0)
    - (Math.abs(ringArea(shifted)) - Math.abs(ringArea(profile.shellRing))),
  ) < 0.001);
});
test('图书馆与公寓入口的树冠避让台阶和柱廊', async () => {
  const trees = await json('vegetation');
  for (const { key, bounds } of [
    { key: 'library', bounds: [-23, -45.5, 27, -35] },
    { key: 'library', bounds: [-13.3, 26.9, 12.2, 39.2] },
    { key: 'international-residence', bounds: [-3, -32, 18, -24] },
  ]) {
    const e = buildings.find((b) => b.landmark === key).architecture;
    for (const [x, y, height] of trees) {
      const dx = x - e.origin[0],
        dy = y - e.origin[1];
      const u = dx * Math.cos(e.angle) + dy * Math.sin(e.angle),
        v = -dx * Math.sin(e.angle) + dy * Math.cos(e.angle);
      const distance = Math.hypot(
        Math.max(bounds[0] - u, 0, u - bounds[2]),
        Math.max(bounds[1] - v, 0, v - bounds[3]),
      );
      assert.ok(
        distance > (4 * height) / 9 + 1,
        `${key}: tree ${x},${y} blocks the entry`,
      );
    }
  }
});

test('独立校门采用入口 POI，可导航且不伪造建筑轮廓', async () => {
  const gates = landmarks.filter((l) => l.placeKind === 'gate');
  for (const [id, bearing] of [
    ['new-east-gate', 180],
    ['east-gate', 90],
    ['west-gate', 270],
    ['south-side-gate', 180],
  ])
    assert.equal(
      gates.find((gate) => gate.id === id)?.frontBearing,
      bearing,
      id,
    );
  const picks = navigationFootprints(buildings, landmarks);
  for (const gate of gates) {
    assert.ok(picks.some((p) => p.id === gate.id));
    assert.ok(!buildings.some((b) => b.landmark === gate.id));
    assert.ok(
      geo.features.some((f) => f.id === gate.id && f.geometry.type === 'Point'),
    );
    assert.ok(Number.isFinite(gate.elevation));
    assert.ok(manifest.landmarks.some((m) => m.id === gate.id));
  }
  const newEast = gates.find((g) => g.id === 'new-east-gate');
  const east = gates.find((g) => g.id === 'east-gate');
  const southSide = gates.find((g) => g.id === 'south-side-gate');
  assert.equal(southSide.osmId, 'node/7090009149');
  assert.deepEqual(southSide.lonLat, [108.2825715, 22.8369212]);
  assert.ok(
    southSide.center[0] <
      landmarks.find((l) => l.id === 'south-gate').center[0],
  );
  assert.ok(east.center[1] - newEast.center[1] > 650);
  assert.equal(newEast.reference, 'newEastPhoto2025');
  assert.ok(newEast.additionalReferences.includes('newEastRoute2026'));
  assert.ok(newEast.detail.includes('估算'));
  assert.ok(east.detail.includes('2018'));
  assert.deepEqual(
    searchLandmarks(landmarks, '新东门').map((p) => p.id),
    ['new-east-gate'],
  );
  const sources = (await json('sources')).sources;
  for (const gate of gates)
    for (const id of gate.sourceRefs)
      assert.ok(
        sources.some((s) => s.id === id),
        `Unknown reference ${id}`,
      );
});

test('时光之门绑定原雕塑节点、保留别名并纳入精选文体地标', async () => {
  const l = landmarks.find((p) => p.id === 'time-gate');
  const library = landmarks.find((p) => p.id === 'library');
  assert.equal(l.placeKind, 'sculpture');
  assert.equal(l.category, 'culture');
  assert.equal(l.osmId, 'node/7862028559');
  assert.equal(l.osmSourceName, '时空之门');
  assert.deepEqual(l.lonLat, [108.290083, 22.8440442]);
  const xy = project(...l.lonLat);
  assert.ok(Math.hypot(xy[0] - l.center[0], xy[1] - l.center[1]) < 0.001);
  assert.ok(
    l.center[1] - library.center[1] > 130 &&
      l.center[1] - library.center[1] < 150,
  );
  assert.equal(geo.features.filter((f) => f.id === l.osmId).length, 1);
  assert.ok(!buildings.some((b) => b.id === l.osmId));
  for (const name of ['时光之门', '时空之门', '图书馆北广场'])
    assert.deepEqual(
      searchLandmarks(landmarks, name).map((p) => p.id),
      [l.id],
    );
  assert.equal(
    navigationFootprints(buildings, landmarks).filter(
      (p) => p.landmark === l.id,
    ).length,
    1,
  );
  const sources = (await json('sources')).sources;
  for (const id of l.sourceRefs)
    assert.ok(
      sources.some((s) => s.id === id),
      id,
    );
  assert.equal((await json('overview')).landmarks, landmarks.length);
  for (const name of ['base', 'time-gate']) {
    const gltf = glbJson(
      await readFile(new URL(`../public/models/${name}.glb`, import.meta.url)),
    );
    const node = gltf.nodes.filter((n) => n.extras?.landmark === l.id);
    assert.equal(node.length, 1);
    assert.ok(
      gltf.materials.some(
        (m) =>
          m.name === 'timeSilver' &&
          m.pbrMetallicRoughness.metallicFactor > 0.9,
      ),
    );
    const positions = gltf.meshes[node[0].mesh].primitives.map(
      (p) => gltf.accessors[p.attributes.POSITION],
    );
    assert.ok(Math.max(...positions.map((p) => p.max[1])) > l.elevation + 19);
  }
  assert.ok(manifest.landmarks.some((m) => m.id === l.id));
});

test('十教沿用原始足迹并按校方 A 三层、B 六层建模', async () => {
  const l = landmarks.find((p) => p.id === 'teaching-ten');
  const b = buildings.find((p) => p.id === 'way/759170254');
  assert.equal(b.landmark, l.id);
  assert.equal(b.tags['building:levels'], '8');
  assert.equal(b.levels, 6);
  assert.equal(b.height, 19.8);
  assert.equal(l.height, b.height);
  assert.equal(l.category, 'academic');
  assert.ok(
    l.center[1] > landmarks.find((p) => p.id === 'time-gate').center[1],
  );
  for (const name of ['第十教学楼', '十教', '10教', '多媒体教学楼'])
    assert.deepEqual(
      searchLandmarks(landmarks, name).map((p) => p.id),
      [l.id],
    );
  assert.equal(
    navigationFootprints(buildings, landmarks).filter(
      (p) => p.landmark === l.id,
    ).length,
    1,
  );
  assert.ok(!manifest.zones.some((z) => z.featureIds.includes(b.id)));
  assert.deepEqual(
    b.architecture.parts.map((p) => p.height),
    [9.9, 13.2, 6.6, 19.8],
  );
  for (const name of ['base', 'teaching-ten']) {
    const gltf = glbJson(
      await readFile(new URL(`../public/models/${name}.glb`, import.meta.url)),
    );
    assert.equal(
      gltf.nodes.filter((n) => n.extras?.landmark === l.id).length,
      1,
    );
    for (const material of ['tenWall', 'tenTrim', 'tenGlass'])
      assert.ok(gltf.materials.some((m) => m.name === material));
  }
  const sources = (await json('sources')).sources;
  for (const id of l.sourceRefs) assert.ok(sources.some((s) => s.id === id));
});

test('荟萃楼复用原关系及内院', async () => {
  const sources = (await json('sources')).sources;
  const records = buildings.filter((b) => b.customModel === 'huicui');
  assert.equal(records.length, 1);
  const b = records[0];
  assert.equal(b.id, 'relation/11970574');
  assert.equal(b.landmark, 'huicui');
  const l = landmarks.find((place) => place.id === 'huicui');
  assert.ok(landmarkDirection(l, 'entrance', b.architecture).z < -0.8);
  const door = entranceBox(l, landmarkBox(l), false, b.architecture).getCenter(
    new Vector3(),
  );
  assert.ok(door.z < -b.bounds[3]);
  assert.ok(Math.abs(door.x - b.architecture.origin[0]) < 1);
  assert.ok(manifest.landmarks.some((m) => m.id === 'huicui'));
  for (const name of ['荟萃楼', '荟萃楼酒店', '新闻传播学院'])
    assert.deepEqual(
      searchLandmarks(landmarks, name).map((p) => p.id),
      ['huicui'],
    );
  assert.equal(
    navigationFootprints(buildings, landmarks).filter(
      (p) => p.landmark === 'huicui',
    ).length,
    1,
  );
  assert.equal(
    manifest.zones.filter((z) => z.featureIds.includes(b.id)).length,
    0,
  );
  assert.equal(b.polygons[0].length, 2);
  assert.equal(b.architecture.parts[1].polygons[0].length, 2);
  assert.ok(b.sourceRefs.every((id) => sources.some((s) => s.id === id)));
  assert.equal(
    sources.find((s) => s.id === 'huicuiExterior2020').publishedAt,
    '2020-01-10',
  );
  assert.equal(
    sources.find((s) => s.id === 'huicuiExterior2020').capturedAt,
    null,
  );
});
