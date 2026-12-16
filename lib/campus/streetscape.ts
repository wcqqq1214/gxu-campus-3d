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
    return {
      matrix: transform.matrix.clone(),
      tint,
      center: transform.position.clone(),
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
  mesh.instanceColor = new THREE.InstancedBufferAttribute(
    new Float32Array(capacity * 3),
    3,
  ).setUsage(THREE.DynamicDrawUsage);
  mesh.frustumCulled = false;
  mesh.receiveShadow = mesh.castShadow = true;
  const slots: Placement[] = [];
  let changed = false,
    count = 0;
  return {
    mesh,
    add(entry: Placement) {
      if (slots[count] !== entry) {
        slots[count] = entry;
        mesh.setMatrixAt(count, entry.matrix);
        mesh.setColorAt(count, entry.tint);
        changed = true;
      }
      count++;
    },
    publish() {
      mesh.visible = count > 0;
      mesh.count = count;
      if (changed) {
        for (const attr of [mesh.instanceMatrix, mesh.instanceColor!]) {
          attr.clearUpdateRanges();
          attr.addUpdateRange(0, count * attr.itemSize);
          attr.needsUpdate = true;
        }
      }
      changed = false;
      count = 0;
    },
  };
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
        instances,
        far,
        distant,
        near,
        detailLeaves,
        range: reach * reach,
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
    matrix = new THREE.Matrix4(),
    footprint = new THREE.Sphere();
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
      footprint.radius = level === 0 ? 25 : 15;
      const quality = [1, 0.48, 0.12][level];
      const canopyRange = [705, 480, 315][level] ** 2;
      for (const {
        root,
        instances,
        far,
        distant,
        near,
        range,
        detail,
        detailLeaves,
      } of batches) {
        if (!root.visible) continue;
        for (const item of instances) {
          footprint.center.copy(item.center);
          const d = item.center.distanceToSquared(camera.position);
          if (d > range || !frustum.intersectsSphere(footprint)) continue;
          if (near && d < detail * quality) near.add(item);
          else if (distant && d > canopyRange) distant.add(item);
          else far.add(item);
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
