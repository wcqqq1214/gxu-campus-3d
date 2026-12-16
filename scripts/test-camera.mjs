import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Box3, PerspectiveCamera, Vector3 } from 'three';
import { renderStill } from '../lib/campus/scene-export.ts';
import {
  buildingPose,
  fitBox,
  fitPoints,
  campusOverviewPoints,
  composeProjection,
  frameSharedCamera,
  landmarkBox,
  landmarkPose,
  landmarkDirection,
  entranceBox,
  benchmarkOrbitEnabled,
  viewPose,
} from '../lib/campus/camera.ts';

function layout(width, height, left, top, frameWidth, frameHeight) {
  return {
    viewport: { width, height },
    frame: { left, top, width: frameWidth, height: frameHeight },
  };
}
const desktop = layout(1280, 720, 368, 106, 816, 572);
const portrait = layout(390, 844, 18, 94, 298, 310);
const landscape = layout(844, 390, 328, 106, 446, 242);

test('窄屏下载按 16:9 取景，发生编码错误时也恢复原镜头和像素比', () => {
  const camera = new PerspectiveCamera(41, 1, 0.12, 14000);
  composeProjection(camera, portrait.frame, 390, 844, true);
  const matrix = camera.projectionMatrix.clone();
  let size = [390, 844, 1.4];
  const renderer = {
    getSize: (v) => v.set(size[0], size[1]),
    getPixelRatio: () => size[2],
    setDrawingBufferSize: (...values) => {
      size = values;
    },
  };
  const visible = () => {
    assert.deepEqual(size, [1920, 1080, 1]);
    assert.equal(camera.aspect, 16 / 9);
    assert.equal(camera.zoom, 1);
    assert.equal(camera.view.enabled, false);
    return 'ok';
  };
  const take = (fn) =>
    renderStill(
      renderer,
      camera,
      () => {},
      () => {},
      fn,
    );
  assert.equal(take(visible), 'ok');
  assert.ok(camera.projectionMatrix.equals(matrix));
  assert.throws(
    () =>
      take(() => {
        visible();
        throw Error('No canvas');
      }),
    /No canvas/,
  );
  assert.ok(camera.projectionMatrix.equals(matrix));
  assert.deepEqual(size, [390, 844, 1.4]);
});

test('取景在横竖屏都保留画面中心区域，切回地图恢复焦距', () => {
  const camera = new PerspectiveCamera(41, 1, 0.12, 14000);
  const half = 10 * Math.tan((41 * Math.PI) / 360);
  for (const {
    viewport: { width, height },
    frame,
  } of [desktop, portrait, landscape, layout(1920, 1080, 0, 0, 1920, 1080)]) {
    composeProjection(camera, frame, width, height, true);
    const eye = camera.position.clone();
    for (const x of [-1.5, 1.5])
      for (const y of [-1, 1]) {
        const ndc = new Vector3(x * half, y * half, -10).project(camera);
        const u = ((1 + ndc.x) * width) / 2,
          v = ((1 - ndc.y) * height) / 2;
        assert.ok(
          u >= frame.left - 0.001 && u <= frame.left + frame.width + 0.001,
        );
        assert.ok(
          v >= frame.top - 0.001 && v <= frame.top + frame.height + 0.001,
        );
      }
    composeProjection(camera, frame, width, height, false);
    assert.equal(camera.zoom, 1);
    assert.deepEqual(camera.position, eye);
  }
});

test('跨屏分享保持原机位与取景范围，艺术学院门前不会退进六教', () => {
  const camera = new PerspectiveCamera(41, 1, 1, 30000);
  for (const [x, y, z, tx, ty, tz, span] of [
    [333.5, 8.6, 136.4, 349.93, 6.97, 132.53, 6.24],
    [-6, 21, 660, -53, 16.5, 694, 19.5],
    [468.25, 14.92, 119.66, 417.1, 10.11, 118.32, 19.25],
  ]) {
    const eye = new Vector3(x, y, z),
      target = new Vector3(tx, ty, tz);
    for (const {
      viewport: { width, height },
      frame,
    } of [desktop, portrait, landscape, portrait, desktop]) {
      composeProjection(camera, frame, width, height, false);
      frameSharedCamera(camera, frame, height, target, eye, span, 2, 18000);
      assert.ok(camera.position.distanceTo(eye) < 1e-8);
      camera.lookAt(target);
      camera.updateMatrixWorld();
      const point = target.clone().project(camera);
      assert.ok(
        Math.abs(((point.x + 1) * width) / 2 - frame.left - frame.width / 2) <
          1e-5,
      );
      assert.ok(
        Math.abs(((1 - point.y) * height) / 2 - frame.top - frame.height / 2) <
          1e-5,
      );
      const edge = new Vector3(
        frame.width <= frame.height ? span : 0,
        frame.width > frame.height ? span : 0,
        0,
      )
        .applyQuaternion(camera.quaternion)
        .add(target)
        .project(camera);
      const size = Math.hypot(
        (edge.x - point.x) * width,
        (edge.y - point.y) * height,
      );
      assert.ok(Math.abs(size - Math.min(frame.width, frame.height)) < 1e-5);
    }
  }
});
test('分享镜头仍遵守地图距离和焦距范围，再选地点恢复普通视野', () => {
  const camera = new PerspectiveCamera(41, 1, 1, 30000);
  const {
    frame,
    viewport: { width, height },
  } = portrait;
  const target = new Vector3();
  for (const [d, span, actual] of [
    [1.99, 10000, 2],
    [25000, 0.01, 18000],
  ]) {
    frameSharedCamera(
      camera,
      frame,
      height,
      target,
      new Vector3(0, 0, d),
      span,
      2,
      18000,
    );
    assert.ok(Math.abs(camera.position.z - actual) < 1e-8);
    assert.ok(
      camera.zoom >= frame.width / (1.5 * height) - 1e-12 && camera.zoom <= 4,
    );
    assert.ok(camera.projectionMatrix.elements.every(Number.isFinite));
  }
  composeProjection(camera, frame, width, height, false);
  assert.equal(camera.zoom, 1);
});

function boxCorners(box) {
  const points = [];
  for (const x of [box.min.x, box.max.x])
    for (const y of [box.min.y, box.max.y])
      for (const z of [box.min.z, box.max.z]) points.push(new Vector3(x, y, z));
  return points;
}

function assertFramed(points, pose, frame, viewport, minDepth, label = '') {
  const { width, height } = viewport;
  const camera = new PerspectiveCamera(41, width / height, 1, 30000);
  camera.setViewOffset(
    width,
    height,
    (width - frame.width) / 2 - frame.left,
    (height - frame.height) / 2 - frame.top,
    width,
    height,
  );
  camera.position.copy(pose.position);
  camera.lookAt(pose.target);
  camera.updateMatrixWorld();
  for (const point of points) {
    const p = point.clone().project(camera);
    const x = ((1 + p.x) * width) / 2,
      y = ((1 - p.y) * height) / 2;
    const context = `${label} ${width}×${height}: ${x},${y},${p.z}`;
    assert.ok(
      x > frame.left &&
        x < frame.left + frame.width &&
        y > frame.top &&
        y < frame.top + frame.height,
      context,
    );
    if (minDepth !== undefined) assert.ok(p.z > minDepth && p.z < 1, context);
  }
}

async function modelDocument(id) {
  const bytes = await readFile(
    new URL(`../public/models/${id}.glb`, import.meta.url),
  );
  return JSON.parse(bytes.toString('utf8', 20, 20 + bytes.readUInt32LE(12)));
}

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
test('全校取景给南门、校界和屋顶留出空间，避开下载图片的署名条', async () => {
  const boundary = JSON.parse(
    await readFile(
      new URL('../public/data/campus-boundary.json', import.meta.url),
    ),
  );
  const views = JSON.parse(
    await readFile(new URL('../data/campus-views.json', import.meta.url)),
  );
  const [, pose] = views.campus;
  const points = campusOverviewPoints(
    boundary.rings,
    buildings.filter((b) => b.insideCampus),
    landmarks,
  );
  const camera = new PerspectiveCamera(41, 1, 1, 14000);
  camera.position.fromArray(pose);
  camera.lookAt(new Vector3().fromArray(pose, 3));
  camera.updateMatrixWorld();
  for (const {
    viewport: { width, height },
    frame,
  } of [
    desktop,
    portrait,
    landscape,
    layout(320, 640, 18, 84, 236, 223),
    layout(1920, 1080, 0, 0, 1920, 1080),
  ]) {
    composeProjection(camera, frame, width, height, true);
    const footer = width === 1920 ? 64 : 0;
    for (const point of points) {
      const ndc = point.clone().project(camera);
      const x = ((1 + ndc.x) * width) / 2 - frame.left;
      const y = ((1 - ndc.y) * height) / 2 - frame.top;
      assert.ok(
        x >= 0 && x <= frame.width && y >= 0 && y <= frame.height - footer,
      );
    }
  }
});
test('全景按实际校界与屋顶构图，在手机、横屏和桌面完整显示且减少空白', async () => {
  const boundary = JSON.parse(
    await readFile(
      new URL('../public/data/campus-boundary.json', import.meta.url),
    ),
  );
  const points = campusOverviewPoints(boundary.rings, buildings, landmarks);
  const direction = new Vector3(0.55, 1.1, 1);
  for (const { frame, viewport } of [
    desktop,
    layout(390, 844, 18, 94, 298, 410),
    landscape,
  ]) {
    const fit = fitPoints(points, direction, frame, viewport);
    const old = fitBox(
      new Box3(new Vector3(-920, -10, -1260), new Vector3(1000, 65, 1300)),
      direction,
      frame,
      viewport,
    );
    assert.ok(
      fit.position.distanceTo(fit.target) <
        old.position.distanceTo(old.target) * 0.85,
    );
    assertFramed(points, fit, frame, viewport, 0);
  }
});
test('手机、桌面及横屏的完整建筑构图避开面板，不截断楼翼或塔楼', () => {
  for (const { frame, viewport } of [
    desktop,
    portrait,
    layout(390, 844, 18, 94, 298, 664),
    landscape,
  ])
    for (const l of landmarks)
      for (const view of ['oblique', 'front', 'back', 'top']) {
        const box = landmarkBox(l);
        const pose = fitBox(box, landmarkDirection(l, view), frame, viewport);
        assertFramed(
          boxCorners(box),
          pose,
          frame,
          viewport,
          0,
          `${l.id}/${view}`,
        );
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
        portrait.frame,
        portrait.viewport,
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
  const gltf = await modelDocument('time-gate');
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
    portrait.frame,
    portrait.viewport,
  );
  assert.ok(pose.position.distanceTo(pose.target) < 45);
});

test('东校园北门高清未就绪时，上视图覆盖接路铺装的实际边界', async () => {
  const id = 'east-campus-north-gate';
  const place = landmarks.find((l) => l.id === id);
  const gltf = await modelDocument(id);
  const apron = gltf.meshes[0].primitives.find(
    (p) => gltf.materials[p.material].name === 'eastNorthApron',
  );
  const bounds = gltf.accessors[apron.attributes.POSITION];
  const points = boxCorners(
    new Box3(new Vector3(...bounds.min), new Vector3(...bounds.max)),
  );
  for (const { frame, viewport } of [desktop, portrait, landscape]) {
    const pose = landmarkPose(
      place,
      'top',
      { anchor: new Vector3() },
      frame,
      viewport,
    );
    assertFramed(points, pose, frame, viewport, -1);
  }
});

test('新东园门近景降低俯角，远近资源就绪前后构图一致且保留高塔和雨棚', async () => {
  const place = landmarks.find((l) => l.id === 'new-east-gate');
  const gltf = await modelDocument('new-east-gate');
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
  for (const { frame, viewport } of [desktop, portrait, landscape]) {
    const fit = fitBox(crop, direction, frame, viewport);
    assertFramed(points, fit, frame, viewport);
  }
});

test('俯视与朝北保持目标和距离', () => {
  const target = new Vector3(10, 0, -20);
  const position = new Vector3(310, 400, 380);
  const distance = position.distanceTo(target);
  for (const view of ['top', 'north']) {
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
  const points = boxCorners(
    new Box3(
      new Vector3(west, b.elevation, -north),
      new Vector3(east, b.elevation + b.height, -south),
    ),
  );
  for (const { frame, viewport } of [desktop, portrait]) {
    for (const view of ['oblique', 'top']) {
      const pose = buildingPose(b, view, frame, viewport);
      assertFramed(points, pose, frame, viewport);
    }
  }
});

test('校医院全貌从两处入口之间的西北方取景，桌面和手机均容纳全楼与门前场地', () => {
  const hospital = buildings.find((b) => b.id === 'way/759170267');
  // Surveyed model extents include the west apron beyond the OSM footprint.
  const points = boxCorners(
    new Box3(
      new Vector3(367.34, 4.578, 237.29),
      new Vector3(436.61, 4.578 + 12.45, 280.28),
    ),
  );
  for (const { frame, viewport } of [desktop, portrait]) {
    const pose = buildingPose(hospital, 'oblique', frame, viewport);
    const offset = pose.position.clone().sub(pose.target);
    const bearing = (Math.atan2(offset.x, -offset.z) * 180) / Math.PI + 360;
    assert.ok(Math.abs(bearing - 301.4) < 1, `校医院取景方位 ${bearing}°`);

    assertFramed(points, pose, frame, viewport, 0);
  }
});

test('校门与楼栋的入口实景机位在桌面及横竖屏内保持门洞可见', () => {
  // Approximate centres of the visible door or opening, in viewer metres.
  // An approach succeeds if it can see across the jambs on the street side.
  for (const [id, x, height, z, bearing] of [
    ['south-gate', -373, 1, 1246, 180],
    ['west-gate', -815, 2, 234, 270],
    ['donggao-gate', 598, 2, -756, 90],
    ['north-campus-north-gate', 26, -2, -1150, 189],
    ['north-public-gate', -215, 5, 190, 8],
    ['south-side-gate', -577, 1, 1138, 180],
    ['auditorium', -380.5, 6.5, 667, 180],
    ['huixue', -178, 9, 511, 90],
    ['computer', -221, 6, 749, 0],
    ['teaching-two', -105, 5, 770, 180],
    ['teaching-ten', 170, 7, 204, 164],
    ['student-center', 281, 6, -23, 180],
    ['international-residence', 443, 4, 365, 151],
    ['veterinary-hospital', -875, 0, -735, 270],
  ]) {
    const place = landmarks.find((b) => b.id === id);
    const a = (bearing * Math.PI) / 180;
    const outward = new Vector3(Math.sin(a), 0, -Math.cos(a));
    const across = new Vector3(Math.cos(a), 0, Math.sin(a));
    if (id === 'computer') assert.equal(place.frontBearing, 0);
    for (const { frame, viewport } of [desktop, portrait, landscape]) {
      const anchor = new Vector3(x, height, z);
      if (id === 'teaching-two' && viewport.height > viewport.width)
        anchor.x = -108.5;
      const pose = landmarkPose(place, 'entrance', { anchor }, frame, viewport);
      const back = pose.position.clone().sub(anchor);
      assert.ok(back.y > 0 && back.setY(0).normalize().dot(outward) > 0.87, id);
      assertFramed(
        [-1, 1].flatMap((s) =>
          [-0.8, 0.8].map((dy) =>
            anchor
              .clone()
              .addScaledVector(across, s * 0.71)
              .add(new Vector3(0, dy, 0)),
          ),
        ),
        pose,
        frame,
        viewport,
        0,
        id,
      );
    }
  }
});
