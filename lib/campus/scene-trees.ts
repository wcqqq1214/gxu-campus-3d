import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { branchDetail } from './crown-detail.ts';
import { sprayMaterial } from './sprays.ts';
import { shapeCrown, styleCanopy, canopyDepth } from './foliage.ts';
import { asset, type ModelManifest } from './boot.ts';
import type { createNightStyle } from './night';
import { disposeObject, freezeStaticTransforms } from './resources.ts';
import { fetchJson, type StreamAsset } from './streaming.ts';
import {
  orderTreeGroup,
  treeAppearance,
  treeCrownWidthFactor,
  treeInstanceCounts,
  treeElevation,
  treeRotation,
  type TreeTerrain,
} from './vegetation.ts';

// Camera-specific layers reserve separate instance lists for the main
// view and the visible part of the lake. The sun stays on layer zero.
const mainCrowns = 1,
  waterCrowns = 2;
const sectorBounds = new WeakMap<THREE.InstancedMesh, THREE.Sphere[]>();
type InView = (sphere: THREE.Sphere) => boolean;
function visibleBatch(
  sectors: THREE.InstancedMesh[],
  geometry = sectors[0].geometry,
  material = sectors[0].material,
  castersOnly = false,
) {
  const capacity = sectors.reduce(
    (sum, sector) => sum + sector.instanceMatrix.count,
    0,
  );
  const mesh = new THREE.InstancedMesh(geometry, material, capacity);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const colors = new THREE.InstancedBufferAttribute(
    new Float32Array(capacity * 3),
    3,
  );
  mesh.instanceColor = colors.setUsage(THREE.DynamicDrawUsage);
  mesh.receiveShadow = !castersOnly;
  mesh.castShadow = castersOnly;
  let casterCount = 0;
  if (castersOnly) {
    mesh.customDepthMaterial = sectors[0].customDepthMaterial;
    // Submit these matrices only to the sun. The regular render path
    // skips zero-instance meshes, including subsequent postprocessing.
    mesh.onBeforeShadow = () => {
      mesh.count = casterCount;
    };
    mesh.onAfterShadow = () => {
      mesh.count = 0;
    };
  }
  mesh.visible = false;
  mesh.boundingSphere = new THREE.Sphere();
  const matrix = new THREE.Matrix4();
  const sources = sectors.map((sector) => {
    mesh.boundingSphere!.union(sector.boundingSphere!);
    const bounds =
      sectorBounds.get(sector) ??
      Array.from({ length: sector.instanceMatrix.count }, (_, i) => {
        sector.getMatrixAt(i, matrix);
        return sector.geometry.boundingSphere!.clone().applyMatrix4(matrix);
      });
    sectorBounds.set(sector, bounds);
    return { sector, bounds };
  });
  const attributes = [mesh.instanceMatrix, colors];
  const slots: THREE.Sphere[] = [];
  function update(inView: InView, eye?: THREE.Vector3) {
    let count = 0;
    let changed = false;
    for (const { sector, bounds } of sources) {
      if (!sector.visible) continue;
      if (!inView(sector.boundingSphere!)) continue;
      for (let i = 0; i < sector.count; i++) {
        const bound = bounds[i];
        if (eye && eye.distanceToSquared(bound.center) > 112 ** 2) continue;
        if (!inView(bound)) continue;
        if (slots[count] !== bound) {
          mesh.instanceMatrix.copyAt(count, sector.instanceMatrix, i);
          colors.copyAt(count, sector.instanceColor!, i);
          slots[count] = bound;
          changed = true;
        }
        count++;
      }
    }
    mesh.visible = count > 0;
    casterCount = count;
    mesh.count = castersOnly ? 0 : count;
    if (!changed) return;
    for (const attribute of attributes) {
      attribute.clearUpdateRanges();
      attribute.addUpdateRange(0, count * attribute.itemSize);
      attribute.needsUpdate = true;
    }
  }
  return { mesh, update };
}

/**
 * Instanced campus trees. The far set loads with the base model. The near
 * set replaces nearby sectors when quality allows. Templates are merged per
 * type and instanced per 450 m sector so each sector can be culled.
 */
export function createSceneTrees({
  scene,
  lifetime,
  foliage,
  onDensity,
  nightStyle,
  night,
  load,
  onLoaded,
  onSettled,
}: {
  scene: THREE.Scene;
  foliage?: THREE.Texture;
  onDensity?: (sectors: THREE.InstancedMesh[]) => void;
  /** Aborted when the scene is disposed. */
  lifetime: AbortSignal;
  nightStyle: ReturnType<typeof createNightStyle>;
  night: () => boolean;
  load: (
    asset: StreamAsset,
    key: string,
    signal: AbortSignal,
  ) => Promise<{ scene: THREE.Group }>;
  /** Instances were added; the scene reapplies density and layers. */
  onLoaded: () => void;
  onSettled: () => void;
}) {
  let root: THREE.Group | null = null;
  const layer = new THREE.Group();
  const batches: ReturnType<typeof visibleBatch>[][] = [[], []];
  const visible = new THREE.Group();
  visible.name = 'vegetation-visible';
  visible.userData.layer = 'vegetation';
  const twigs = new THREE.Group();
  twigs.name = 'vegetation-branches';
  twigs.userData.layer = 'vegetation';
  const details: ReturnType<typeof visibleBatch>[] = [];
  function addBranches(sectors: THREE.InstancedMesh[], type: number) {
    const { body, shoots } = branchDetail(type);
    const wood = new THREE.MeshStandardMaterial({
      name: 'treeCanopy',
      vertexColors: true,
      roughness: 0.96,
    });
    const batch = visibleBatch(sectors, body, wood);
    const stems = batch.mesh;
    stems.name = 'canopy-wood-' + type;
    const leaves = new THREE.InstancedMesh(shoots, sprayMaterial(), 0);
    leaves.name = 'canopy-shoots-' + type;
    leaves.instanceColor = stems.instanceColor;
    leaves.instanceMatrix = stems.instanceMatrix;
    leaves.boundingSphere = stems.boundingSphere;
    leaves.receiveShadow = true;
    stems.visible = leaves.visible = false;
    nightStyle.apply(stems, night());
    nightStyle.apply(leaves, night());
    twigs.add(stems, leaves);
    details.push({
      mesh: stems,
      update(inView, eye) {
        batch.update(inView, eye);
        leaves.count = stems.count;
        leaves.visible = stems.visible;
      },
    });
  }
  const frustum = new THREE.Frustum();
  const reflection = new THREE.Frustum();
  const inView: InView = (sphere) => frustum.intersectsSphere(sphere);
  const reflected: InView = (sphere) => reflection.intersectsSphere(sphere);
  const projection = new THREE.Matrix4();
  let shadedDensity = -1;
  let nearReady = false;
  let nearFailed = false;
  let farFailed = false;
  let loading = false;
  let data: { rows: number[][]; terrain: TreeTerrain | null } | null = null;
  async function loadTrees(
    manifest: ModelManifest,
    near = false,
    signal = lifetime,
  ) {
    if ((near ? nearReady || !manifest.treesNear : root) || loading) return;
    loading = true;
    try {
      const all = data
        ? data.rows
        : await fetchJson<number[][]>(asset('data/vegetation.json'), signal);
      if (lifetime.aborted) return;
      const terrain = data
        ? data.terrain
        : all.some((row) => !Number.isFinite(row[4]))
          ? await fetchJson<TreeTerrain>(asset('data/terrain.json'), signal)
          : null;
      if (lifetime.aborted) return;
      data = { rows: all, terrain };
      const g = await load(
        near ? manifest.treesNear! : manifest.trees,
        near ? 'trees-near' : 'trees',
        signal,
      );
      if (!root) {
        root = new THREE.Group();
        root.name = 'vegetation';
        root.userData.layer = 'vegetation';
        root.visible = false;
        layer.add(root, visible, twigs);
        scene.add(layer);
      }
      const parts: THREE.Mesh[] = [];
      g.scene.traverse((o) => {
        if (o instanceof THREE.Mesh) parts.push(o);
      });
      const priority = new Set(
        (manifest.treePriorityPositions ?? []).map(([x, y]) => `${x},${y}`),
      );
      for (const typ of new Set(all.map((row) => row[3]))) {
        const partsForType = parts.filter((o) => {
          let p: THREE.Object3D | null = o;
          while (p) {
            if (
              p.userData.template === typ ||
              p.name === `Tree-template-${typ}`
            )
              return true;
            p = p.parent;
          }
          return false;
        });
        if (!partsForType.length) continue;
        const allIndexed = partsForType.every(
          (part) => part.geometry.index !== null,
        );
        const geometries = partsForType.map((part) => {
          const geometry =
            !allIndexed && part.geometry.index
              ? part.geometry.toNonIndexed()
              : part.geometry.clone();
          const material = (
            Array.isArray(part.material) ? part.material[0] : part.material
          ) as THREE.MeshStandardMaterial;
          const color = material.color;
          const colors = new Float32Array(
            geometry.getAttribute('position').count * 3,
          );
          for (let i = 0; i < colors.length; i += 3) {
            colors[i] = color.r;
            colors[i + 1] = color.g;
            colors[i + 2] = color.b;
          }
          geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
          if (typ < 2 && material.name.startsWith('leaf')) shapeCrown(geometry);
          geometry.deleteAttribute('uv');
          return geometry;
        });
        const geometry = mergeGeometries(geometries)!;
        geometries.forEach((g) => g.dispose());
        const material = new THREE.MeshStandardMaterial({
          name: 'treeCanopy',
          vertexColors: true,
          roughness: 0.94,
          side: THREE.DoubleSide,
        });
        if (foliage) styleCanopy(material, foliage);
        const depth = foliage && typ < 2 ? canopyDepth(foliage) : undefined;
        const sectors = new Map<string, number[][]>();
        for (const row of all) {
          if (row[3] !== typ) continue;
          const key = `${Math.floor(row[0] / 450)},${Math.floor(row[1] / 450)}`;
          if (!sectors.has(key)) sectors.set(key, []);
          sectors.get(key)!.push(row);
        }
        const sources: THREE.InstancedMesh[] = [];
        for (const [sector, sectorRows] of sectors) {
          const { rows, priorityCount } = orderTreeGroup(sectorRows, priority);
          const inst = new THREE.InstancedMesh(geometry, material, rows.length);
          const transform = new THREE.Object3D();
          const color = new THREE.Color();
          rows.forEach((row, i) => {
            const [x, y, h] = row;
            transform.position.set(x, treeElevation(row, terrain), -y);
            transform.rotation.set(0, treeRotation(x, y), 0);
            const appearance = treeAppearance(x, y);
            const width =
              (treeCrownWidthFactor(x, y) * appearance.width * h) / 9;
            transform.scale.set(width, (appearance.height * h) / 9, width);
            transform.updateMatrix();
            inst.setMatrixAt(i, transform.matrix);
            color.setRGB(
              appearance.tint[0],
              appearance.tint[1],
              appearance.tint[2],
            );
            inst.setColorAt(i, color);
          });
          nightStyle.apply(inst, night());
          inst.instanceMatrix.needsUpdate = true;
          inst.computeBoundingSphere();
          inst.customDepthMaterial = depth;
          inst.castShadow = true;
          inst.receiveShadow = true;
          inst.userData.sector = sector;
          inst.userData.fullCount = rows.length;
          inst.userData.priorityCount = priorityCount;
          inst.userData.lod = near ? 1 : 0;
          inst.userData.center = new THREE.Vector3(
            rows.reduce((sum, r) => sum + r[0], 0) / rows.length,
            0,
            -rows.reduce((sum, r) => sum + r[1], 0) / rows.length,
          );
          root.add(inst);
          sources.push(inst);
        }
        if (near && typ < 2 && sources.length) addBranches(sources, typ);
        if (sources.length) {
          const name = (near ? 'near-' : 'far-') + typ;
          const batch = visibleBatch(sources);
          const shade = visibleBatch(sources, geometry, material, true);
          const reflectedBatch = visibleBatch(sources);
          batch.mesh.layers.set(mainCrowns);
          reflectedBatch.mesh.layers.set(waterCrowns);
          reflectedBatch.mesh.name = 'reflection-' + name;
          batch.mesh.name = 'canopy-' + name;
          shade.mesh.name = 'caster-' + name;
          visible.add(batch.mesh, shade.mesh, reflectedBatch.mesh);
          batches[near ? 1 : 0].push(batch, shade, reflectedBatch);
        }
      }
      freezeStaticTransforms(layer);
      disposeObject(g.scene);
      if (near) nearReady = true;
      else farFailed = false;
      // Materials and geometry are shared with the instanced meshes and disposed once during teardown.
      onLoaded();
    } catch (error) {
      if (!lifetime.aborted && !signal.aborted) {
        if (near) nearFailed = true;
        else farFailed = true;
      }
      throw error;
    } finally {
      loading = false;
      onSettled();
    }
  }
  return {
    get loaded() {
      return Boolean(root);
    },
    /** Far trees failed, or near trees failed while they were wanted. */
    failed(nearWanted: boolean) {
      return farFailed || (nearFailed && nearWanted);
    },
    load: (manifest: ModelManifest) => loadTrees(manifest),
    /** The near-tree loader while it still has work to do, for the detail queue. */
    nearLoader(manifest: ModelManifest | null) {
      return root &&
        manifest?.treesNear &&
        !nearReady &&
        !nearFailed &&
        !loading
        ? (signal: AbortSignal) => loadTrees(manifest, true, signal)
        : undefined;
    },
    resetFailures() {
      nearFailed = false;
      farFailed = false;
    },
    setVisible(visible: boolean) {
      layer.visible = visible;
    },
    // Called before every draw, including export before the next animation tick.
    prepare(
      camera: THREE.PerspectiveCamera,
      casters?: THREE.Frustum,
      mirror?: THREE.PerspectiveCamera,
    ) {
      if (!root || !layer.visible) return;
      camera.updateMatrixWorld();
      frustum.setFromProjectionMatrix(
        projection.multiplyMatrices(
          camera.projectionMatrix,
          camera.matrixWorldInverse,
        ),
      );
      camera.layers.enable(mainCrowns);
      camera.layers.disable(waterCrowns);
      if (mirror && mirror !== camera) {
        mirror.layers.enable(waterCrowns);
        mirror.layers.disable(mainCrowns);
        reflection.setFromProjectionMatrix(
          projection.multiplyMatrices(
            mirror.projectionMatrix,
            mirror.matrixWorldInverse,
          ),
        );
      }
      for (const lod of batches)
        for (const batch of lod) {
          if (batch.mesh.layers.isEnabled(waterCrowns)) {
            if (mirror && mirror !== camera) batch.update(reflected);
            else batch.mesh.visible = false;
          } else if (!batch.mesh.castShadow) batch.update(inView);
          else if (casters)
            batch.update((sphere) => casters.intersectsSphere(sphere));
          else batch.mesh.visible = false;
        }
      for (const batch of details) batch.update(inView, camera.position);
    },
    /** Quality changes: instance density and whether near trees stay resident. */
    configure(density: number, near: boolean) {
      if (!near && root && nearReady) {
        const retired = new THREE.Group();
        for (const child of root.children.slice())
          if (child.userData.lod === 1) retired.add(child);
        for (const batch of batches[1]) retired.add(batch.mesh);
        batches[1].length = 0;
        details.length = 0;
        retired.add(...twigs.children.slice());
        disposeObject(retired, [scene]);
        nearReady = false;
      }
      const sectors = new Map<string, THREE.InstancedMesh[]>();
      for (const mesh of root?.children ?? []) {
        if (!(mesh instanceof THREE.InstancedMesh)) continue;
        const key = `${mesh.userData.lod}/${mesh.userData.sector}`;
        if (!sectors.has(key)) sectors.set(key, []);
        sectors.get(key)!.push(mesh);
      }
      for (const meshes of sectors.values()) {
        const counts = treeInstanceCounts(
          meshes.map(({ userData }) => ({
            total: userData.fullCount,
            priority: userData.priorityCount,
          })),
          density,
        );
        meshes.forEach((mesh, i) => {
          mesh.count = counts[i];
        });
      }
      if (root && shadedDensity !== density) {
        shadedDensity = density;
        onDensity?.(
          root.children.filter(
            (m): m is THREE.InstancedMesh =>
              m instanceof THREE.InstancedMesh && m.userData.lod === 0,
          ),
        );
      }
    },
    /** Swaps sectors between near and far sets; returns whether any visibility changed. */
    updateLOD(camera: THREE.Vector3, sectorDistance: number) {
      let changed = false;
      for (const o of root?.children ?? []) {
        const close =
          nearReady &&
          camera.distanceToSquared(o.userData.center) < sectorDistance ** 2;
        const active = o.userData.lod === 1 ? close : !close;
        if (o.visible !== active) changed = true;
        o.visible = active;
      }
      return changed;
    },
  };
}
