import {
  BatchedMesh,
  Box3,
  InstancedMesh,
  Matrix4,
  Mesh,
  Ray,
  Raycaster,
  SkinnedMesh,
  Vector3,
  type BufferGeometry,
  type Material,
  type Object3D,
} from 'three';
import { AVERAGE, MeshBVH } from 'three-mesh-bvh';

interface StaticMeshEntry {
  mesh: Mesh;
  box: Box3;
  inverse: Matrix4;
}

interface StaticRootEntry {
  box: Box3;
  entries: StaticMeshEntry[];
}

const staticRootCache = new WeakMap<Object3D, StaticRootEntry>();
const bvhCache = new WeakMap<BufferGeometry, MeshBVH>();

function isVisibleWithin(object: Object3D, ancestor: Object3D) {
  let current: Object3D | null = object;
  while (current) {
    if (!current.visible) return false;
    if (current === ancestor) return true;
    current = current.parent;
  }
  return true;
}

function boxDistanceSq(
  ray: Ray,
  box: Box3,
  origin: Vector3,
  hitPoint: Vector3,
) {
  if (box.isEmpty()) return Infinity;
  if (box.containsPoint(origin)) return 0;
  if (ray.intersectBox(box, hitPoint) === null) return Infinity;
  return hitPoint.distanceToSquared(origin);
}

function meshWorldBounds(object: Mesh, target: Box3) {
  if (object instanceof BatchedMesh) {
    if (!object.boundingBox) object.computeBoundingBox();
    const box = object.boundingBox;
    if (!box || box.isEmpty()) return false;
    target.copy(box).applyMatrix4(object.matrixWorld);
    return true;
  }
  if (!object.geometry.boundingBox) object.geometry.computeBoundingBox();
  const box = object.geometry.boundingBox;
  if (!box || box.isEmpty()) return false;
  target.copy(box).applyMatrix4(object.matrixWorld);
  return true;
}

function getStaticRootEntry(root: Object3D): StaticRootEntry {
  let cached = staticRootCache.get(root);
  if (cached) return cached;
  const box = new Box3();
  const entries: StaticMeshEntry[] = [];
  root.traverse((object) => {
    if (!(object instanceof Mesh)) return;
    const worldBox = new Box3();
    if (!meshWorldBounds(object, worldBox)) return;
    box.union(worldBox);
    entries.push({
      mesh: object,
      box: worldBox,
      inverse: object.matrixWorld.clone().invert(),
    });
  });
  cached = { box, entries };
  staticRootCache.set(root, cached);
  return cached;
}

function canUseBVH(mesh: Mesh): mesh is Mesh<BufferGeometry, Material> {
  return (
    !(mesh instanceof InstancedMesh) &&
    !(mesh instanceof SkinnedMesh) &&
    !(mesh instanceof BatchedMesh) &&
    !Array.isArray(mesh.material) &&
    mesh.geometry.groups.length === 0 &&
    mesh.geometry.drawRange.start === 0 &&
    mesh.geometry.drawRange.count === Infinity &&
    Boolean(mesh.geometry.getAttribute('position'))
  );
}

function getBVH(geometry: BufferGeometry) {
  let bvh = bvhCache.get(geometry);
  if (!bvh) {
    bvh = new MeshBVH(geometry, {
      indirect: true,
      strategy: AVERAGE,
      targetLeafSize: 24,
    });
    bvhCache.set(geometry, bvh);
  }
  return bvh;
}

/** Resolve the orbit pivot on rendered base or streamed geometry, including ordinary roofs. */
export function orbitSurfaceDistance(
  origin: Vector3,
  direction: Vector3,
  far: number,
  roots: Iterable<Object3D>,
) {
  const ray = new Ray(origin, direction);
  const hitPoint = new Vector3();
  const localRay = new Ray();
  const worldPoint = new Vector3();
  const tempBox = new Box3();
  const farSq = far * far;
  const candidates: { mesh: Mesh; inverse: Matrix4; boxDistSq: number }[] = [];

  for (const root of roots) {
    if (!root.visible) continue;
    if (!root.matrixWorldAutoUpdate) {
      const entry = getStaticRootEntry(root);
      const rootDistSq = boxDistanceSq(ray, entry.box, origin, hitPoint);
      if (rootDistSq > farSq) continue;
      for (const item of entry.entries) {
        if (!isVisibleWithin(item.mesh, root)) continue;
        const dSq = boxDistanceSq(ray, item.box, origin, hitPoint);
        if (dSq <= farSq) {
          candidates.push({
            mesh: item.mesh,
            inverse: item.inverse,
            boxDistSq: dSq,
          });
        }
      }
      continue;
    }
    root.updateWorldMatrix(true, true);
    root.traverseVisible((object) => {
      if (!(object instanceof Mesh)) return;
      if (!meshWorldBounds(object, tempBox)) return;
      const dSq = boxDistanceSq(ray, tempBox, origin, hitPoint);
      if (dSq <= farSq) {
        candidates.push({
          mesh: object,
          inverse: object.matrixWorld.clone().invert(),
          boxDistSq: dSq,
        });
      }
    });
  }

  candidates.sort((a, b) => a.boxDistSq - b.boxDistSq);
  let best = Infinity;
  let fallbackRaycaster: Raycaster | null = null;
  for (const { mesh, inverse, boxDistSq } of candidates) {
    const limit = Math.min(best, far);
    if (boxDistSq > limit * limit) break;
    if (canUseBVH(mesh)) {
      const bvh = getBVH(mesh.geometry);
      localRay.copy(ray).applyMatrix4(inverse);
      const hit = bvh.raycastFirst(localRay, mesh.material.side);
      if (hit) {
        const d = worldPoint
          .copy(hit.point)
          .applyMatrix4(mesh.matrixWorld)
          .distanceTo(origin);
        if (d <= far && d < best) best = d;
      }
    } else {
      fallbackRaycaster ??= new Raycaster(origin, direction, 0, far);
      fallbackRaycaster.far = limit;
      const hits = fallbackRaycaster.intersectObject(mesh, false);
      if (hits.length && hits[0].distance < best) best = hits[0].distance;
    }
  }
  return best <= far ? best : undefined;
}
