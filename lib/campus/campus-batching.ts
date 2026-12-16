import { packUnitAttribute } from './ground-triangles.ts';
import { registerWallTiles } from './lake-visibility.ts';
import { roadTiles } from './road-tiles.ts';
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { createNightStyle } from './night.ts';
import { disposeObject } from './resources.ts';
import { isWindow } from './window-finish.ts';
import { finishPlayingSurface } from './playing-surfaces.ts';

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
  'huiLobbyLight',
  'huixueLettering',
  'mechSignBlue',
  'mathSignInk',
  'campusLanternSilk',
  'campusGardenLamp',
  'gateRed',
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
function applyPbrVertexAttributes(material: THREE.MeshStandardMaterial) {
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
    shader.fragmentShader = 'varying vec2 vCampusRM;\n' + shader.fragmentShader;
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

function attributeSignature(
  geometry: THREE.BufferGeometry,
  ignoreWindowLight = true,
) {
  return Object.entries(geometry.attributes)
    .filter(([name]) => !ignoreWindowLight || name !== 'windowLight')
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
  tileKerbs = false,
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
    (EXCLUDED_MATERIALS.has(material.name) &&
      !(tileKerbs && material.name === 'curb')) ||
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
    isWindow(material.name);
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
  for (let m = 0; m < meshes.length; m++) {
    const mesh = meshes[m];
    const material = mesh.material as THREE.MeshStandardMaterial;
    const mr = material.color.r;
    const mg = material.color.g;
    const mb = material.color.b;
    const srcColor = mesh.geometry.getAttribute('color');
    if (srcColor) {
      if (srcColor instanceof THREE.BufferAttribute && srcColor.itemSize === 3) {
        const arr = srcColor.array;
        const len = srcColor.count * 3;
        const scale = !srcColor.normalized
          ? 1
          : arr instanceof Uint16Array
            ? 1 / 65535
            : arr instanceof Uint8Array
              ? 1 / 255
              : 0;
        if (scale > 0) {
          const sr = mr * scale;
          const sg = mg * scale;
          const sb = mb * scale;
          for (let i = 0; i < len; i += 3) {
            const r = sr * arr[i];
            const g = sg * arr[i + 1];
            const b = sb * arr[i + 2];
            if (r < 0 || r > 1 || g < 0 || g > 1 || b < 0 || b > 1) return true;
          }
          continue;
        }
      }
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

// mergeGeometries and BatchedMesh.addGeometry copy into their own buffers.
// Keep the temporary attribute table private and borrow read-only inputs.
function batchInput(source: THREE.BufferGeometry) {
  const input = new THREE.BufferGeometry();
  input.setIndex(source.index);
  input.attributes = { ...source.attributes };
  return input;
}

// These new static geometries have no morph targets. Reuse the box for
// Three's sphere center, then measure every position, including unused ones.
function computeBatchBounds(geometry: THREE.BufferGeometry) {
  geometry.computeBoundingBox();
  const position = geometry.getAttribute('position');
  const sphere = new THREE.Sphere();
  const center = geometry.boundingBox!.getCenter(sphere.center);
  const cx = center.x,
    cy = center.y,
    cz = center.z;
  let maxRadiusSq = 0;
  if (position instanceof THREE.BufferAttribute && position.itemSize === 3) {
    const pos = position.array;
    const len = position.count * 3;
    for (let i = 0; i < len; i += 3) {
      const dx = cx - pos[i];
      const dy = cy - pos[i + 1];
      const dz = cz - pos[i + 2];
      const d2 = dx * dx + dy * dy + dz * dz;
      if (d2 > maxRadiusSq) maxRadiusSq = d2;
    }
  } else {
    for (let i = 0; i < position.count; i++) {
      const dx = cx - position.getX(i);
      const dy = cy - position.getY(i);
      const dz = cz - position.getZ(i);
      maxRadiusSq = Math.max(maxRadiusSq, dx * dx + dy * dy + dz * dz);
    }
  }
  sphere.radius = Math.sqrt(maxRadiusSq);
  geometry.boundingSphere = sphere;
}

// These buckets have uniform indexing, no groups and no morph targets.
function mergeBatch(inputs: THREE.BufferGeometry[]) {
  if (!inputs[0].index) return mergeGeometries(inputs);

  // Let Three validate and copy attributes without building its JS index array.
  const views = inputs.map((g) => {
    const view = new THREE.BufferGeometry();
    view.attributes = g.attributes;
    view.morphTargetsRelative = g.morphTargetsRelative;
    return view;
  });
  const merged = mergeGeometries(views);
  if (!merged) return null;

  let count = 0;
  let offset = 0;
  let wide = false;
  for (let k = 0; k < inputs.length; k++) {
    const g = inputs[k];
    const index = g.index!;
    count += index.count;
    const end = offset + g.attributes.position.count;
    // Three reserves 65535. Only inspect references that could reach it.
    if (end > 65535) {
      const idxArr = index.array;
      for (let i = index.count - 1; !wide && i >= 0; i--)
        wide = idxArr[i] + offset >= 65535;
    }
    offset = end;
  }
  const Index = wide
    ? THREE.Uint32BufferAttribute
    : THREE.Uint16BufferAttribute;
  const result = new Index(count, 1);
  copyBatchIndices(inputs, result.array);
  return merged.setIndex(result);
}

function copyBatchIndices(
  inputs: THREE.BufferGeometry[],
  target: THREE.TypedArray,
) {
  let write = 0;
  let offset = 0;
  for (let k = 0; k < inputs.length; k++) {
    const g = inputs[k];
    const index = g.index!;
    const idxArr = index.array;
    const idxLen = index.count;
    for (let i = 0; i < idxLen; i++) target[write++] = idxArr[i] + offset;
    offset += g.attributes.position.count;
  }
}

function prepareGeometry(
  mesh: THREE.Mesh,
  kind: BucketKind,
  hasNormal: boolean,
  rootInverse?: THREE.Matrix4,
  floatColor = false,
): THREE.BufferGeometry {
  const geom = batchInput(mesh.geometry);
  const transform = rootInverse
    ? new THREE.Matrix4().multiplyMatrices(rootInverse, mesh.matrixWorld)
    : mesh.matrixWorld;
  if (!transform.equals(IDENTITY)) {
    for (const name of ['position', 'normal', 'tangent']) {
      const attribute = geom.getAttribute(name);
      if (attribute) geom.setAttribute(name, attribute.clone());
    }
    geom.applyMatrix4(transform);
  }
  if (geom.hasAttribute('windowLight')) geom.deleteAttribute('windowLight');

  if (kind === 'solid-pbr' || kind === 'solid-glass') {
    const material = mesh.material as THREE.MeshStandardMaterial;
    const srcColor = geom.getAttribute('color');
    for (const name of Object.keys(geom.attributes)) {
      if (name !== 'position' && !(hasNormal && name === 'normal'))
        geom.deleteAttribute(name);
    }
    if (hasNormal) packUnitAttribute(geom, 'normal');
    const count = geom.getAttribute('position').count;
    const mr = material.color.r;
    const mg = material.color.g;
    const mb = material.color.b;
    const srcArr =
      srcColor instanceof THREE.BufferAttribute && srcColor.itemSize === 3
        ? srcColor.array
        : null;
    const srcScale =
      srcArr && srcColor!.normalized
        ? srcArr instanceof Uint16Array
          ? 1 / 65535
          : srcArr instanceof Uint8Array
            ? 1 / 255
            : 0
        : 1;
    if (floatColor) {
      const colors = new Float32Array(count * 3);
      if (srcArr && srcScale > 0) {
        const sr = mr * srcScale;
        const sg = mg * srcScale;
        const sb = mb * srcScale;
        const len = count * 3;
        for (let base = 0; base < len; base += 3) {
          colors[base] = sr * srcArr[base];
          colors[base + 1] = sg * srcArr[base + 1];
          colors[base + 2] = sb * srcArr[base + 2];
        }
      } else if (srcColor) {
        for (let i = 0; i < count; i++) {
          const base = i * 3;
          colors[base] = mr * srcColor.getX(i);
          colors[base + 1] = mg * srcColor.getY(i);
          colors[base + 2] = mb * srcColor.getZ(i);
        }
      } else {
        const len = count * 3;
        for (let base = 0; base < len; base += 3) {
          colors[base] = mr;
          colors[base + 1] = mg;
          colors[base + 2] = mb;
        }
      }
      geom.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    } else {
      const colors = new Uint16Array(count * 3);
      if (srcArr && srcScale > 0) {
        const sr = mr * srcScale * 65535;
        const sg = mg * srcScale * 65535;
        const sb = mb * srcScale * 65535;
        const len = count * 3;
        for (let base = 0; base < len; base += 3) {
          colors[base] = Math.round(sr * srcArr[base]);
          colors[base + 1] = Math.round(sg * srcArr[base + 1]);
          colors[base + 2] = Math.round(sb * srcArr[base + 2]);
        }
      } else if (srcColor) {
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
        const len = count * 3;
        for (let base = 0; base < len; base += 3) {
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
    const rm16 = new Uint16Array(rm.buffer);
    rm16.fill(qRough | (qMetal << 8));
    geom.setAttribute('campusRM', new THREE.BufferAttribute(rm, 2, true));
  }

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

function copyMeshRenderProps(
  target: THREE.Object3D,
  source: THREE.Object3D,
  copyTransform = false,
) {
  if (copyTransform) {
    target.position.copy(source.position);
    target.quaternion.copy(source.quaternion);
    target.scale.copy(source.scale);
    target.matrix.copy(source.matrix);
    target.matrixAutoUpdate = source.matrixAutoUpdate;
  }
  target.layers.mask = source.layers.mask;
  target.renderOrder = source.renderOrder;
  target.castShadow = source.castShadow;
  target.receiveShadow = source.receiveShadow;
  target.frustumCulled = source.frustumCulled;
}

// Cache world-space frustum planes per camera when projection/world matrices match,
// so ~80 static BatchedMesh draws share one frustum extraction per frame.
interface FrustumCacheEntry {
  proj: Float32Array;
  inv: Float32Array;
  planes: Float32Array;
}
const cameraFrustumCache = new WeakMap<THREE.Camera, FrustumCacheEntry>();
const sharedFrustum = new THREE.Frustum();
const sharedProjMatrix = new THREE.Matrix4();

function matches16(a: Float32Array, b: readonly number[] | Float32Array) {
  for (let i = 0; i < 16; i++) if (a[i] !== b[i]) return false;
  return true;
}

function getWorldFrustumPlanes(camera: THREE.Camera): Float32Array {
  const projEl = camera.projectionMatrix.elements;
  const invEl = camera.matrixWorldInverse.elements;
  let entry = cameraFrustumCache.get(camera);
  if (entry && matches16(entry.proj, projEl) && matches16(entry.inv, invEl)) {
    return entry.planes;
  }
  if (!entry) {
    entry = {
      proj: new Float32Array(16),
      inv: new Float32Array(16),
      planes: new Float32Array(24),
    };
    cameraFrustumCache.set(camera, entry);
  }
  entry.proj.set(projEl);
  entry.inv.set(invEl);
  sharedProjMatrix.multiplyMatrices(
    camera.projectionMatrix,
    camera.matrixWorldInverse,
  );
  sharedFrustum.setFromProjectionMatrix(
    sharedProjMatrix,
    camera.coordinateSystem,
    camera.reversedDepth,
  );
  for (let i = 0; i < 6; i++) {
    const p = sharedFrustum.planes[i];
    const o = i * 4;
    entry.planes[o] = p.normal.x;
    entry.planes[o + 1] = p.normal.y;
    entry.planes[o + 2] = p.normal.z;
    entry.planes[o + 3] = p.constant;
  }
  return entry.planes;
}

// The sphere of a long, thin road tile can overlap a reflection high
// above its surface. Check the original bounds for each camera before
// sorting what remains in Three's usual opaque, front-to-back order.
function cullStaticBoxes(batch: THREE.BatchedMesh, maxDistSq = 0) {
  const count = batch.instanceCount;
  const boxes = new Float32Array(count * 6);
  const startToSlot = new Map<number, number>();
  const box = new THREE.Box3();
  const applyDist =
    maxDistSq > 0 ? new Uint8Array(count) : null;
  for (let i = 0; i < count; i++) {
    const range = batch.getGeometryRangeAt(i);
    const b = batch.getBoundingBoxAt(i, box);
    if (range && b) {
      const o = i * 6;
      boxes[o] = b.min.x;
      boxes[o + 1] = b.min.y;
      boxes[o + 2] = b.min.z;
      boxes[o + 3] = b.max.x;
      boxes[o + 4] = b.max.y;
      boxes[o + 5] = b.max.z;
      startToSlot.set(range.start, i);
      if (applyDist) applyDist[i] = b.max.y - b.min.y < 6 ? 1 : 0;
    }
  }
  const localPlanes = new Float32Array(24);
  batch.setCustomSort(function (list, camera) {
    if (!(camera instanceof THREE.ArrayCamera)) {
      let planes: Float32Array;
      if (this.matrixWorld.equals(IDENTITY)) {
        planes = getWorldFrustumPlanes(camera);
      } else {
        sharedProjMatrix
          .multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
          .multiply(this.matrixWorld);
        sharedFrustum.setFromProjectionMatrix(
          sharedProjMatrix,
          camera.coordinateSystem,
          camera.reversedDepth,
        );
        for (let i = 0; i < 6; i++) {
          const p = sharedFrustum.planes[i];
          const o = i * 4;
          localPlanes[o] = p.normal.x;
          localPlanes[o + 1] = p.normal.y;
          localPlanes[o + 2] = p.normal.z;
          localPlanes[o + 3] = p.constant;
        }
        planes = localPlanes;
      }
      const p0x = planes[0], p0y = planes[1], p0z = planes[2], p0w = planes[3];
      const p1x = planes[4], p1y = planes[5], p1z = planes[6], p1w = planes[7];
      const p2x = planes[8], p2y = planes[9], p2z = planes[10], p2w = planes[11];
      const p3x = planes[12], p3y = planes[13], p3z = planes[14], p3w = planes[15];
      const p4x = planes[16], p4y = planes[17], p4z = planes[18], p4w = planes[19];
      const p5x = planes[20], p5y = planes[21], p5z = planes[22], p5w = planes[23];
      const checkDist =
        maxDistSq > 0 && camera instanceof THREE.PerspectiveCamera;
      const cx = checkDist ? camera.position.x : 0;
      const cy = checkDist ? camera.position.y : 0;
      const cz = checkDist ? camera.position.z : 0;

      let kept = 0;
      for (let i = 0; i < list.length; i++) {
        const row = list[i];
        const slot = startToSlot.get(row.start);
        if (slot === undefined) {
          list[kept++] = row;
          continue;
        }
        const o = slot * 6;
        const minX = boxes[o], minY = boxes[o + 1], minZ = boxes[o + 2];
        const maxX = boxes[o + 3], maxY = boxes[o + 4], maxZ = boxes[o + 5];
        if (
          p0x * (p0x > 0 ? maxX : minX) + p0y * (p0y > 0 ? maxY : minY) + p0z * (p0z > 0 ? maxZ : minZ) + p0w < 0 ||
          p1x * (p1x > 0 ? maxX : minX) + p1y * (p1y > 0 ? maxY : minY) + p1z * (p1z > 0 ? maxZ : minZ) + p1w < 0 ||
          p2x * (p2x > 0 ? maxX : minX) + p2y * (p2y > 0 ? maxY : minY) + p2z * (p2z > 0 ? maxZ : minZ) + p2w < 0 ||
          p3x * (p3x > 0 ? maxX : minX) + p3y * (p3y > 0 ? maxY : minY) + p3z * (p3z > 0 ? maxZ : minZ) + p3w < 0 ||
          p4x * (p4x > 0 ? maxX : minX) + p4y * (p4y > 0 ? maxY : minY) + p4z * (p4z > 0 ? maxZ : minZ) + p4w < 0 ||
          p5x * (p5x > 0 ? maxX : minX) + p5y * (p5y > 0 ? maxY : minY) + p5z * (p5z > 0 ? maxZ : minZ) + p5w < 0
        ) {
          continue;
        }
        if (checkDist && applyDist![slot]) {
          const dx = cx < minX ? minX - cx : cx > maxX ? cx - maxX : 0;
          const dy = cy < minY ? minY - cy : cy > maxY ? cy - maxY : 0;
          const dz = cz < minZ ? minZ - cz : cz > maxZ ? cz - maxZ : 0;
          if (dx * dx + dy * dy + dz * dz > maxDistSq) continue;
        }
        list[kept++] = row;
      }
      list.length = kept;
    }
    list.sort((a, b) => a.z - b.z);
  });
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
    spatialRoads = false,
    schedule = (resume) => setTimeout(resume, 0),
  }: {
    nightStyle: NightStyle;
    night: () => boolean;
    spatialRoads?: boolean;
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
      vertices: number;
      indices: number;
    }
  >();

  for (const owner of baseRoot.children) {
    const layer = ownerLayer(owner);
    if (
      !BATCHED_BASE_LAYERS.has(layer) &&
      !(spatialRoads && layer === 'terrain')
    )
      continue;
    owner.traverse((object) => {
      const candidate = classifyMesh(
        object,
        layer,
        spatialRoads &&
          owner.name === 'static-road-surfaces' &&
          layer === 'roads',
      );
      if (!candidate) return;
      let bucket = buckets.get(candidate.bucketKey);
      if (!bucket) {
        bucket = {
          kind: candidate.kind,
          hasNormal: candidate.hasNormal,
          layer,
          owners: new Map(),
          count: 0,
          vertices: 0,
          indices: 0,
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
      // Preparation and merging preserve the counts of these indexed meshes.
      bucket.vertices += candidate.mesh.geometry.attributes.position.count;
      bucket.indices += candidate.mesh.geometry.index!.count;
    });
  }

  const createdBatches: THREE.BatchedMesh[] = [];
  const bindings: InstanceBinding[] = [];
  let removedDraws = 0;
  let sliceStart = performance.now();

  for (const bucket of buckets.values()) {
    // A single merged pavement can still span the entire campus. Split
    // large static surfaces even when there is no second draw to combine.
    if (
      bucket.count < 2 &&
      !(spatialRoads && bucket.layer === 'roads' && bucket.indices >= 12000)
    )
      continue;
    if (isCancelled?.()) break;
    if (performance.now() - sliceStart > 8) {
      await new Promise<void>((resolve) => schedule(resolve));
      if (isCancelled?.()) break;
      sliceStart = performance.now();
    }

    let batch: THREE.BatchedMesh | undefined;
    const sourceMeshes: THREE.Mesh[] = [];
    const floatColor =
      (bucket.kind === 'solid-pbr' || bucket.kind === 'solid-glass') &&
      Array.from(bucket.owners.values()).some((list) => needsFloatColor(list));

    const splitRoads = spatialRoads && bucket.layer === 'roads';
    const splitTerrain = spatialRoads && bucket.layer === 'terrain';
    const splitBuildings =
      spatialRoads &&
      bucket.layer === 'buildings' &&
      bucket.kind === 'solid-pbr';
    function* parts() {
      for (const [owner, meshes] of bucket.owners) {
        if (splitTerrain && owner.userData.campusTerrainNormals === true) {
          sourceMeshes.push(...meshes);
          for (const m of meshes) {
            const tile = prepareGeometry(
              m,
              bucket.kind,
              bucket.hasNormal,
              undefined,
              floatColor,
            );
            computeBatchBounds(tile);
            yield { owner, geometry: tile };
          }
          continue;
        }
        const prepared = meshes.map((m) =>
          prepareGeometry(
            m,
            bucket.kind,
            bucket.hasNormal,
            undefined,
            floatColor,
          ),
        );
        let merged: THREE.BufferGeometry | null;
        if (prepared.length === 1) merged = prepared[0];
        else {
          merged = mergeBatch(prepared);
          for (const g of prepared) g.dispose();
        }
        if (!merged) continue;
        computeBatchBounds(merged);

        const tiles = splitRoads
          ? roadTiles(merged)
          : splitBuildings &&
              merged.index &&
              merged.index.count >= 24000
            ? roadTiles(merged, 120)
            : [merged];
        if (tiles.length > 1) merged.dispose();
        sourceMeshes.push(...meshes);
        for (const tile of tiles) {
          if (tile !== merged) computeBatchBounds(tile);
          yield { owner, geometry: tile };
        }
      }
    }
    // A boundary vertex can belong to multiple road/building tiles. Size that
    // buffer from the actual partitions. Stream unsplit buckets one owner at a time.
    const preSplit = splitRoads || splitBuildings;
    const stages = preSplit ? [...parts()] : undefined;
    const capacity = stages?.length ?? (splitTerrain ? bucket.count : bucket.owners.size);
    const vertices =
      stages?.reduce((n, v) => n + v.geometry.attributes.position.count, 0) ??
      bucket.vertices;
    const indices =
      stages?.reduce((n, v) => n + (v.geometry.index?.count ?? 0), 0) ??
      bucket.indices;
    const firstBinding = bindings.length;
    for (const { owner, geometry: merged } of stages ?? parts()) {
      batch ??= new THREE.BatchedMesh(
        capacity,
        vertices,
        indices,
        createBucketMaterial(bucket.kind, sourceMeshes[0]),
      );
      const gid = batch.addGeometry(merged);
      merged.dispose();
      const iid = batch.addInstance(gid);
      batch.setVisibleAt(iid, owner.visible);
      bindings.push({ batch, instanceId: iid, owner });
    }

    if (!batch) continue;
    if (sourceMeshes.length < 2 && batch.instanceCount < 2) {
      // Only one single-mesh owner survived. Leave its source in place.
      bindings.length = firstBinding;
      batch.dispose();
      if (bucket.kind !== 'exact-mat') batch.material.dispose();
      continue;
    }
    if (batch.unusedVertexCount || batch.unusedIndexCount) {
      // Remove capacity reserved for failed merges before computing window lights.
      batch.setGeometrySize(
        vertices - batch.unusedVertexCount,
        indices - batch.unusedIndexCount,
      );
    }

    batch.name = `base-batch-${bucket.layer}-${createdBatches.length}`;
    batch.userData.layer = bucket.layer;
    copyMeshRenderProps(batch, sourceMeshes[0]);
    batch.perObjectFrustumCulled = true;
    batch.computeBoundingBox();
    batch.computeBoundingSphere();
    if (batch.instanceCount > 1) cullStaticBoxes(batch);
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
    spatial = false,
  }: {
    nightStyle: NightStyle;
    night: () => boolean;
    spatial?: boolean;
  },
) {
  root.updateMatrixWorld(true);
  const rootInverse = root.matrixWorld.equals(IDENTITY)
    ? undefined
    : root.matrixWorld.clone().invert();
  const layer =
    typeof root.userData.layer === 'string' ? root.userData.layer : '';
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
    const merged = mergeBatch(prepared);
    for (const g of prepared) g.dispose();
    if (!merged) continue;
    computeBatchBounds(merged);

    const first = bucket.meshes[0];
    const material = createBucketMaterial(bucket.kind, first);
    const mesh =
      spatial && bucket.kind === 'solid-pbr'
        ? tileOpaque(merged, material)
        : new THREE.Mesh(merged, material);
    mesh.name = `${root.name || 'detail'}-batch-${batches}`;
    copyMeshRenderProps(mesh, first);
    if (bucket.kind === 'solid-glass') nightStyle.apply(mesh, night());

    root.add(mesh);
    retireMeshes(bucket.meshes, root);
    batches++;
    removedDraws += bucket.meshes.length - 1;
  }

  return { batches, removedDraws };
}

const SPORTS_TRACK_SURFACES = new Set([
  'track',
  'trackAlt',
  'trackApron',
  'fieldGreen',
  'fieldStripe',
  'goalNet',
  'seatYellow',
]);
const SPORTS_COURT_SURFACES = new Set(['courtGreen', 'courtKey', 'goalNet']);
const SPORTS_NODES = new Map([
  ['north-campus-sports', new Set(['pitch', 'track', 'trackApron'])],
  ['sports-east-track', SPORTS_TRACK_SURFACES],
  ['sports-west-track', SPORTS_TRACK_SURFACES],
  ['basketball-bank-897194442', SPORTS_COURT_SURFACES],
  ['basketball-bank-east', SPORTS_COURT_SURFACES],
]);
const STATIC_ROAD_NAME =
  /^(roads(?:[._]?\d+)?|infra-approach-.+|paving-.+|site-.+)$/;

function sportsSignature(
  mesh: THREE.Mesh,
  surfaces: Set<string>,
): string | null {
  const material = mesh.material;
  const geometry = mesh.geometry;
  if (
    mesh instanceof THREE.SkinnedMesh ||
    mesh instanceof THREE.InstancedMesh ||
    !(material instanceof THREE.MeshStandardMaterial) ||
    !surfaces.has(material.name) ||
    material.vertexColors ||
    material.transparent ||
    material.opacity !== 1 ||
    !mesh.visible ||
    mesh.children.length ||
    geometry.hasAttribute('color') ||
    Object.keys(geometry.morphAttributes).length ||
    geometry.groups.length ||
    geometry.drawRange.start !== 0 ||
    geometry.drawRange.count !== Infinity ||
    Object.values(material).some((value) => value instanceof THREE.Texture)
  )
    return null;
  // Material colour is baked as linear RGB; every other serialized property must match.
  const properties: Record<string, unknown> = { ...material.toJSON() };
  delete properties.uuid;
  delete properties.name;
  delete properties.color;
  delete properties.metadata;
  if (mesh.matrixAutoUpdate) mesh.updateMatrix();
  return JSON.stringify({
    material: properties,
    matrix: mesh.matrix.elements,
    layers: mesh.layers.mask,
    order: mesh.renderOrder,
    castShadow: mesh.castShadow,
    receiveShadow: mesh.receiveShadow,
    frustumCulled: mesh.frustumCulled,
  });
}

/** Merge compatible colour variants within each named sports node, preserving its layer. */
export function batchSportsSurfaces(
  root: THREE.Object3D,
  finish?: (site: string, mat: THREE.MeshStandardMaterial) => THREE.Color,
) {
  const stats = { batches: 0, removedDraws: 0, colourBytes: 0 };
  const parents: THREE.Object3D[] = [];
  root.traverse((object) => {
    if (SPORTS_NODES.has(object.name)) parents.push(object);
  });
  for (const parent of parents) {
    const buckets = new Map<string, THREE.Mesh[]>();
    for (const child of parent.children) {
      if (!(child instanceof THREE.Mesh)) continue;
      const key = sportsSignature(child, SPORTS_NODES.get(parent.name)!);
      if (key === null) continue;
      const bucket = buckets.get(key) ?? [];
      bucket.push(child);
      buckets.set(key, bucket);
    }
    for (const meshes of buckets.values()) {
      if (meshes.length < 2) continue;
      const inputs = meshes.map((mesh) => {
        const geometry = batchInput(mesh.geometry);
        const surface = mesh.material as THREE.MeshStandardMaterial;
        const colour = finish?.(parent.name, surface) ?? surface.color;
        const count = geometry.getAttribute('position').count;
        const rgb = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) {
          rgb[i * 3] = colour.r;
          rgb[i * 3 + 1] = colour.g;
          rgb[i * 3 + 2] = colour.b;
        }
        geometry.setAttribute('color', new THREE.BufferAttribute(rgb, 3));
        return geometry;
      });
      const geometry = mergeGeometries(inputs, false);
      for (const input of inputs) input.dispose();
      if (!geometry) continue;
      computeBatchBounds(geometry);
      const first = meshes[0];
      const material = (first.material as THREE.MeshStandardMaterial).clone();
      material.name = 'trackSurfaceColours';
      if (finish) finishPlayingSurface(material);
      material.color.setRGB(1, 1, 1);
      material.vertexColors = true;
      const merged = new THREE.Mesh(geometry, material);
      merged.name = `${parent.name}-colours`;
      copyMeshRenderProps(merged, first, true);
      parent.add(merged);
      retireMeshes(meshes, root);
      stats.batches++;
      stats.removedDraws += meshes.length - 1;
      stats.colourBytes += geometry.getAttribute('color').array.byteLength;
    }
  }
  return stats;
}

function staticSignature(mesh: THREE.Mesh) {
  const g = mesh.geometry;
  const m = mesh.material;
  if (mesh.matrixAutoUpdate) mesh.updateMatrix();
  if (
    mesh instanceof THREE.InstancedMesh ||
    mesh instanceof THREE.SkinnedMesh ||
    !(m instanceof THREE.MeshStandardMaterial) ||
    m.transparent ||
    m.opacity !== 1 ||
    !mesh.visible ||
    mesh.children.length ||
    !mesh.matrix.equals(IDENTITY) ||
    g.groups.length ||
    Object.keys(g.morphAttributes).length ||
    g.drawRange.start !== 0 ||
    g.drawRange.count !== Infinity ||
    Object.values(g.attributes).some(
      (a) => !(a instanceof THREE.BufferAttribute),
    )
  )
    return null;
  return JSON.stringify({
    // Identity retains textures, uniforms, shader hooks and day/night updates.
    material: m.uuid,
    indexed: g.index !== null,
    attributes: attributeSignature(g, false),
    layers: mesh.layers.mask,
    order: mesh.renderOrder,
    cast: mesh.castShadow,
    receive: mesh.receiveShadow,
    culled: mesh.frustumCulled,
  });
}

function tileOpaque(
  g: THREE.BufferGeometry,
  material: THREE.MeshStandardMaterial,
) {
  const tiles = roadTiles(g, 72);
  if (tiles.length === 1) return new THREE.Mesh(g, material);
  const vertices = tiles.reduce(
    (sum, t) => sum + t.attributes.position.count,
    0,
  );
  const batch = new THREE.BatchedMesh(
    tiles.length,
    vertices,
    g.index!.count,
    material,
  );
  for (const t of tiles) {
    computeBatchBounds(t);
    batch.addInstance(batch.addGeometry(t));
    t.dispose();
  }
  batch.computeBoundingSphere();
  batch.computeBoundingBox();
  cullStaticBoxes(batch);
  registerWallTiles(batch, g);
  g.dispose();
  return batch;
}

/** Static details already share world space. A draw can span multiple
 * sites only when all render state, material (including any contact map)
 * and layer visibility are shared. Keep a box per site for each camera. */
export async function batchCampusFitments(
  root: THREE.Group,
  multiDraw: boolean,
  yieldLoading: () => Promise<void>,
) {
  const groups = new Map<string, THREE.Mesh[]>();
  let start = performance.now();
  for (const mesh of root.children) {
    if (
      !(mesh instanceof THREE.Mesh) ||
      mesh instanceof THREE.BatchedMesh ||
      typeof mesh.userData.GXU_Fitment !== 'string' ||
      typeof mesh.userData.layer !== 'string' ||
      !mesh.geometry.index ||
      !mesh.frustumCulled ||
      mesh.customDepthMaterial ||
      mesh.customDistanceMaterial
    )
      continue;
    if (performance.now() - start > 8) {
      await yieldLoading();
      start = performance.now();
    }
    // Retain the full coordinates. Normalization happens at attribute fetch,
    // before interpolation and all the existing surface and lighting shaders.
    packUnitAttribute(mesh.geometry, 'normal');
    packUnitAttribute(mesh.geometry, 'color');
    if (!multiDraw) continue;
    const signature = staticSignature(mesh);
    if (!signature) continue;
    const key = mesh.userData.layer + '|' + signature;
    const meshes = groups.get(key) ?? [];
    meshes.push(mesh);
    groups.set(key, meshes);
  }

  let removed = 0;
  for (const meshes of groups.values()) {
    const first = meshes[0];
    if (meshes.length < 3 || Array.isArray(first.material)) continue;
    const vertices = meshes.reduce(
      (sum, m) => sum + m.geometry.attributes.position.count,
      0,
    );
    const indices = meshes.reduce((sum, m) => sum + m.geometry.index!.count, 0);
    const batch = new THREE.BatchedMesh(
      meshes.length,
      vertices,
      indices,
      first.material,
    );
    batch.name = `fitments-${first.userData.layer}-${removed}`;
    batch.userData.layer = first.userData.layer;
    copyMeshRenderProps(batch, first);
    try {
      for (const mesh of meshes) {
        batch.addInstance(batch.addGeometry(mesh.geometry));
        if (performance.now() - start > 8) {
          await yieldLoading();
          start = performance.now();
        }
      }
      batch.computeBoundingBox();
      batch.computeBoundingSphere();
      const matName = first.material.name;
      const fitmentRangeSq =
        matName === 'campusVehicle'
          ? 550 * 550
          : matName === 'campusHedge' || matName === 'campusGardenLamp'
            ? 700 * 700
            : 0;
      cullStaticBoxes(batch, fitmentRangeSq);
    } catch (error) {
      // Not yet attached. The load handler releases the original meshes.
      batch.dispose();
      throw error;
    }
    root.add(batch);
    retireMeshes(meshes, root);
    removed += meshes.length - 1;
  }
  return removed;
}

/** Batch static road/site surfaces; replaceable corridor and bridge LODs stay separate. */
export function batchStaticRoadSurfaces(root: THREE.Object3D) {
  const buckets = new Map<string, THREE.Mesh[]>();
  for (const parent of root.children.slice()) {
    if (parent.matrixAutoUpdate) parent.updateMatrix();
    if (
      !STATIC_ROAD_NAME.test(parent.name) ||
      parent.userData.layer !== 'roads' ||
      !parent.visible ||
      !parent.matrix.equals(IDENTITY) ||
      parent.renderOrder !== 0
    )
      continue;
    if (parent.userData.campusTerrainNormals === true) {
      // Keep the baked tile out of the global merge. Its layer owner must
      // survive batchBaseCampus retiring the single-primitive Mesh.
      if (parent instanceof THREE.Mesh) {
        const owner = new THREE.Group();
        owner.name = parent.name;
        owner.userData = parent.userData;
        parent.name = '';
        root.add(owner);
        owner.add(parent);
      }
      continue;
    }
    // glTF represents a one-material node as a Mesh, multiple materials as a Group.
    for (const child of parent instanceof THREE.Mesh
      ? [parent]
      : parent.children) {
      if (!(child instanceof THREE.Mesh)) continue;
      const key = staticSignature(child);
      if (key === null) continue;
      const meshes = buckets.get(key) ?? [];
      meshes.push(child);
      buckets.set(key, meshes);
    }
  }
  const combined = new THREE.Group();
  combined.name = 'static-road-surfaces';
  combined.userData.layer = 'roads';
  root.add(combined);
  let removedDraws = 0;
  const retired: THREE.Mesh[] = [];
  for (const meshes of buckets.values()) {
    if (meshes.length < 2) continue;
    const geometry = mergeBatch(meshes.map((m) => m.geometry));
    if (!geometry) continue;
    computeBatchBounds(geometry);
    const first = meshes[0];
    const merged = new THREE.Mesh(geometry, first.material);
    merged.name = `${combined.name}-${combined.children.length}`;
    copyMeshRenderProps(merged, first);
    combined.add(merged);
    retired.push(...meshes);
    removedDraws += meshes.length - 1;
  }
  if (!combined.children.length) root.remove(combined);
  else retireMeshes(retired, root);
  return removedDraws;
}
