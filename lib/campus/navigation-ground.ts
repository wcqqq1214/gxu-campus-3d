import {
  BackSide,
  Box3,
  DoubleSide,
  FrontSide,
  Matrix4,
  Mesh,
  Ray,
  Vector3,
  type BufferGeometry,
  type Object3D,
} from 'three';
import { AVERAGE, MeshBVH } from 'three-mesh-bvh';

export interface NavigationGround {
  readonly maxElevation?: number;
  heightAt(x: number, z: number, eyeY?: number): number;
  /** First entry into the ground, measured in world metres along a unit ray. */
  hitDistance(origin: Vector3, direction: Vector3, limit: number): number;
  ceilingDistance(origin: Vector3, direction: Vector3, limit: number): number;
  obstructionDistance(
    origin: Vector3,
    direction: Vector3,
    limit: number,
    clearance?: number,
  ): number;
}

interface Surface {
  overpass: boolean;
  geometry: BufferGeometry;
  bounds: Box3;
  world: Matrix4;
  inverse: Matrix4;
  tree?: MeshBVH;
}

function treeFor(surface: Surface) {
  return (surface.tree ??= new MeshBVH(surface.geometry, {
    indirect: true,
    strategy: AVERAGE,
    targetLeafSize: 24,
  }));
}

/** Index the final decoded terrain without changing the indices used by the renderer. */
export function createNavigationGround(floorY: number) {
  const surfaces: Surface[] = [];
  let overpasses: Surface[] = [];
  const path = new Ray(),
    ray = new Ray(),
    point = new Vector3(),
    above = new Vector3();
  const down = new Vector3(0, -1, 0);
  let ceiling = floorY + 1;
  function reaches(box: Box3, far: number) {
    const { origin, direction } = path;
    if (
      (origin.x < box.min.x && direction.x <= 0) ||
      (origin.x > box.max.x && direction.x >= 0) ||
      (origin.z < box.min.z && direction.z <= 0) ||
      (origin.z > box.max.z && direction.z >= 0)
    )
      return false;
    // intersectBox returns the exit when the ray starts inside.
    return (
      box.containsPoint(path.origin) ||
      (path.intersectBox(box, point) !== null &&
        point.distanceToSquared(path.origin) <= far * far)
    );
  }
  function distance(
    limit: number,
    query: 'height' | 'sight' | 'foot',
    eyeY = Infinity,
  ) {
    const { origin, direction } = path;
    let nearest = Infinity;
    if (direction.y < 0) {
      const floor = (floorY - origin.y) / direction.y;
      if (floor >= 0 && floor <= limit) nearest = floor;
    }
    const fallback = nearest;
    let overhead = Infinity;
    for (const surface of surfaces) {
      if (query === 'height') {
        const b = surface.bounds;
        if (
          origin.x < b.min.x ||
          origin.x > b.max.x ||
          origin.z < b.min.z ||
          origin.z > b.max.z
        )
          continue;
        if (surface.overpass) {
          if (nearest === fallback && b.max.y <= ceiling - Math.min(nearest, overhead))
            continue;
        } else if (b.max.y <= ceiling - nearest) {
          continue;
        }
      }
      if (!reaches(surface.bounds, Math.min(nearest, limit))) continue;
      ray.copy(path);
      // A foot on the surface can round just behind the face. Back up only
      // the test ray so travel is still measured from the original foot.
      if (query === 'foot' || (surface.overpass && query === 'sight'))
        ray.origin.addScaledVector(direction, -1e-8);
      ray.applyMatrix4(surface.inverse);
      const hit = treeFor(surface).raycastFirst(
        ray,
        query === 'height' ? DoubleSide : FrontSide,
      );
      if (!hit) continue;
      const d = point
        .copy(hit.point)
        .applyMatrix4(surface.world)
        .distanceTo(origin);
      if (surface.overpass && point.y > eyeY) overhead = Math.min(overhead, d);
      else if (d <= limit) nearest = Math.min(nearest, d);
    }
    // A deck alone is still ground. Only a real lower hit allows passage below.
    return nearest === fallback ? Math.min(nearest, overhead) : nearest;
  }
  function firstCeiling(limit: number) {
    let nearest = Infinity;
    for (const surface of overpasses) {
      if (!reaches(surface.bounds, Math.min(nearest, limit))) continue;
      ray.copy(path).applyMatrix4(surface.inverse);
      const hit = treeFor(surface).raycastFirst(ray, BackSide);
      if (!hit) continue;
      const d = point
        .copy(hit.point)
        .applyMatrix4(surface.world)
        .distanceTo(path.origin);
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
    clearance = 0,
  ) {
    path.set(origin, direction);
    let nearest = distance(limit, 'foot');
    // A rising eye can cross a deck while the foot stays below it.
    if (overpasses.length && direction.y > 0 && clearance > 0) {
      path.origin.y += clearance;
      nearest = Math.min(nearest, firstCeiling(Math.min(nearest, limit)));
      path.origin.copy(origin);
    }
    if (Math.hypot(direction.x, direction.z) < 1e-10) return nearest;
    const box = new Box3(),
      a = new Vector3(),
      b = new Vector3(),
      c = new Vector3();
    function reachesProjection() {
      box.min.y = -Infinity;
      return reaches(box, Math.min(nearest, limit));
    }
    function checkEdge(start: Vector3, end: Vector3, overpass: boolean) {
      const ex = end.x - start.x,
        ez = end.z - start.z;
      const cross = direction.x * ez - direction.z * ex;
      if (Math.abs(cross) < 1e-12) return;
      const x = start.x - origin.x,
        z = start.z - origin.z;
      const t = (x * ez - z * ex) / cross;
      if (t < 0 || t > limit || t >= nearest) return;
      const u = (x * direction.z - z * direction.x) / cross;
      if (u < 0 || u > 1) return;
      const footY = origin.y + t * direction.y;
      const edgeY = start.y + u * (end.y - start.y);
      // Pass beneath a deck only when the eye also clears its edge.
      if (overpass && edgeY > footY + clearance) return;
      if (edgeY > footY + 1e-8) nearest = t;
    }
    for (const surface of surfaces) {
      const { world, overpass } = surface;
      box.copy(surface.bounds);
      if (!reachesProjection()) continue;
      treeFor(surface).shapecast({
        intersectsBounds(bounds) {
          box.copy(bounds).applyMatrix4(world);
          return reachesProjection();
        },
        intersectsTriangle(triangle) {
          a.copy(triangle.a).applyMatrix4(world);
          b.copy(triangle.b).applyMatrix4(world);
          c.copy(triangle.c).applyMatrix4(world);
          checkEdge(a, b, overpass);
          checkEdge(b, c, overpass);
          checkEdge(c, a, overpass);
          return nearest === 0;
        },
      });
    }
    return nearest;
  }
  return {
    get maxElevation() {
      return ceiling - 1;
    },
    ceilingDistance(origin: Vector3, direction: Vector3, limit: number) {
      path.set(origin, direction);
      return firstCeiling(limit);
    },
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
        const { geometry } = mesh;
        const world = mesh.matrixWorld.clone();
        // glTF accessor bounds can miss decoded vertices. Allow for rounding
        // at transformed faces and segment endpoints in the broad phase only.
        const bounds = new Box3()
          .setFromBufferAttribute(geometry.attributes.position)
          .applyMatrix4(world)
          .expandByScalar(1e-8);
        ceiling = Math.max(ceiling, bounds.max.y + 1);
        surfaces.push({
          overpass:
            owner?.userData.layer === 'navigation' &&
            owner.name.startsWith('navigation-overpass-'),
          geometry,
          bounds,
          world,
          inverse: world.clone().invert(),
        });
      });
      surfaces.sort((a, b) => b.bounds.max.y - a.bounds.max.y);
      overpasses = surfaces.filter((surface) => surface.overpass);
    },
    heightAt(x: number, z: number, eyeY = Infinity) {
      above.set(x, ceiling, z);
      path.set(above, down);
      return ceiling - distance(Infinity, 'height', eyeY);
    },
    hitDistance(origin: Vector3, direction: Vector3, limit: number) {
      path.set(origin, direction);
      return distance(limit, 'sight');
    },
  };
}
