import { strict as assert } from 'node:assert';
import test from 'node:test';
import * as T from 'three';
import {
  batchBaseCampus,
  batchCampusFitments,
  batchDetailModel,
} from '../lib/campus/campus-batching.ts';
import { roadTiles } from '../lib/campus/road-tiles.ts';
import { createLake, mirrorView } from '../lib/campus/lake.ts';
import { disposeObject } from '../lib/campus/resources.ts';

function straight() {
  const g = new T.PlaneGeometry(640, 12, 100, 26).rotateX(-Math.PI / 2);
  g.setAttribute(
    'color',
    new T.Uint8BufferAttribute(
      Array.from(
        { length: 3 * g.attributes.position.count },
        (_, i) => i % 251,
      ),
      3,
      true,
    ),
  );
  g.computeBoundingBox();
  return g;
}

function faces(geometries) {
  const out = [];
  for (const g of geometries) {
    const { position, normal, uv, color } = g.attributes;
    assert.ok(color.normalized && color.array instanceof Uint8Array);
    const rows = Array.from({ length: position.count }, (_, k) =>
      [position, normal, uv, color]
        .flatMap((a) =>
          Array.from(a.array.subarray(a.itemSize * k, a.itemSize * (k + 1))),
        )
        .join(','),
    );
    for (let i = 0; i < g.index.count; i += 3) {
      out.push([0, 1, 2].map((j) => rows[g.index.getX(i + j)]).join('/'));
    }
  }
  return out.sort();
}

test('道路分块保留每个三角形的绕序、法线、UV 和归一化颜色，跨区面只画一次', () => {
  const g = straight(),
    before = faces([g]);
  const parts = roadTiles(g);
  assert.ok(parts.length >= 4);
  assert.deepEqual(faces(parts), before);
  assert.deepEqual(faces([g]), before);
  for (const p of parts) {
    p.computeBoundingBox();
    assert.ok(p.boundingBox.getSize(new T.Vector3()).x < 159);
    p.dispose();
  }
  g.dispose();
});

test('多重绘制分块随原道路图层显隐，阴影和主视图按各自范围筛选，不支持的设备保持合批', async () => {
  for (const spatialRoads of [false, true]) {
    const root = new T.Group(),
      surface = new T.MeshStandardMaterial({
        name: 'road',
        vertexColors: true,
      });
    const owners = [0, 1].map((i) => {
      const owner = new T.Group();
      owner.userData.layer = 'roads';
      const m = new T.Mesh(straight().translate(0, 0, -32 - i * 400), surface);
      m.receiveShadow = m.castShadow = true;
      owner.add(m);
      root.add(owner);
      return owner;
    });
    const controller = await batchBaseCampus(root, {
      spatialRoads,
      nightStyle: {},
      night: () => false,
    });
    assert.equal(controller.meshes.length, 1);
    const batch = controller.meshes[0];
    assert.ok(batch.castShadow && batch.receiveShadow);
    assert.equal(batch.geometry.index.count, 31200);
    assert.equal(batch.instanceCount > 2, spatialRoads);
    const count = () =>
      Array.from({ length: batch.instanceCount }, (_, i) =>
        batch.getVisibleAt(i) ? batch.getGeometryRangeAt(i).count : 0,
      ).reduce((a, b) => a + b, 0);
    owners[0].visible = false;
    controller.syncVisibility();
    assert.equal(count(), 15600);
    owners[0].visible = true;
    controller.syncVisibility();
    assert.equal(count(), 31200);
    const draw = (x) => {
      const camera = new T.OrthographicCamera(-18, 18, 12, -12, 0.1, 100);
      camera.position.set(x, 6, 0);
      camera.updateMatrixWorld();
      const list = Array.from({ length: batch.instanceCount }, (_, index) => ({
        ...batch.getGeometryRangeAt(index),
        index,
        z: 1,
      }));
      batch.customSort(list, camera);
      return list.map((item) => item.index);
    };
    const left = draw(-211),
      right = draw(211);
    assert.ok(left.length && right.length);
    if (spatialRoads) assert.ok(left.every((i) => !right.includes(i)));
    assert.deepEqual(draw(500), []);
    assert.deepEqual(draw(-211), left);
    disposeObject(root);
  }
});

function lakeFixture(t) {
  const root = new T.Group(),
    scene = new T.Scene();
  const surface = new T.Mesh(
    new T.PlaneGeometry(12, 8).rotateX(-Math.PI / 2),
    new T.MeshStandardMaterial({ name: 'water' }),
  );
  scene.add(root, surface);
  const tile = new T.Texture(),
    lake = createLake(tile, root);
  scene.updateMatrixWorld();
  lake.attach(scene);
  const eye = new T.PerspectiveCamera(41, 1.7, 0.35, 900);
  eye.position.set(0, 6, 26);
  eye.lookAt(0, 0, 0);
  const wall = (width = 24, x = 0, z = 12) => {
    const mesh = new T.Mesh(
      new T.PlaneGeometry(width, 14).translate(x, 5, z),
      new T.MeshStandardMaterial({ side: T.DoubleSide }),
    );
    root.add(mesh);
    return mesh;
  };
  function draw() {
    let result = null,
      active = null,
      prepared;
    scene.updateMatrixWorld();
    lake.render(
      {
        setRenderTarget(value) {
          active = value;
        },
        getRenderTarget() {
          return active;
        },
        render(s, camera) {
          assert.equal(s, scene);
          assert.equal(prepared, camera);
          assert.ok(
            active.scissorTest && active.scissor.equals(active.viewport),
          );
          result = {
            camera: camera.clone(),
            viewport: active.viewport.clone(),
            w: active.width,
            h: active.height,
          };
        },
      },
      scene,
      eye,
      true,
      (mirror) => {
        prepared = mirror;
      },
    );
    assert.equal(Boolean(result), !!prepared);
    assert.equal(active, null);
    return result;
  }
  t.after(() => {
    lake.dispose();
    tile.dispose();
    disposeObject(scene);
  });
  return { root, eye, draw, wall };
}

test('只有完整、可见且位于眼前的实墙才遮挡整片湖面', (t) => {
  const { root, eye, draw, wall } = lakeFixture(t);
  assert.ok(draw());
  const full = wall();
  assert.equal(draw(), null);
  root.visible = false;
  assert.ok(draw());
  root.visible = true;
  full.visible = false;
  assert.ok(draw());
  full.visible = true;
  full.material.transparent = true;
  assert.ok(draw());
  full.material.transparent = false;
  full.geometry.setDrawRange(0, 3);
  assert.ok(draw());
  full.geometry.setDrawRange(0, Infinity);
  full.position.x = 50;
  assert.ok(draw());
  full.position.x = 0;
  eye.near = 15;
  eye.updateProjectionMatrix();
  assert.ok(draw());
  eye.near = 0.35;
  eye.updateProjectionMatrix();
  assert.equal(draw(), null);
  full.visible = false;
  wall(14, -7.2);
  wall(14, 7.2);
  assert.ok(draw());
  wall(30, 0, -8);
  assert.ok(draw());
});

test('分区的挡水墙仍能遮挡湖面，隐藏或移动一块会重新检查倒影', (t) => {
  const { root, wall, draw } = lakeFixture(t);
  wall();
  root.add(
    new T.Mesh(
      straight().translate(0, -400, -230),
      new T.MeshStandardMaterial({ side: T.DoubleSide }),
    ),
  );
  assert.equal(draw(), null);
  batchDetailModel(root, { nightStyle: {}, night: () => false, spatial: true });
  const batch = root.children.find((c) => c instanceof T.BatchedMesh);
  assert.ok(batch && batch.instanceCount > 2);
  // The two halves of this rectangle fall into different tiles.
  const blocks = [];
  for (let i = 0; i < batch.instanceCount; i++) {
    if (batch.getBoundingBoxAt(i, new T.Box3()).max.y > 0) blocks.push(i);
  }
  assert.equal(blocks.length, 2);
  assert.equal(draw(), null);
  batch.setVisibleAt(blocks[0], false);
  assert.ok(draw());
  batch.setVisibleAt(blocks[0], true);
  batch.setMatrixAt(blocks[1], new T.Matrix4().makeTranslation(40, 0, 0));
  assert.ok(draw());
  batch.setMatrixAt(blocks[1], new T.Matrix4());
  assert.equal(draw(), null);
  batch.visible = false;
  assert.ok(draw());
});

test('合并后的整段校园路缘仍能按视锥截取，开关保持同步', async (t) => {
  const root = new T.Group(),
    walk = new T.Group();
  walk.name = 'static-road-surfaces';
  walk.userData.layer = 'roads';
  const curb = new T.MeshStandardMaterial({ name: 'curb' });
  curb.onBeforeCompile = () => {};
  const g = straight();
  const reference = faces([g]);
  walk.add(new T.Mesh(g, curb));
  root.add(walk);
  t.after(() => disposeObject(root));
  const controls = await batchBaseCampus(root, {
    spatialRoads: true,
    nightStyle: {},
    night: () => false,
  });
  assert.equal(controls.meshes.length, 1);
  const [batch] = controls.meshes;
  assert.ok(batch.instanceCount >= 4);
  assert.equal(batch.material, curb);
  assert.deepEqual(faces([batch.geometry]), reference);
  for (const show of [false, true]) {
    walk.visible = show;
    controls.syncVisibility();
    for (let i = 0; i < batch.instanceCount; i++)
      assert.equal(batch.getVisibleAt(i), show);
  }
});

test('地标构件保留位置、独立图层和专用材质，颜色及法线按归一化精度还原', async (t) => {
  for (const multi of [false, true]) {
    const root = new T.Group();
    t.after(() => disposeObject(root));
    const material = new T.MeshStandardMaterial({
      vertexColors: true,
      side: T.DoubleSide,
    });
    const base = new T.PlaneGeometry(1, 2).rotateY(0.255);
    const seed = [0.051, 0.963, 0.312];
    base.setAttribute(
      'color',
      new T.Float32BufferAttribute(Array(4).fill(seed).flat(), 3),
    );
    const create = (layer, x, m = material) => {
      const mesh = new T.Mesh(base.clone().translate(x, 1.01, -7.41), m);
      mesh.userData = { GXU_Fitment: 'test-' + x, layer };
      mesh.castShadow = mesh.receiveShadow = true;
      root.add(mesh);
      return mesh;
    };
    const sites = [-82, 0, 81].map((x) => create('roads', x));
    const before = sites.flatMap((o) =>
      Array.from(o.geometry.attributes.position.array),
    );
    const special = create('roads', 10, material.clone());
    special.material.aoMap = new T.Texture();
    const doors = create('buildings', 11);
    const hdr = create('vegetation', 13);
    hdr.geometry.attributes.color.setX(2, 1.41);
    const skip = create('roads', 32);
    skip.position.y = 1;
    const removed = await batchCampusFitments(root, multi, async () => {});
    assert.equal(removed, multi ? 2 : 0);
    for (const child of [special, doors, hdr, skip])
      assert.ok(root.children.includes(child));
    assert.equal(hdr.geometry.attributes.color.getX(2), Math.fround(1.41));
    const batch = root.children.find((c) => c instanceof T.BatchedMesh);
    assert.equal(Boolean(batch), multi);
    const parts = batch ? [batch] : sites;
    assert.deepEqual(
      parts.flatMap((o) => Array.from(o.geometry.attributes.position.array)),
      before,
    );
    for (const child of parts) {
      assert.equal(child.userData.layer, 'roads');
      assert.equal(child.material, material);
      assert.ok(child.castShadow && child.receiveShadow);
      const { color, normal } = child.geometry.attributes;
      assert.ok(color.normalized && color.array instanceof Uint16Array);
      assert.ok(normal.normalized && normal.array instanceof Int16Array);
      for (let i = 0; i < color.count; i++) {
        assert.ok(Math.abs(color.getX(i) - seed[0]) < 1 / 65535);
        assert.ok(Math.abs(normal.getX(i) - Math.sin(0.255)) < 1 / 32767);
      }
    }
    base.dispose();
  }
});

test('倒影裁切保留偏轴投影每个采样点及最大水波扰动，不改变原反射的像素坐标', (t) => {
  const { eye, draw } = lakeFixture(t);
  for (const offset of [0, -110, 124, 0]) {
    eye.setViewOffset(1272, 748, offset, 52, 1272, 748);
    const { camera, viewport: v, w, h } = draw();
    const ref = new T.PerspectiveCamera();
    mirrorView(eye, ref, 0);
    camera.updateMatrixWorld();
    assert.ok(v.z < w && v.w < h);
    for (const x of [-6, 0, 6])
      for (const z of [-4, 0, 4]) {
        const p = new T.Vector3(x, 0, z),
          q = p.clone().project(camera),
          old = p.project(ref);
        const u = (old.x + 1) * w * 0.5,
          b = (old.y + 1) * h * 0.5;
        assert.ok(Math.abs(v.x + (q.x + 1) * v.z * 0.5 - u) < 1e-6);
        assert.ok(Math.abs(v.y + (q.y + 1) * v.w * 0.5 - b) < 1e-6);
        assert.ok(u >= v.x + w * 0.0127 + 1 && u <= v.x + v.z - w * 0.0127 - 1);
        assert.ok(
          b >= v.y + h * 0.03302 + 1 && b <= v.y + v.w - h * 0.03302 - 1,
        );
      }
  }
});
