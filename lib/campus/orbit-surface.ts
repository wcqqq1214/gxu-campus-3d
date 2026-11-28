import { Mesh, Raycaster, type Object3D, type Vector3 } from 'three';

/** Resolve the orbit pivot on rendered base or streamed geometry, including ordinary roofs. */
export function orbitSurfaceDistance(
  origin: Vector3,
  direction: Vector3,
  far: number,
  roots: Iterable<Object3D>,
) {
  const ray = new Raycaster(origin, direction, 0, far);
  const meshes: Mesh[] = [];
  for (const root of roots) {
    if (!root.visible) continue;
    root.updateWorldMatrix(true, true);
    root.traverseVisible((object) => {
      if (object instanceof Mesh) meshes.push(object);
    });
  }
  return ray.intersectObjects(meshes, false)[0]?.distance;
}
