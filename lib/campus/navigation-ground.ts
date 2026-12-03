import {
  Box3,
  DoubleSide,
  FrontSide,
  Matrix4,
  Mesh,
  Ray,
  Vector3,
  type Object3D,
} from 'three';
import { MeshBVH } from 'three-mesh-bvh';

export interface NavigationGround {
  heightAt(x: number, z: number): number;
  /** First entry into the ground, measured in world metres along a unit ray. */
  hitDistance(origin: Vector3, direction: Vector3, limit: number): number;
  obstructionDistance(
    origin: Vector3,
    direction: Vector3,
    limit: number,
  ): number;
}

/** Index the final decoded terrain without changing the indices used by the renderer. */
export function createNavigationGround(floorY: number) {
  const surfaces: { tree: MeshBVH; world: Matrix4; inverse: Matrix4 }[] = [];
  const ray = new Ray(),
    point = new Vector3(),
    above = new Vector3();
  const down = new Vector3(0, -1, 0);
  let ceiling = floorY + 1;
  function distance(
    origin: Vector3,
    direction: Vector3,
    limit: number,
    twoSided: boolean,
  ) {
    let nearest = Infinity;
    if (direction.y < 0) {
      const floor = (floorY - origin.y) / direction.y;
      if (floor >= 0 && floor <= limit) nearest = floor;
    }
    for (const { tree, world, inverse } of surfaces) {
      ray.set(origin, direction).applyMatrix4(inverse);
      const hit = tree.raycastFirst(ray, twoSided ? DoubleSide : FrontSide);
      if (!hit) continue;
      const d = point.copy(hit.point).applyMatrix4(world).distanceTo(origin);
      if (d <= limit) nearest = Math.min(nearest, d);
    }
    return nearest;
  }
  // Open terrain edges (cuts and the campus perimeter) can sit entirely above
  // a ray. Also intersect their vertical projections up to the first face hit.
  function obstructionDistance(
    origin: Vector3,
    direction: Vector3,
    limit: number,
  ) {
    let nearest = distance(origin, direction, limit, false);
    if (Math.hypot(direction.x, direction.z) < 1e-10) return nearest;
    const path = new Ray(origin, direction);
    const box = new Box3(),
      a = new Vector3(),
      b = new Vector3(),
      c = new Vector3();
    function checkEdge(start: Vector3, end: Vector3) {
      const ex = end.x - start.x,
        ez = end.z - start.z;
      const cross = direction.x * ez - direction.z * ex;
      if (Math.abs(cross) < 1e-12) return;
      const x = start.x - origin.x,
        z = start.z - origin.z;
      const t = (x * ez - z * ex) / cross;
      if (t < 0 || t > limit || t >= nearest) return;
      const u = (x * direction.z - z * direction.x) / cross;
      if (
        u >= 0 &&
        u <= 1 &&
        start.y + u * (end.y - start.y) > origin.y + t * direction.y + 1e-8
      )
        nearest = t;
    }
    for (const { tree, world } of surfaces) {
      tree.shapecast({
        intersectsBounds(bounds) {
          box.copy(bounds).applyMatrix4(world);
          const far = Math.min(nearest, limit);
          const bottom = Math.min(origin.y, origin.y + direction.y * far);
          if (box.max.y < bottom) return false;
          box.min.y = Math.min(box.min.y, bottom);
          return (
            box.containsPoint(origin) ||
            (path.intersectBox(box, point) !== null &&
              point.distanceToSquared(origin) <= far * far)
          );
        },
        intersectsTriangle(triangle) {
          a.copy(triangle.a).applyMatrix4(world);
          b.copy(triangle.b).applyMatrix4(world);
          c.copy(triangle.c).applyMatrix4(world);
          checkEdge(a, b);
          checkEdge(b, c);
          checkEdge(c, a);
          return nearest === 0;
        },
      });
    }
    return nearest;
  }
  return {
    obstructionDistance,
    attach(root: Object3D) {
      surfaces.length = 0;
      ceiling = floorY + 1;
      root.updateWorldMatrix(true, true);
      root.traverse((mesh) => {
        if (!(mesh instanceof Mesh)) return;
        let owner: Object3D | null = mesh;
        while (owner && !owner.userData.layer) owner = owner.parent;
        if (!['terrain', 'navigation'].includes(owner?.userData.layer)) return;
        const tree = new MeshBVH(mesh.geometry, { indirect: true });
        const world = mesh.matrixWorld.clone();
        const box = tree.getBoundingBox(new Box3()).applyMatrix4(world);
        ceiling = Math.max(ceiling, box.max.y + 1);
        surfaces.push({ tree, world, inverse: world.clone().invert() });
      });
    },
    heightAt(x: number, z: number) {
      above.set(x, ceiling, z);
      return ceiling - distance(above, down, Infinity, true);
    },
    hitDistance(origin: Vector3, direction: Vector3, limit: number) {
      return distance(origin, direction, limit, false);
    },
  };
}
