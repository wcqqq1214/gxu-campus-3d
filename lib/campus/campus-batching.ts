import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { createNightStyle } from './night.ts';
import { disposeObject } from './resources.ts';

type NightStyle = ReturnType<typeof createNightStyle>;

const IDENTITY = new THREE.Matrix4();
const BATCHED_BASE_LAYERS = new Set([
  'buildings',
  'roads',
  'vegetation',
  'sports',
]);
const EXCLUDED_MATERIALS = new Set([
  'teaching23Roof',
  'curb',
  'water',
  'lampGlass',
  'timeSilver',
  'timeLight',
]);
const NIGHT_DARKENED_NAMES = new Set([
  'grass',
  'green',
  'road',
  'asphalt',
  'path',
  'treeCanopy',
]);

type BucketKind = 'solid-pbr' | 'solid-glass' | 'exact-mat';

interface Candidate {
  mesh: THREE.Mesh;
  kind: BucketKind;
  hasNormal: boolean;
  bucketKey: string;
}

interface InstanceBinding {
  batch: THREE.BatchedMesh;
  instanceId: number;
  owner: THREE.Object3D;
}

export interface BaseBatchController {
  meshes: THREE.BatchedMesh[];
  syncVisibility: () => void;
  stats: { batches: number; instances: number; removedDraws: number };
}

/** Inject per-vertex roughness/metalness (`vec2 campusRM`) into a MeshStandardMaterial. */
export function applyPbrVertexAttributes(
  material: THREE.MeshStandardMaterial,
) {
  const previousCompile = Object.getOwnPropertyDescriptor(
    material,
    'onBeforeCompile',
  )?.value as THREE.Material['onBeforeCompile'] | undefined;
  const previousCacheKey = Object.getOwnPropertyDescriptor(
    material,
    'customProgramCacheKey',
  )?.value as THREE.Material['customProgramCacheKey'] | undefined;
  material.onBeforeCompile = (shader, renderer) => {
    previousCompile?.call(material, shader, renderer);
    shader.vertexShader =
      'attribute vec2 campusRM;\nvarying vec2 vCampusRM;\n' +
      shader.vertexShader;
    shader.vertexShader = shader.vertexShader.replace(
      '#include <begin_vertex>',
      '#include <begin_vertex>\nvCampusRM = campusRM;',
    );
    shader.fragmentShader =
      'varying vec2 vCampusRM;\n' + shader.fragmentShader;
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <roughnessmap_fragment>',
      '#include <roughnessmap_fragment>\nroughnessFactor = vCampusRM.x;',
    );
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <metalnessmap_fragment>',
      '#include <metalnessmap_fragment>\nmetalnessFactor = vCampusRM.y;',
    );
  };
  material.customProgramCacheKey = () => {
    const prev = previousCacheKey ? previousCacheKey.call(material) : '';
    return prev ? `${prev}+campus-pbr-rm-v1` : 'campus-pbr-rm-v1';
  };
  material.needsUpdate = true;
}

function hasTextures(m: THREE.MeshStandardMaterial) {
  return Boolean(
    m.map ||
      m.normalMap ||
      m.roughnessMap ||
      m.metalnessMap ||
      m.aoMap ||
      m.emissiveMap ||
      m.bumpMap ||
      m.displacementMap ||
      m.alphaMap ||
      m.envMap ||
      m.lightMap,
  );
}

function hasCustomCompile(m: THREE.MeshStandardMaterial) {
  return Object.hasOwn(m, 'onBeforeCompile');
}

function attributeSignature(geometry: THREE.BufferGeometry) {
  return Object.entries(geometry.attributes)
    .filter(([name]) => name !== 'windowLight')
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([name, attr]) => {
      const a = attr as THREE.BufferAttribute;
      return `${name}:${a.itemSize}:${Number(a.normalized)}:${a.array.constructor.name}:${a.gpuType}`;
    })
    .join(',');
}

function classifyMesh(
  mesh: THREE.Object3D,
  layer: string,
): Candidate | null {
  if (
    !(mesh instanceof THREE.Mesh) ||
    !mesh.visible ||
    mesh instanceof THREE.InstancedMesh ||
    mesh instanceof THREE.SkinnedMesh ||
    mesh instanceof THREE.BatchedMesh
  )
    return null;
  const material = mesh.material;
  const geometry = mesh.geometry;
  if (
    !(material instanceof THREE.MeshStandardMaterial) ||
    material.transparent ||
    material.opacity !== 1 ||
    material.alphaTest > 0 ||
    material.alphaHash ||
    material.wireframe ||
    !material.depthTest ||
    !material.depthWrite ||
    material.stencilWrite ||
    (material.clippingPlanes?.length ?? 0) > 0 ||
    EXCLUDED_MATERIALS.has(material.name) ||
    geometry.groups.length > 0 ||
    Object.keys(geometry.morphAttributes).length > 0 ||
    geometry.drawRange.start !== 0 ||
    geometry.drawRange.count !== Infinity ||
    !geometry.index ||
    !geometry.getAttribute('position') ||
    Object.values(geometry.attributes).some(
      (a) => !(a instanceof THREE.BufferAttribute),
    ) ||
    mesh.matrixWorld.determinant() <= 0
  )
    return null;

  const hasNormal = geometry.hasAttribute('normal');
  const isGlass =
    !hasTextures(material) &&
    !material.polygonOffset &&
    material.envMapIntensity === 1 &&
    !material.flatShading &&
    /glass$/i.test(material.name) &&
    material.name !== 'courtGlass';
  const isSolidPbr =
    !isGlass &&
    !hasTextures(material) &&
    !hasCustomCompile(material) &&
    !material.polygonOffset &&
    material.envMapIntensity === 1 &&
    !material.flatShading &&
    !NIGHT_DARKENED_NAMES.has(material.name) &&
    (material.emissiveIntensity === 0 ||
      (material.emissive.r === 0 &&
        material.emissive.g === 0 &&
        material.emissive.b === 0));

  const kind: BucketKind = isGlass
    ? 'solid-glass'
    : isSolidPbr
      ? 'solid-pbr'
      : 'exact-mat';

  const bucketKey =
    kind === 'exact-mat'
      ? `exact|${layer}|${material.uuid}|${attributeSignature(geometry)}|${Number(mesh.castShadow)}|${Number(mesh.receiveShadow)}|${mesh.renderOrder}|${mesh.layers.mask}`
      : `${kind}|${layer}|${material.side}|${Number(hasNormal)}|${Number(mesh.castShadow)}|${Number(mesh.receiveShadow)}|${mesh.renderOrder}|${mesh.layers.mask}`;

  return { mesh, kind, hasNormal, bucketKey };
}

function needsFloatColor(meshes: THREE.Mesh[]) {
  for (const mesh of meshes) {
    const material = mesh.material as THREE.MeshStandardMaterial;
    const mr = material.color.r;
    const mg = material.color.g;
    const mb = material.color.b;
    const srcColor = mesh.geometry.getAttribute('color');
    if (srcColor) {
      for (let i = 0; i < srcColor.count; i++) {
        const r = mr * srcColor.getX(i);
        const g = mg * srcColor.getY(i);
        const b = mb * srcColor.getZ(i);
        if (r < 0 || r > 1 || g < 0 || g > 1 || b < 0 || b > 1) return true;
      }
    } else if (mr < 0 || mr > 1 || mg < 0 || mg > 1 || mb < 0 || mb > 1) {
      return true;
    }
  }
  return false;
}

function prepareGeometry(
  mesh: THREE.Mesh,
  kind: BucketKind,
  hasNormal: boolean,
  rootInverse?: THREE.Matrix4,
  floatColor = false,
): THREE.BufferGeometry {
  const geom = mesh.geometry.clone();
  if (rootInverse) {
    const rel = new THREE.Matrix4().multiplyMatrices(
      rootInverse,
      mesh.matrixWorld,
    );
    if (!rel.equals(IDENTITY)) geom.applyMatrix4(rel);
  } else if (!mesh.matrixWorld.equals(IDENTITY)) {
    geom.applyMatrix4(mesh.matrixWorld);
  }
  if (geom.hasAttribute('windowLight')) geom.deleteAttribute('windowLight');

  if (kind === 'solid-pbr' || kind === 'solid-glass') {
    const material = mesh.material as THREE.MeshStandardMaterial;
    const srcColor = geom.getAttribute('color');
    for (const name of Object.keys(geom.attributes)) {
      if (name !== 'position' && !(hasNormal && name === 'normal'))
        geom.deleteAttribute(name);
    }
    const count = geom.getAttribute('position').count;
    const mr = material.color.r;
    const mg = material.color.g;
    const mb = material.color.b;
    if (floatColor) {
      const colors = new Float32Array(count * 3);
      if (srcColor) {
        for (let i = 0; i < count; i++) {
          const base = i * 3;
          colors[base] = mr * srcColor.getX(i);
          colors[base + 1] = mg * srcColor.getY(i);
          colors[base + 2] = mb * srcColor.getZ(i);
        }
      } else {
        for (let i = 0; i < count; i++) {
          const base = i * 3;
          colors[base] = mr;
          colors[base + 1] = mg;
          colors[base + 2] = mb;
        }
      }
      geom.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    } else {
      const colors = new Uint16Array(count * 3);
      if (srcColor) {
        for (let i = 0; i < count; i++) {
          const base = i * 3;
          colors[base] = Math.round(mr * srcColor.getX(i) * 65535);
          colors[base + 1] = Math.round(mg * srcColor.getY(i) * 65535);
          colors[base + 2] = Math.round(mb * srcColor.getZ(i) * 65535);
        }
      } else {
        const qR = Math.round(mr * 65535);
        const qG = Math.round(mg * 65535);
        const qB = Math.round(mb * 65535);
        for (let i = 0; i < count; i++) {
          const base = i * 3;
          colors[base] = qR;
          colors[base + 1] = qG;
          colors[base + 2] = qB;
        }
      }
      geom.setAttribute('color', new THREE.BufferAttribute(colors, 3, true));
    }

    const rm = new Uint8Array(count * 2);
    const qRough = Math.round(
      Math.min(1, Math.max(0, material.roughness)) * 255,
    );
    const qMetal = Math.round(
      Math.min(1, Math.max(0, material.metalness)) * 255,
    );
    for (let i = 0; i < count; i++) {
      const base = i * 2;
      rm[base] = qRough;
      rm[base + 1] = qMetal;
    }
    geom.setAttribute('campusRM', new THREE.BufferAttribute(rm, 2, true));
  }

  geom.computeBoundingBox();
  geom.computeBoundingSphere();
  return geom;
}

function createBucketMaterial(
  kind: BucketKind,
  first: THREE.Mesh,
): THREE.MeshStandardMaterial {
  const src = first.material as THREE.MeshStandardMaterial;
  if (kind === 'exact-mat') return src;
  const material = new THREE.MeshStandardMaterial({
    name: kind === 'solid-glass' ? 'glass' : 'campusSolidPbr',
    color: '#ffffff',
    vertexColors: true,
    roughness: 1,
    metalness: 1,
    side: src.side,
  });
  applyPbrVertexAttributes(material);
  return material;
}

function retireMeshes(meshes: THREE.Mesh[], retainedRoot: THREE.Object3D) {
  const retired = new THREE.Group();
  for (const mesh of meshes) {
    mesh.parent?.remove(mesh);
    retired.add(mesh);
  }
  disposeObject(retired, [retainedRoot]);
}

function ownerLayer(owner: THREE.Object3D) {
  let node: THREE.Object3D | null = owner;
  while (node) {
    if (typeof node.userData.layer === 'string') return node.userData.layer;
    node = node.parent;
  }
  return '';
}

/**
 * Batch static opaque meshes across base campus chunks/landmarks using BatchedMesh,
 * retaining per-owner visibility control for streaming replacement and layer toggles.
 */
export async function batchBaseCampus(
  baseRoot: THREE.Object3D,
  {
    nightStyle,
    night,
    isCancelled,
    schedule = (resume) => setTimeout(resume, 0),
  }: {
    nightStyle: NightStyle;
    night: () => boolean;
    isCancelled?: () => boolean;
    schedule?: (resume: () => void) => void;
  },
): Promise<BaseBatchController> {
  baseRoot.updateMatrixWorld(true);
  const buckets = new Map<
    string,
    {
      kind: BucketKind;
      hasNormal: boolean;
      layer: string;
      owners: Map<THREE.Object3D, THREE.Mesh[]>;
      count: number;
    }
  >();

  for (const owner of baseRoot.children) {
    const layer = ownerLayer(owner);
    if (!BATCHED_BASE_LAYERS.has(layer)) continue;
    owner.traverse((object) => {
      const candidate = classifyMesh(object, layer);
      if (!candidate) return;
      let bucket = buckets.get(candidate.bucketKey);
      if (!bucket) {
        bucket = {
          kind: candidate.kind,
          hasNormal: candidate.hasNormal,
          layer,
          owners: new Map(),
          count: 0,
        };
        buckets.set(candidate.bucketKey, bucket);
      }
      let list = bucket.owners.get(owner);
      if (!list) {
        list = [];
        bucket.owners.set(owner, list);
      }
      list.push(candidate.mesh);
      bucket.count++;
    });
  }

  const createdBatches: THREE.BatchedMesh[] = [];
  const bindings: InstanceBinding[] = [];
  let removedDraws = 0;
  let sliceStart = performance.now();

  for (const bucket of buckets.values()) {
    if (bucket.count < 2) continue;
    if (isCancelled?.()) break;
    if (performance.now() - sliceStart > 8) {
      await new Promise<void>((resolve) => schedule(resolve));
      if (isCancelled?.()) break;
      sliceStart = performance.now();
    }

    const ownerGeometries: { owner: THREE.Object3D; geom: THREE.BufferGeometry }[] =
      [];
    const sourceMeshes: THREE.Mesh[] = [];
    let totalVertices = 0;
    let totalIndices = 0;

    const floatColor =
      (bucket.kind === 'solid-pbr' || bucket.kind === 'solid-glass') &&
      Array.from(bucket.owners.values()).some((list) => needsFloatColor(list));

    for (const [owner, meshes] of bucket.owners) {
      const prepared = meshes.map((m) =>
        prepareGeometry(m, bucket.kind, bucket.hasNormal, undefined, floatColor),
      );
      let merged: THREE.BufferGeometry | null;
      if (prepared.length === 1) merged = prepared[0];
      else {
        merged = mergeGeometries(prepared, false);
        for (const g of prepared) g.dispose();
      }
      if (!merged) continue;
      merged.computeBoundingBox();
      merged.computeBoundingSphere();
      totalVertices += merged.getAttribute('position').count;
      totalIndices += merged.index?.count ?? 0;
      ownerGeometries.push({ owner, geom: merged });
      sourceMeshes.push(...meshes);
    }

    if (sourceMeshes.length < 2 || ownerGeometries.length === 0) {
      for (const { geom } of ownerGeometries) geom.dispose();
      continue;
    }

    const first = sourceMeshes[0];
    const material = createBucketMaterial(bucket.kind, first);
    const batch = new THREE.BatchedMesh(
      ownerGeometries.length,
      totalVertices,
      totalIndices,
      material,
    );
    batch.name = `base-batch-${bucket.layer}-${createdBatches.length}`;
    batch.userData.layer = bucket.layer;
    batch.perObjectFrustumCulled = true;
    batch.castShadow = first.castShadow;
    batch.receiveShadow = first.receiveShadow;
    batch.renderOrder = first.renderOrder;
    batch.layers.mask = first.layers.mask;

    for (const { owner, geom } of ownerGeometries) {
      const gid = batch.addGeometry(geom);
      const iid = batch.addInstance(gid);
      batch.setMatrixAt(iid, IDENTITY);
      batch.setVisibleAt(iid, owner.visible);
      geom.dispose();
      bindings.push({ batch, instanceId: iid, owner });
    }

    batch.computeBoundingBox();
    batch.computeBoundingSphere();
    if (bucket.kind === 'solid-glass') nightStyle.apply(batch, night());

    baseRoot.add(batch);
    createdBatches.push(batch);
    retireMeshes(sourceMeshes, baseRoot);
    removedDraws += sourceMeshes.length - 1;
  }

  return {
    meshes: createdBatches,
    syncVisibility() {
      for (let i = 0; i < bindings.length; i++) {
        const b = bindings[i];
        b.batch.setVisibleAt(b.instanceId, b.owner.visible);
      }
    },
    stats: {
      batches: createdBatches.length,
      instances: bindings.length,
      removedDraws,
    },
  };
}

/** Merge compatible opaque meshes inside a single streamed detail model. */
export function batchDetailModel(
  root: THREE.Object3D,
  {
    nightStyle,
    night,
  }: {
    nightStyle: NightStyle;
    night: () => boolean;
  },
) {
  root.updateMatrixWorld(true);
  const rootInverse = root.matrixWorld.equals(IDENTITY)
    ? undefined
    : root.matrixWorld.clone().invert();
  const layer = typeof root.userData.layer === 'string' ? root.userData.layer : '';
  const buckets = new Map<
    string,
    { kind: BucketKind; hasNormal: boolean; meshes: THREE.Mesh[] }
  >();

  root.traverse((object) => {
    const candidate = classifyMesh(object, layer);
    if (!candidate) return;
    let bucket = buckets.get(candidate.bucketKey);
    if (!bucket) {
      bucket = {
        kind: candidate.kind,
        hasNormal: candidate.hasNormal,
        meshes: [],
      };
      buckets.set(candidate.bucketKey, bucket);
    }
    bucket.meshes.push(candidate.mesh);
  });

  let batches = 0;
  let removedDraws = 0;
  for (const bucket of buckets.values()) {
    if (bucket.meshes.length < 2) continue;
    const floatColor =
      (bucket.kind === 'solid-pbr' || bucket.kind === 'solid-glass') &&
      needsFloatColor(bucket.meshes);
    const prepared = bucket.meshes.map((m) =>
      prepareGeometry(
        m,
        bucket.kind,
        bucket.hasNormal,
        rootInverse,
        floatColor,
      ),
    );
    const merged = mergeGeometries(prepared, false);
    for (const g of prepared) g.dispose();
    if (!merged) continue;
    merged.computeBoundingBox();
    merged.computeBoundingSphere();

    const first = bucket.meshes[0];
    const material = createBucketMaterial(bucket.kind, first);
    const mesh = new THREE.Mesh(merged, material);
    mesh.name = `${root.name || 'detail'}-batch-${batches}`;
    mesh.layers.mask = first.layers.mask;
    mesh.renderOrder = first.renderOrder;
    mesh.castShadow = first.castShadow;
    mesh.receiveShadow = first.receiveShadow;
    mesh.frustumCulled = first.frustumCulled;
    if (bucket.kind === 'solid-glass') nightStyle.apply(mesh, night());

    root.add(mesh);
    retireMeshes(bucket.meshes, root);
    batches++;
    removedDraws += bucket.meshes.length - 1;
  }

  return { batches, removedDraws };
}
