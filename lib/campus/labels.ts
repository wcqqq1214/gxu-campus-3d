import { Box3, Mesh, Vector3, type Object3D } from 'three';
import { buildingFootprints } from './building-footprints.ts';
import type { Building, Landmark } from './types';

export function landmarkLabelAnchor(
  landmark: Landmark | Building,
  model?: Object3D,
) {
  const bounds =
    ('modelBounds' in landmark && landmark.modelBounds) || landmark.bounds;
  const fallback = new Vector3(
    (bounds[0] + bounds[2]) / 2,
    landmark.elevation + landmark.height + 0.6,
    -(bounds[1] + bounds[3]) / 2,
  );
  if (!model) return fallback;
  model.updateWorldMatrix(true, true);
  const all = new Box3().setFromObject(model);
  if (all.isEmpty()) return fallback;
  const roof = new Box3();
  const point = new Vector3();
  // Ignore entry aprons, landscaping and low wings when finding the body centre.
  const threshold = all.max.y - Math.max(3, landmark.height * 0.3);
  model.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    const positions = o.geometry.getAttribute('position');
    for (let i = 0; i < positions.count; i++) {
      point.fromBufferAttribute(positions, i).applyMatrix4(o.matrixWorld);
      if (point.y >= threshold) roof.expandByPoint(point);
    }
  });
  const box = roof.isEmpty() ? all : roof;
  return new Vector3(
    (box.min.x + box.max.x) / 2,
    box.max.y + 0.6,
    (box.min.z + box.max.z) / 2,
  );
}

// Test the part of the sight line between the ground floor and the roof.
// A crossing can enter a wall from either side of a courtyard. If it never
// crosses a wall, the starting point determines whether it passes through
// the roof or stays in a void.
function crossesPlan(
  rings: number[][][],
  x: number,
  n: number,
  u: number,
  v: number,
) {
  let inside = false;
  const dx = u - x,
    dn = v - n;
  for (const ring of rings) {
    let a = ring[ring.length - 1];
    for (const b of ring) {
      const ex = b[0] - a[0],
        en = b[1] - a[1];
      if (a[1] > n !== b[1] > n && x < a[0] + (ex * (n - a[1])) / en)
        inside = !inside;
      const det = dx * en - dn * ex;
      if (det !== 0) {
        const px = a[0] - x,
          pn = a[1] - n;
        const t = (px * en - pn * ex) / det;
        const s = (px * dn - pn * dx) / det;
        if (t > 0 && t < 1 && s >= 0 && s < 1) return true;
      }
      a = b;
    }
  }
  return inside;
}

/** The map already has building sections in metres. Reuse these small
 * outlines for captions, without raycasting every streamed facade. */
export function labelOcclusion(buildings: Building[]) {
  const walls = buildings
    .flatMap((b) =>
      buildingFootprints(b).flatMap((section) =>
        section.roofOnly
          ? []
          : section.polygons.map((rings) => {
              let left = Infinity,
                right = -Infinity,
                south = Infinity,
                north = -Infinity;
              for (const [x, n] of rings[0]) {
                left = Math.min(left, x);
                right = Math.max(right, x);
                south = Math.min(south, n);
                north = Math.max(north, n);
              }
              return {
                b,
                rings,
                left,
                right,
                south,
                north,
                top: b.elevation + section.height,
              };
            }),
      ),
    )
    .sort((a, b) => b.top - a.top);
  return (from: Vector3, to: Vector3, place: Landmark | Building) => {
    const host = 'polygons' in place ? place.id : place.osmId;
    const low = Math.min(from.y, to.y),
      high = Math.max(from.y, to.y);
    const dx = to.x - from.x,
      dy = to.y - from.y,
      dn = from.z - to.z;
    const minX = Math.min(from.x, to.x),
      maxX = Math.max(from.x, to.x);
    const minN = Math.min(-from.z, -to.z),
      maxN = Math.max(-from.z, -to.z);
    for (const w of walls) {
      if (w.top <= low) break;
      if (w.right < minX || w.left > maxX || w.north < minN || w.south > maxN)
        continue;
      const floor = w.b.elevation;
      if (floor >= high || w.b.landmark === place.id || w.b.id === host)
        continue;
      const a =
        dy === 0 ? 0 : Math.max(0, ((dy > 0 ? floor : w.top) - from.y) / dy);
      const b =
        dy === 0 ? 1 : Math.min(1, ((dy > 0 ? w.top : floor) - from.y) / dy);
      const x = from.x + a * dx,
        u = from.x + b * dx;
      if (Math.max(x, u) < w.left || Math.min(x, u) > w.right) continue;
      const n = -from.z + a * dn,
        v = -from.z + b * dn;
      if (Math.max(n, v) < w.south || Math.min(n, v) > w.north) continue;
      if (crossesPlan(w.rings, x, n, u, v)) return true;
    }
    return false;
  };
}
