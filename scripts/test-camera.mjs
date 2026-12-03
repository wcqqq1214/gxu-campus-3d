import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Box3, PerspectiveCamera, Vector3 } from 'three';
import {
  buildingPose,
  fitBox,
  fitPoints,
  campusOverviewPoints,
  landmarkBox,
  landmarkPose,
  landmarkDirection,
  entranceBox,
  benchmarkOrbitEnabled,
  viewPose,
} from '../lib/campus/camera.ts';

test('fixed-pose benchmark requires both explicit debug and measurement mode', () => {
  assert.equal(benchmarkOrbitEnabled('?debug&benchmark=fixed-orbit'), true);
  for (const search of [
    '',
    '?debug',
    '?benchmark=fixed-orbit',
    '?debug&benchmark=other',
  ]) {
    assert.equal(benchmarkOrbitEnabled(search), false);
  }
});
const landmarks = JSON.parse(
  await readFile(new URL('../public/data/landmarks.json', import.meta.url)),
);
const buildings = JSON.parse(
  await readFile(new URL('../public/data/buildings.json', import.meta.url)),
);
test('全景按实际校界与屋顶构图，在手机、横屏和桌面完整显示且减少空白', async () => {
  const boundary = JSON.parse(
    await readFile(
      new URL('../public/data/campus-boundary.json', import.meta.url),
    ),
  );
  const points = campusOverviewPoints(boundary.rings, buildings, landmarks);
  const direction = new Vector3(0.55, 1.1, 1);
  for (const [width, height, left, top, w, h] of [
    [1280, 720, 368, 106, 816, 572],
    [390, 844, 18, 94, 298, 410],
    [844, 390, 328, 106, 446, 242],
  ]) {
    const frame = { left, top, width: w, height: h };
    const fit = fitPoints(points, direction, frame, { width, height });
    const old = fitBox(
      new Box3(new Vector3(-920, -10, -1260), new Vector3(1000, 65, 1300)),
      direction,
      frame,
      { width, height },
    );
    assert.ok(
      fit.position.distanceTo(fit.target) <
        old.position.distanceTo(old.target) * 0.85,
    );
    const camera = new PerspectiveCamera(41, width / height, 1, 30000);
    camera.setViewOffset(
      width,
      height,
      width / 2 - left - w / 2,
      height / 2 - top - h / 2,
      width,
      height,
    );
    camera.position.copy(fit.position);
    camera.lookAt(fit.target);
    camera.updateMatrixWorld();
    for (const point of points) {
      const p = point.clone().project(camera);
      const x = ((p.x + 1) * width) / 2,
        y = ((1 - p.y) * height) / 2;
      assert.ok(
        x > left &&
          x < left + w &&
          y > top &&
          y < top + h &&
          p.z > 0 &&
          p.z < 1,
        `${width}x${height}: ${x},${y}`,
      );
    }
  }
});
test('手机、桌面及横屏的完整建筑构图避开面板，不截断楼翼或塔楼', () => {
  for (const [width, height, left, top, w, h] of [
    [1280, 720, 368, 106, 816, 572],
    [390, 844, 18, 94, 298, 310],
    [390, 844, 18, 94, 298, 664],
    [844, 390, 328, 106, 446, 242],
  ])
    for (const l of landmarks)
      for (const view of ['oblique', 'front', 'back', 'top']) {
        const frame = { left, top, width: w, height: h };
        const box = landmarkBox(l);
        const { position, target } = fitBox(
          box,
          landmarkDirection(l, view),
          frame,
          { width, height },
        );
        const camera = new PerspectiveCamera(41, width / height, 1, 30000);
        camera.setViewOffset(
          width,
          height,
          width / 2 - left - w / 2,
          height / 2 - top - h / 2,
          width,
          height,
        );
        camera.position.copy(position);
        camera.lookAt(target);
        camera.updateMatrixWorld();
        for (const x of [box.min.x, box.max.x])
          for (const y of [box.min.y, box.max.y])
            for (const z of [box.min.z, box.max.z]) {
              const p = new Vector3(x, y, z).project(camera);
              const px = ((p.x + 1) * width) / 2,
                py = ((1 - p.y) * height) / 2;
              assert.ok(
                px > left && px < left + w && py > top && py < top + h,
                `${l.id}/${view} at ${width}x${height}: ${px},${py}`,
              );
              assert.ok(p.z > 0 && p.z < 1);
            }
      }
});
test('汇学堂正面为东向；图书馆两侧入口沿实际建筑轴线定位', () => {
  assert.ok(
    landmarkDirection(
      landmarks.find((p) => p.id === 'huixue'),
      'front',
    ).x > 0.9,
  );
  const l = landmarks.find((p) => p.id === 'library');
  const b = buildings.find((p) => p.landmark === l.id);
  const south = entranceBox(l, landmarkBox(l), false, b.architecture).getCenter(
    new Vector3(),
  );
  const north = entranceBox(l, landmarkBox(l), true, b.architecture).getCenter(
    new Vector3(),
  );
  assert.ok(north.z < south.z - 65);
  assert.ok(north.x < south.x - 10);
  assert.ok(landmarkDirection(l, 'back').z < -0.9);
});

test('竖屏桥下镜头沿实际弯曲坡道定位，避免停在挡墙外', async () => {
  const { bridgeEntrancePose } = await import('../lib/campus/camera.ts');
  for (const l of landmarks.filter((l) => l.placeKind === 'bridge')) {
    const pose = bridgeEntrancePose(
      l,
      fitBox(
        entranceBox(l, landmarkBox(l), false),
        landmarkDirection(l, 'entrance'),
        { left: 18, top: 94, width: 298, height: 310 },
        { width: 390, height: 844 },
      ),
    );
    assert.ok(pose.position.distanceTo(pose.target) < 50, l.name);
    let distance = Infinity;
    for (let i = 1; i < l.approachPath.length; i++) {
      const a = l.approachPath[i - 1],
        b = l.approachPath[i];
      const dx = b[0] - a[0],
        dy = b[1] - a[1];
      const t = Math.max(
        0,
        Math.min(
          1,
          ((pose.position.x - a[0]) * dx + (-pose.position.z - a[1]) * dy) /
            (dx * dx + dy * dy),
        ),
      );
      distance = Math.min(
        distance,
        Math.hypot(
          pose.position.x - a[0] - dx * t,
          pose.position.z + a[1] + dy * t,
        ),
      );
    }
    assert.ok(distance < 0.01, `${l.name}: camera is outside the ramp`);
  }
});

test('雕塑近景保留银色主体的脚部、三足和顶部突起', async () => {
  const l = landmarks.find((p) => p.id === 'time-gate');
  const bytes = await readFile(
    new URL('../public/models/time-gate.glb', import.meta.url),
  );
  const gltf = JSON.parse(
    bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)),
  );
  const box = entranceBox(l, landmarkBox(l), false);
  for (const primitive of gltf.meshes.flatMap((m) => m.primitives)) {
    if (gltf.materials[primitive.material].name !== 'timeSilver') continue;
    const bounds = gltf.accessors[primitive.attributes.POSITION];
    assert.ok(
      box.containsPoint(new Vector3(...bounds.min)),
      '脚部不应被近景裁切',
    );
    assert.ok(
      box.containsPoint(new Vector3(...bounds.max)),
      '顶部不应被近景裁切',
    );
  }
});

test('六教南北门近景沿建筑轴线定位，四向入口与三个内院保留', async () => {
  const l = landmarks.find((p) => p.id === 'teaching-six');
  const b = buildings.find((p) => p.landmark === l.id);
  const south = entranceBox(l, landmarkBox(l), false, b.architecture).getCenter(
    new Vector3(),
  );
  const north = entranceBox(l, landmarkBox(l), true, b.architecture).getCenter(
    new Vector3(),
  );
  assert.ok(Math.abs(south.distanceTo(north) - 60) < 0.001);
  assert.ok(north.z < south.z - 58);
  const direction = landmarkDirection(l, 'rear-entrance', b.architecture);
  assert.ok(direction.z < -0.85 && direction.x < 0);
  assert.ok(b.architecture);
  assert.deepEqual(
    b.architecture.entrances.map((e) => e.id),
    ['south', 'north', 'west', 'east'],
  );
  assert.equal(b.polygons[0].length - 1, 3);
  assert.ok(l.additionalReferences.includes('teachingSixEntrances2025'));
});

test('东门入口近景从秀灵路一侧取景，覆盖门额与两侧通道', () => {
  const place = landmarks.find((p) => p.id === 'east-gate');
  const crop = entranceBox(place, landmarkBox(place), false);
  const direction = landmarkDirection(place, 'entrance');
  assert.ok(direction.x > 0.98 && direction.y < 0.15);
  const [x, y] = place.center;
  for (const side of [-1, 1]) {
    assert.ok(
      crop.containsPoint(
        new Vector3(x, place.elevation + place.height + 0.24, -(y + side * 11)),
      ),
    );
    assert.ok(
      crop.containsPoint(
        new Vector3(x, place.elevation + 0.5, -(y + side * 7.77)),
      ),
    );
  }
});

test('东校园北门近景固定于门体，不被长接路铺装拉远', () => {
  const place = landmarks.find((l) => l.id === 'east-campus-north-gate');
  const [x, y] = place.center;
  const loadedApron = new Box3(
    new Vector3(x - 7, place.elevation - 0.2, -y - 12),
    new Vector3(x + 7, place.elevation + place.height, -y + 2),
  );
  const crop = entranceBox(place, loadedApron, false);
  assert.ok(crop.equals(entranceBox(place, landmarkBox(place), false)));
  for (const side of [-1, 1]) {
    assert.ok(
      crop.containsPoint(
        new Vector3(x + side * 3.4, place.elevation + place.height, -y),
      ),
    );
  }
  const pose = fitBox(
    crop,
    landmarkDirection(place, 'entrance'),
    { left: 18, top: 94, width: 298, height: 310 },
    { width: 390, height: 844 },
  );
  assert.ok(pose.position.distanceTo(pose.target) < 45);
});

test('东校园北门高清未就绪时，上视图覆盖接路铺装的实际边界', async () => {
  const id = 'east-campus-north-gate';
  const sources = JSON.parse(
    await readFile(new URL('../data/landmarks.json', import.meta.url)),
  );
  const place = {
    ...landmarks.find((l) => l.id === id),
    ...sources.find((l) => l.id === id),
  };
  const bytes = await readFile(
    new URL(`../public/models/${id}.glb`, import.meta.url),
  );
  const gltf = JSON.parse(
    bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)),
  );
  const apron = gltf.meshes[0].primitives.find(
    (p) => gltf.materials[p.material].name === 'eastNorthApron',
  );
  const bounds = gltf.accessors[apron.attributes.POSITION];
  for (const [width, height, left, top, w, h] of [
    [1280, 720, 368, 106, 816, 572],
    [390, 844, 18, 94, 298, 310],
    [844, 390, 328, 106, 446, 242],
  ]) {
    const { position, target } = landmarkPose(
      place,
      'top',
      { anchor: new Vector3() },
      { left, top, width: w, height: h },
      { width, height },
    );
    const camera = new PerspectiveCamera(41, width / height, 1, 30000);
    camera.setViewOffset(
      width,
      height,
      (width - w) / 2 - left,
      (height - h) / 2 - top,
      width,
      height,
    );
    camera.position.copy(position);
    camera.lookAt(target);
    camera.updateMatrixWorld();
    for (const x of [bounds.min[0], bounds.max[0]])
      for (const y of [bounds.min[1], bounds.max[1]])
        for (const z of [bounds.min[2], bounds.max[2]]) {
          const p = new Vector3(x, y, z).project(camera);
          const u = ((1 + p.x) * width) / 2,
            v = ((1 - p.y) * height) / 2;
          assert.ok(
            u > left &&
              u < left + w &&
              v > top &&
              v < top + h &&
              Math.abs(p.z) < 1,
            `${width}×${height}: ${u},${v}`,
          );
        }
  }
});

test('新东园门近景降低俯角，远近资源就绪前后构图一致且保留高塔和雨棚', async () => {
  const place = landmarks.find((l) => l.id === 'new-east-gate');
  const bytes = await readFile(
    new URL('../public/models/new-east-gate.glb', import.meta.url),
  );
  const gltf = JSON.parse(
    bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)),
  );
  const points = gltf.meshes.flatMap((mesh) =>
    mesh.primitives.flatMap((p) => {
      const a = gltf.accessors[p.attributes.POSITION];
      return [new Vector3(...a.min), new Vector3(...a.max)];
    }),
  );
  const loaded = new Box3().setFromPoints(points);
  const crop = entranceBox(place, loaded, false);
  assert.ok(crop.equals(entranceBox(place, landmarkBox(place), false)));
  assert.ok(
    crop.containsBox(loaded),
    '高塔、雨棚、围墙绿篱和地面应全部在近景构图内',
  );
  assert.ok(
    landmarkBox(place).containsBox(loaded),
    '近景资源未就绪时全貌也应包含围合',
  );
  assert.ok(place.siteBoundsOffset[2] > 8 && place.siteBoundsOffset[3] > 8);
  const direction = landmarkDirection(place, 'entrance');
  assert.ok(
    direction.y < 0.15 && direction.z > 0.98,
    '从南侧以较低俯角观察入口',
  );
  for (const [width, height, left, top, w, h] of [
    [1280, 720, 368, 106, 816, 572],
    [390, 844, 18, 94, 298, 310],
    [844, 390, 328, 106, 446, 242],
  ]) {
    const fit = fitBox(
      crop,
      direction,
      { left, top, width: w, height: h },
      { width, height },
    );
    const camera = new PerspectiveCamera(41, width / height, 1, 30000);
    camera.setViewOffset(
      width,
      height,
      width / 2 - left - w / 2,
      height / 2 - top - h / 2,
      width,
      height,
    );
    camera.position.copy(fit.position);
    camera.lookAt(fit.target);
    camera.updateMatrixWorld();
    for (const point of points) {
      const p = point.clone().project(camera);
      const x = ((p.x + 1) * width) / 2,
        y = ((1 - p.y) * height) / 2;
      assert.ok(
        x > left && x < left + w && y > top && y < top + h,
        `${width}x${height}: ${x},${y}`,
      );
    }
  }
});

test('俯视、鸟瞰与朝北保持目标和距离', () => {
  const target = new Vector3(10, 0, -20);
  const position = new Vector3(310, 400, 380);
  const distance = position.distanceTo(target);
  for (const view of ['top', 'tilt', 'north']) {
    const pose = viewPose(view, target, position);
    assert.ok(pose.target.equals(target), view);
    assert.ok(
      Math.abs(pose.position.distanceTo(target) - distance) < 1e-6,
      view,
    );
  }
  const north = viewPose('north', target, position);
  assert.ok(Math.abs(north.position.x - target.x) < 1e-9);
  assert.ok(north.position.z > target.z);
  assert.ok(
    target.equals(new Vector3(10, 0, -20)),
    'input target is not mutated',
  );
});

test('西田径场搜索定位让两翼落在面板外的可视区域内', () => {
  const b = buildings.find((entry) => entry.id === 'way/948683815');
  assert.ok(b.modelBounds[3] - b.modelBounds[1] > 78);
  const [west, south, east, north] = b.modelBounds;
  for (const [width, height, left, top, w, h] of [
    [1280, 720, 368, 106, 816, 572],
    [390, 844, 18, 94, 298, 310],
  ]) {
    const frame = { left, top, width: w, height: h };
    for (const view of ['oblique', 'top']) {
      const pose = buildingPose(b, view, frame, { width, height });
      const camera = new PerspectiveCamera(41, width / height, 1, 30000);
      camera.setViewOffset(
        width,
        height,
        width / 2 - left - w / 2,
        height / 2 - top - h / 2,
        width,
        height,
      );
      camera.position.copy(pose.position);
      camera.lookAt(pose.target);
      camera.updateMatrixWorld();
      for (const x of [west, east])
        for (const y of [south, north])
          for (const z of [b.elevation, b.elevation + b.height]) {
            const p = new Vector3(x, z, -y).project(camera);
            const u = ((1 + p.x) * width) / 2,
              v = ((1 - p.y) * height) / 2;
            assert.ok(u > left && u < left + w && v > top && v < top + h);
          }
    }
  }
});

test('校医院全貌从两处入口之间的西北方取景，桌面和手机均容纳全楼与门前场地', () => {
  const hospital = buildings.find((b) => b.id === 'way/759170267');
  for (const [width, height, left, top, w, h] of [
    [1280, 720, 368, 106, 816, 572],
    [390, 844, 18, 94, 298, 310],
  ]) {
    const frame = { left, top, width: w, height: h };
    const { position, target } = buildingPose(hospital, 'oblique', frame, {
      width,
      height,
    });
    const offset = position.clone().sub(target);
    const bearing = (Math.atan2(offset.x, -offset.z) * 180) / Math.PI + 360;
    assert.ok(Math.abs(bearing - 301.4) < 1, `校医院取景方位 ${bearing}°`);

    const camera = new PerspectiveCamera(41, width / height, 1, 30000);
    camera.setViewOffset(
      width,
      height,
      (width - w) / 2 - left,
      (height - h) / 2 - top,
      width,
      height,
    );
    camera.position.copy(position);
    camera.lookAt(target);
    camera.updateMatrixWorld();
    // Surveyed model extents include the west apron beyond the OSM footprint.
    for (const x of [367.34, 436.61])
      for (const y of [4.578, 4.578 + 12.45])
        for (const z of [237.29, 280.28]) {
          const p = new Vector3(x, y, z).project(camera);
          const u = ((1 + p.x) * width) / 2,
            v = ((1 - p.y) * height) / 2;
          assert.ok(
            u > left &&
              u < left + w &&
              v > top &&
              v < top + h &&
              p.z > 0 &&
              p.z < 1,
            `${width}x${height}: ${u},${v}`,
          );
        }
  }
});
