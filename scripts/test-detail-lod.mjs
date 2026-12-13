import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { setImmediate } from 'node:timers/promises';
import test from 'node:test';
import {
  BoxGeometry,
  Group,
  Mesh,
  MeshStandardMaterial,
  Scene,
  Vector3,
} from 'three';
import { overviewPose } from '../lib/campus/camera.ts';
import { qualityProfile } from '../lib/campus/quality.ts';
import { createDetailStreaming } from '../lib/campus/scene-details.ts';
import { createSceneTrees } from '../lib/campus/scene-trees.ts';
import { DEFAULT_LAYERS } from '../lib/campus/types.ts';

const data = async (name) =>
  JSON.parse(
    await readFile(
      new URL('../public/data/' + name + '.json', import.meta.url),
    ),
  );
const [manifest, landmarks, buildings] = await Promise.all([
  data('models'),
  data('landmarks'),
  data('buildings'),
]);
const fine = qualityProfile('fine', false, false, 0);

function streamView(t, view) {
  const requests = [];
  const details = createDetailStreaming({
    scene: new Scene(),
    root: new Group(),
    layers: DEFAULT_LAYERS,
    landmarks,
    buildings,
    // All layers are enabled in this scenario.
    detailLayer: () => 'buildings',
    view: () => view,
    load: async (_asset, key) => {
      requests.push(key);
      return { scene: new Group() };
    },
    nearTrees: () =>
      requests.includes('trees-near')
        ? undefined
        : async () => {
            requests.push('trees-near');
          },
    onAttached() {},
    onReleased() {},
    onSettled() {},
    onReconciled() {},
    onFailed() {},
  });
  t.after(() => details.dispose());
  return { details, requests };
}

test('全景不取近档，保留侧栏选中平移后按实际目标加载，再回全景不增加请求', async (t) => {
  const viewport = { width: 1440, height: 900 };
  const overview = overviewPose(
    null,
    { ...viewport, left: 0, top: 0 },
    viewport,
  );
  const view = {
    manifest,
    ready: true,
    selected: null,
    subjectPivot: false,
    profile: fine,
    target: overview.target.clone(),
    camera: overview.position.clone(),
  };
  const { details, requests } = streamView(t, view);
  async function settle() {
    details.reconcile();
    await setImmediate();
    assert.equal(details.queued, 0);
  }
  async function lookAt([x, north], distance) {
    view.target.set(x, 10, -north);
    view.camera.copy(view.target);
    view.camera.y += distance;
    await settle();
  }
  const center = (id) => landmarks.find((place) => place.id === id).center;
  await settle();
  assert.deepEqual(requests, []);
  await lookAt(center('library'), 1350);
  assert.ok(details.isWanted('landmark-library'));
  assert.ok(requests.includes('trees-near'));

  view.profile = qualityProfile('auto', false, false, 1);
  view.selected = 'library';
  view.subjectPivot = true;
  await lookAt(center('library'), 2000);
  assert.ok(details.isWanted('landmark-library'));
  await lookAt(center('time-gate'), 1300);
  assert.ok(details.isWanted('landmark-library'));
  assert.ok(details.isWanted('landmark-time-gate'));
  view.subjectPivot = false;
  await lookAt(center('time-gate'), 1300);
  assert.equal(details.isWanted('landmark-library'), false);
  assert.ok(details.loaded.has('landmark-time-gate'));
  const local = [...details.loaded.keys()];
  assert.ok(local.some((key) => key.startsWith('chunk-')));
  assert.ok(local.some((key) => key.startsWith('infra-')));

  const bank = manifest.sports.find(
    (asset) => asset.id === 'basketball-bank-east',
  );
  const [west, south, , north] = bank.bounds;
  await lookAt([west - 160, (south + north) / 2], 550);
  assert.ok(details.isWanted(bank.id));

  view.profile = fine;
  view.selected = null;
  view.target.copy(overview.target);
  view.camera.copy(overview.position);
  const before = requests.length;
  await settle();
  assert.equal(details.isWanted(bank.id), false);
  view.profile = qualityProfile('smooth', false, false, 0);
  await lookAt(center('library'), 500);
  assert.equal(requests.length, before);
  assert.equal(details.loaded.size, 0);
});

test('镜头对准的球场和楼块优先于侧方地标，手选支点或飞行仍优先', (t) => {
  const court = {
    x: -419.1,
    north: -438.75,
    first: 'basketball-bank-897194442',
  };
  const hall = { ...court, selected: 'huixue' };
  const building = {
    x: 350.77,
    north: 208.7,
    compact: true,
    first: 'chunk-p0-p0',
  };
  for (const pose of [
    { ...court, x: -449, north: -439 },
    hall,
    { ...hall, subjectPivot: true, first: 'landmark-huixue' },
    { ...hall, focusing: true, first: 'landmark-huixue' },
    building,
    { ...building, selected: 'student-center' },
  ]) {
    const { details, requests } = streamView(t, {
      ready: true,
      manifest,
      selected: pose.selected ?? null,
      subjectPivot: Boolean(pose.subjectPivot),
      profile: pose.compact
        ? qualityProfile('fine', true, false, 1)
        : qualityProfile('auto', false, false, 1),
      target: new Vector3(pose.x, 4, -pose.north),
      camera: new Vector3(pose.x, 224, -pose.north),
    });
    details.reconcile(pose.focusing);
    assert.equal(requests[0], pose.first);
  }
});

test('700 米处的树木分区显示近模板，远处分区使用远模板', async (t) => {
  const scene = new Scene();
  const trees = createSceneTrees({
    scene,
    lifetime: new AbortController().signal,
    nightStyle: { apply() {} },
    night: () => false,
    load: async () => {
      const template = new Mesh(new BoxGeometry(), new MeshStandardMaterial());
      template.userData.template = 0;
      return { scene: new Group().add(template) };
    },
    onLoaded() {},
    onSettled() {},
  });
  t.mock.method(globalThis, 'fetch', async () =>
    Response.json([
      [0, 0, 8, 0, 0],
      [1350, 0, 8, 0, 0],
    ]),
  );
  await trees.load(manifest);
  await trees.nearLoader(manifest)(new AbortController().signal);
  trees.updateLOD(new Vector3(0, 700, 0), fine.detailRanges.treeSector);
  const sectors = scene
    .getObjectByName('vegetation')
    .children.filter((o) => o.visible);
  assert.ok(sectors.length > 0 && sectors.every((o) => o.geometry.index !== null));
  assert.deepEqual(
    Object.fromEntries(sectors.map((o) => [o.userData.sector, o.userData.lod])),
    { '0,0': 1, '3,0': 0 },
  );
});
