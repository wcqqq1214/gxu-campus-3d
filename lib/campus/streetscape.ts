import { sprigMesh, sprayMaterial } from './sprays.ts';
import * as THREE from 'three';
import { asset } from './boot.ts';
import { fetchJson, type StreamAsset } from './streaming.ts';
import { disposeObject, freezeStaticTransforms } from './resources.ts';
import type { LayerKey } from './types.ts';
import type { createContextStyle } from './context-style.ts';
import { styleCanopy, canopyDepth } from './foliage.ts';
import {
  distantCrown,
  flowerBed,
  gateHeads,
  gateStandard,
  lampHead,
  lampPost,
  streetTree,
  shrubTwigs,
  vergeGrate,
} from './garden-geometry.ts';
import { createRoadLights } from './night.ts';
import { shuttle } from './shuttles.ts';
import { bicycle } from './bicycles.ts';
import { createFacadeFittings, type FacadePlan } from './facade-fittings.ts';
import {
  treeAppearance,
  treeCrownWidthFactor,
  treeRotation,
} from './vegetation.ts';

export interface StreetPlan {
  trees: number[][];
  beds: number[][];
  shrubs?: number[][];
  lamps: number[][];
  pits?: number[][];
  wells?: number[][];
  frontage?: number[][];
  drains?: number[][];
  cycles?: number[][];
  shuttles?: number[][];
  island?: number[][];
}

interface Placement {
  matrix: THREE.Matrix4;
  tint: THREE.Color;
  center: THREE.Vector3;
  mArr: readonly number[];
  cx: number;
  cy: number;
  cz: number;
  r: number;
  g: number;
  b: number;
}

interface StreetCell {
  sphere: THREE.Sphere;
  items: Placement[];
}

export function lightHeads(name: string) {
  if (name === 'gateStandards') return gateHeads;
  return name === 'lamps' || name === 'avenue' ? [lampHead] : [];
}
export function streetTemplates(plan: StreetPlan) {
  const transform = new THREE.Object3D();
  function place(
    e: number,
    n: number,
    z: number,
    angle: number,
    scale: number,
    slope: number,
    tint: THREE.Color,
    cross = 0,
  ) {
    transform.position.set(e, z, -n);
    transform.rotation.set(-Math.atan(cross), angle, slope, 'YXZ');
    transform.scale.setScalar(scale);
    transform.updateMatrix();
    const matrix = transform.matrix.clone();
    return {
      matrix,
      tint,
      center: transform.position.clone(),
      mArr: matrix.elements,
      cx: e,
      cy: z,
      cz: -n,
      r: tint.r,
      g: tint.g,
      b: tint.b,
    };
  }
  const trees: Placement[][] = [[], [], []],
    beds: Placement[][] = [[], []];
  const details = plan.pits?.map(([e, n, z, , , , h]) => [e, n, h, 0, z]) ?? [];
  for (const [e, n, h, kind, z] of [
    ...plan.trees,
    ...(plan.frontage ?? []),
    ...(plan.wells ?? []),
    ...details,
  ]) {
    const tint = new THREE.Color(...treeAppearance(e, n).tint);
    const tree = place(e, n, z, treeRotation(e, n), h / 9, 0, tint);
    const width = treeCrownWidthFactor(e, n);
    if (width !== 1) tree.matrix.scale(new THREE.Vector3(width, 1, width));
    trees[kind].push(tree);
  }
  for (const [e, n, z, angle, slope, kind] of plan.beds) {
    const tint = new THREE.Color(...treeAppearance(e, n).tint);
    beds[kind].push(place(e, n, z, angle, 1, Math.atan(slope), tint));
  }
  for (const [e, n, z, angle, grade, h] of plan.island ?? []) {
    const item = place(
      e,
      n,
      z,
      angle,
      h ? h / 9 : 1,
      Math.atan(grade),
      new THREE.Color(),
    );
    (h ? trees[2] : beds[0]).push(item);
  }
  const shrubs = (plan.shrubs ?? []).map(([e, n, z, radius, height, lime]) => {
    const colour = new THREE.Color(...treeAppearance(e, n).tint);
    if (lime) colour.multiply(new THREE.Color(1.43, 1.24, 0.8));
    const item = place(e, n, z, treeRotation(e, n), 1, 0, colour);
    item.matrix.scale(new THREE.Vector3(radius, height, radius));
    return item;
  });
  const bikes: Placement[][] = [[], [], [], [], []];
  for (const [e, n, z, angle, grade, kind] of plan.cycles ?? [])
    bikes[kind].push(
      place(e, n, z, angle, 1, Math.atan(grade), new THREE.Color()),
    );
  const carts: Placement[][] = [[], [], []];
  for (const [e, n, z, angle, grade, cross, kind] of plan.shuttles ?? [])
    carts[kind].push(
      place(e, n, z, angle, 1, Math.atan(grade), new THREE.Color(), cross),
    );
  const poles: Placement[][] = [[], [], []];
  const grate = ([e, n, z, angle, slope, cross]: number[]) =>
    place(e, n, z, angle, 1, Math.atan(slope), new THREE.Color(), cross);
  for (const [e, n, z, angle, kind = 0] of plan.lamps)
    poles[kind].push(place(e, n, z, angle, 1, 0, new THREE.Color()));
  return [
    ...carts.map((instances, i) => ({
      name: 'shuttle' + i,
      instances,
      build: (near: boolean) => shuttle(i, near),
      reach: 320,
      detail: 64,
    })),
    ...bikes.map((instances, i) => ({
      name: 'cycle' + i,
      instances,
      build: (near: boolean) => bicycle(i, near),
      reach: 165,
      detail: 40,
    })),
    {
      name: 'treeGrates',
      instances: plan.pits?.map(grate) ?? [],
      build: () => vergeGrate(true),
      reach: 125,
      detail: 0,
    },
    {
      name: 'drains',
      instances: plan.drains?.map(grate) ?? [],
      build: () => vergeGrate(false),
      reach: 130,
      detail: 0,
    },
    ...trees.map((instances, i) => ({
      name: ['shade', 'upright', 'palm'][i],
      instances,
      build: (near: boolean) => streetTree(i, near),
      reach: Infinity,
      detail: 155,
    })),
    {
      name: 'shrub',
      instances: shrubs,
      build: shrubTwigs,
      reach: 60,
      detail: 180,
    },
    ...beds.map((instances, i) => ({
      name: i ? 'bougainvillea' : 'hedge',
      instances,
      build: (near: boolean) => flowerBed(i === 1, near),
      reach: 530,
      detail: 85,
    })),
    {
      name: 'lamps',
      instances: poles[0],
      build: () => lampPost(false),
      reach: 1300,
      detail: 0,
    },
    {
      name: 'gateStandards',
      instances: poles[1],
      build: gateStandard,
      reach: 1700,
      detail: 0,
    },
    {
      name: 'avenue',
      instances: poles[2],
      build: () => lampPost(true),
      reach: 930,
      detail: 0,
    },
  ];
}

// Only submit the instances visible to this camera. Retain slots across
// consecutive frames: turning a corner normally changes just the two edges.
function pack(
  geometry: THREE.BufferGeometry,
  material: THREE.Material,
  capacity: number,
) {
  const mesh = new THREE.InstancedMesh(geometry, material, capacity);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const colors = new THREE.InstancedBufferAttribute(
    new Float32Array(capacity * 3),
    3,
  ).setUsage(THREE.DynamicDrawUsage);
  mesh.instanceColor = colors;
  mesh.frustumCulled = false;
  mesh.receiveShadow = mesh.castShadow = true;
  const dstMat = mesh.instanceMatrix.array as Float32Array;
  const dstCol = colors.array as Float32Array;
  const slots: Placement[] = [];
  let firstDirty = -1,
    count = 0;
  return {
    mesh,
    add(entry: Placement) {
      if (slots[count] !== entry) {
        slots[count] = entry;
        dstMat.set(entry.mArr, count * 16);
        const c3 = count * 3;
        dstCol[c3] = entry.r;
        dstCol[c3 + 1] = entry.g;
        dstCol[c3 + 2] = entry.b;
        if (firstDirty < 0) firstDirty = count;
      }
      count++;
    },
    publish() {
      mesh.visible = count > 0;
      mesh.count = count;
      if (firstDirty >= 0) {
        mesh.instanceMatrix.clearUpdateRanges();
        mesh.instanceMatrix.addUpdateRange(
          firstDirty * 16,
          (count - firstDirty) * 16,
        );
        mesh.instanceMatrix.needsUpdate = true;
        colors.clearUpdateRanges();
        colors.addUpdateRange(firstDirty * 3, (count - firstDirty) * 3);
        colors.needsUpdate = true;
      }
      firstDirty = -1;
      count = 0;
    },
  };
}

function buildStreetCells(instances: Placement[]): StreetCell[] {
  const cellSize = 200;
  const buckets = new Map<string, Placement[]>();
  for (let i = 0; i < instances.length; i++) {
    const item = instances[i];
    const key = `${Math.floor(item.cx / cellSize)},${Math.floor(item.cz / cellSize)}`;
    let list = buckets.get(key);
    if (!list) {
      list = [];
      buckets.set(key, list);
    }
    list.push(item);
  }
  const cells: StreetCell[] = [];
  const box = new THREE.Box3();
  const pt = new THREE.Vector3();
  for (const items of buckets.values()) {
    box.makeEmpty();
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      box.expandByPoint(pt.set(it.cx, it.cy, it.cz));
    }
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    sphere.radius += 25;
    cells.push({ sphere, items });
  }
  return cells;
}

export function createStreetscape(
  scene: THREE.Scene,
  plan: StreetPlan,
  style: ReturnType<typeof createContextStyle>,
) {
  const garden = new THREE.Group(),
    posts = new THREE.Group();
  garden.name = 'roadside-planting';
  posts.name = 'avenue-lights';
  scene.add(garden, posts);
  const foliage = new THREE.MeshStandardMaterial({
    name: 'treeCanopy',
    vertexColors: true,
    roughness: 0.94,
    side: THREE.DoubleSide,
  });
  // Palm pinnae have real gaps and pointed tips. Dithering those faces as
  // broadleaf clumps would punch holes through the leaflets and their ribs.
  const palm = foliage.clone();
  styleCanopy(foliage, style.foliage);
  const depth = canopyDepth(style.foliage);
  const leaves = sprayMaterial();
  const heads: THREE.Vector3[] = [];
  const templates = streetTemplates(plan);
  const batches = templates
    .filter((t) => t.instances.length)
    .map(({ name, build, instances, reach, detail }) => {
      const light =
        name === 'lamps' || name === 'gateStandards' || name === 'avenue';
      const fixture =
        light ||
        name === 'drains' ||
        name.startsWith('cycle') ||
        name.startsWith('shuttle');
      const material =
        fixture || name === 'treeGrates'
          ? new THREE.MeshStandardMaterial({
              name: 'streetPost',
              vertexColors: true,
              metalness: 0.25,
              roughness: 0.55,
              side: THREE.DoubleSide,
            })
          : name === 'palm'
            ? palm
            : foliage;
      const root = fixture ? posts : garden;
      const far = pack(build(false), material, instances.length);
      far.mesh.name = name + '-far';
      root.add(far.mesh);
      const distant = ['shade', 'upright'].includes(name)
        ? pack(distantCrown(name === 'upright'), material, instances.length)
        : null;
      if (distant) {
        distant.mesh.name = name + '-distant';
        root.add(distant.mesh);
      }
      const near = detail
        ? pack(build(true), material, instances.length)
        : null;
      if (name === 'shade' || name === 'upright') {
        for (const model of [near, far, distant])
          if (model) model.mesh.customDepthMaterial = depth;
      }
      const sprays = near && sprigMesh(near.mesh.geometry, name);
      const detailLeaves = sprays && new THREE.InstancedMesh(sprays, leaves, 0);
      if (near && detailLeaves) {
        detailLeaves.name = name + '-sprigs';
        detailLeaves.instanceMatrix = near.mesh.instanceMatrix;
        detailLeaves.instanceColor = near.mesh.instanceColor;
        detailLeaves.frustumCulled = false;
        detailLeaves.receiveShadow = true;
        root.add(detailLeaves);
      }
      if (near) {
        near.mesh.name = name + '-near';
        root.add(near.mesh);
      }
      if (light) {
        const bulbs = lightHeads(name);
        for (const p of instances)
          for (const bulb of bulbs)
            heads.push(new THREE.Vector3(...bulb).applyMatrix4(p.matrix));
      }
      return {
        root,
        cells: buildStreetCells(instances),
        far,
        distant,
        near,
        detailLeaves,
        range: reach * reach,
        reach,
        detail: detail * detail,
      };
    });
  const points = createRoadLights(heads);
  posts.add(points);
  style.setStreetTrees([
    ...plan.trees,
    ...(plan.frontage ?? []),
    ...(plan.wells ?? []),
    ...(plan.pits ?? []).map(([x, n, , , , , h]) => [x, n, h]),
  ]);
  const frustum = new THREE.Frustum(),
    matrix = new THREE.Matrix4();
  return {
    sync(
      vegetation: boolean,
      roads: boolean,
      night: boolean,
      pixelRatio: number,
    ) {
      garden.visible = vegetation;
      posts.visible = roads;
      points.visible = night && roads;
      points.material.uniforms.pixelRatio.value = pixelRatio;
      style.setRoadLights(points);
    },
    prepare(camera: THREE.PerspectiveCamera, level: number) {
      camera.updateMatrixWorld();
      frustum.setFromProjectionMatrix(
        matrix.multiplyMatrices(
          camera.projectionMatrix,
          camera.matrixWorldInverse,
        ),
      );
      // Keep trees just off screen in the local sun-shadow pass.
      const radius = level === 0 ? 25 : 15;
      const quality = [1, 0.48, 0.12][level];
      const canopyRange = [705, 480, 315][level] ** 2;
      const ex = camera.position.x,
        ey = camera.position.y,
        ez = camera.position.z;
      const p0 = frustum.planes[0],
        p1 = frustum.planes[1],
        p2 = frustum.planes[2],
        p3 = frustum.planes[3],
        p4 = frustum.planes[4],
        p5 = frustum.planes[5];
      const p0x = p0.normal.x, p0y = p0.normal.y, p0z = p0.normal.z, p0w = p0.constant;
      const p1x = p1.normal.x, p1y = p1.normal.y, p1z = p1.normal.z, p1w = p1.constant;
      const p2x = p2.normal.x, p2y = p2.normal.y, p2z = p2.normal.z, p2w = p2.constant;
      const p3x = p3.normal.x, p3y = p3.normal.y, p3z = p3.normal.z, p3w = p3.constant;
      const p4x = p4.normal.x, p4y = p4.normal.y, p4z = p4.normal.z, p4w = p4.constant;
      const p5x = p5.normal.x, p5y = p5.normal.y, p5z = p5.normal.z, p5w = p5.constant;
      for (let b = 0; b < batches.length; b++) {
        const {
          root,
          cells,
          far,
          distant,
          near,
          range,
          reach,
          detail,
          detailLeaves,
        } = batches[b];
        if (!root.visible) continue;
        const nearLimit = detail * quality;
        for (let c = 0; c < cells.length; c++) {
          const cell = cells[c];
          const cs = cell.sphere;
          const scx = cs.center.x,
            scy = cs.center.y,
            scz = cs.center.z,
            sr = cs.radius;
          if (reach < Infinity) {
            const dx = scx - ex,
              dy = scy - ey,
              dz = scz - ez;
            const maxR = reach + sr;
            if (dx * dx + dy * dy + dz * dz > maxR * maxR) continue;
          }
          const d0 = p0x * scx + p0y * scy + p0z * scz + p0w;
          if (d0 < -sr) continue;
          const d1 = p1x * scx + p1y * scy + p1z * scz + p1w;
          if (d1 < -sr) continue;
          const d2 = p2x * scx + p2y * scy + p2z * scz + p2w;
          if (d2 < -sr) continue;
          const d3 = p3x * scx + p3y * scy + p3z * scz + p3w;
          if (d3 < -sr) continue;
          const d4 = p4x * scx + p4y * scy + p4z * scz + p4w;
          if (d4 < -sr) continue;
          const d5 = p5x * scx + p5y * scy + p5z * scz + p5w;
          if (d5 < -sr) continue;
          const inside =
            d0 >= sr &&
            d1 >= sr &&
            d2 >= sr &&
            d3 >= sr &&
            d4 >= sr &&
            d5 >= sr;
          const items = cell.items;
          for (let i = 0; i < items.length; i++) {
            const item = items[i];
            const ix = item.cx,
              iy = item.cy,
              iz = item.cz;
            const dx = ix - ex,
              dy = iy - ey,
              dz = iz - ez;
            const d = dx * dx + dy * dy + dz * dz;
            if (d > range) continue;
            if (
              !inside &&
              (p0x * ix + p0y * iy + p0z * iz + p0w < -radius ||
                p1x * ix + p1y * iy + p1z * iz + p1w < -radius ||
                p2x * ix + p2y * iy + p2z * iz + p2w < -radius ||
                p3x * ix + p3y * iy + p3z * iz + p3w < -radius ||
                p4x * ix + p4y * iy + p4z * iz + p4w < -radius ||
                p5x * ix + p5y * iy + p5z * iz + p5w < -radius)
            )
              continue;
            if (near && d < nearLimit) near.add(item);
            else if (distant && d > canopyRange) distant.add(item);
            else far.add(item);
          }
        }
        far.publish();
        distant?.publish();
        near?.publish();
        if (detailLeaves && near) {
          detailLeaves.count = near.mesh.count;
          detailLeaves.visible = near.mesh.visible;
        }
      }
    },
  };
}

export function streetLayer(
  scene: THREE.Scene,
  style: ReturnType<typeof createContextStyle>,
  signal: AbortSignal,
  ready: () => void,
) {
  let current: ReturnType<typeof createStreetscape> | undefined;
  let details: THREE.Group | undefined;
  let fittings: ReturnType<typeof createFacadeFittings> | undefined;
  const pending = new Set<string>(),
    failed = new Set<string>();
  async function request(label: string, build: () => Promise<void>) {
    if (signal.aborted || pending.has(label)) return;
    pending.add(label);
    failed.delete(label);
    try {
      await build();
    } catch (error) {
      if (!signal.aborted) {
        failed.add(label);
        console.warn(label + '载入失败', error);
      }
    } finally {
      pending.delete(label);
      if (!signal.aborted) ready();
    }
  }
  return {
    get pending() {
      return pending.size > 0;
    },
    get failed() {
      return failed.size > 0;
    },
    get fittings() {
      return fittings;
    },
    get current() {
      return current;
    },
    showDetails(layers: Record<LayerKey, boolean>) {
      if (fittings) fittings.group.visible = layers.buildings;
      // Every standalone site or batch belongs to just one switchable layer.
      // Visibility inside a batch is evaluated for each camera.
      for (const item of details?.children ?? []) {
        item.visible = layers[item.userData.layer as LayerKey];
      }
    },
    async loadPlanting() {
      if (current) return;
      await request('街景补充层', async () => {
        const plan = await fetchJson<StreetPlan>(
          asset('data/streetscape.json'),
          signal,
        );
        if (signal.aborted) return;
        current = createStreetscape(scene, plan, style);
      });
    },
    loadDetails(
      assetInfo: StreamAsset | undefined,
      load: (a: StreamAsset, key: string) => Promise<{ scene: THREE.Group }>,
    ) {
      if (assetInfo && !details)
        void request('建筑与运动场构件', async () => {
          const { scene: root } = await load(assetInfo, 'campus-fitments');
          if (signal.aborted) {
            disposeObject(root);
            return;
          }
          freezeStaticTransforms(root);
          details = root;
          scene.add(root);
        });
      if (!fittings)
        void request('校舍门窗', async () => {
          const plan = await fetchJson<FacadePlan>(
            asset('data/facade-fittings.json'),
            signal,
          );
          if (signal.aborted) return;
          fittings = createFacadeFittings(plan);
          scene.add(fittings.group);
        });
    },
  };
}
