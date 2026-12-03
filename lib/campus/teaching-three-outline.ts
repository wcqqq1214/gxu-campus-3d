import * as THREE from 'three';
import type { Building } from './types';
import { footprintGeometry } from './scene-pointer.ts';
import type { StreamAsset } from './streaming';

export const THIRD_TEACHING = 'way/759132933';

// Separate Draco primitives may round a common wall junction a few millimetres apart.
const tolerance = 0.015;

function teachingThreeOutline(b: Building, chunk: THREE.Object3D) {
  const points: THREE.Vector2[] = [];
  function pointIndex(x: number, z: number) {
    const point = new THREE.Vector2(x, z);
    const found = points.findIndex((p) => p.distanceTo(point) < tolerance);
    if (found >= 0) return found;
    points.push(point);
    return points.length - 1;
  }

  const faces: { height: number; corners: number[] }[] = [];
  const heights: number[] = [];
  const [west, south, east, north] = b.bounds;
  chunk.updateWorldMatrix(true, true);
  chunk.traverse((mesh) => {
    if (
      !(mesh instanceof THREE.Mesh) ||
      mesh.material.name !== 'teaching23Roof'
    )
      return;
    const geometry = mesh.geometry;
    const positions = geometry.getAttribute('position');
    const index = geometry.getIndex();
    const count = index?.count ?? positions.count;
    for (let i = 0; i < count; i += 3) {
      const triangle = [i, i + 1, i + 2].map((j) =>
        new THREE.Vector3()
          .fromBufferAttribute(positions, index ? index.getX(j) : j)
          .applyMatrix4(mesh.matrixWorld),
      );
      const y = triangle[0].y;
      if (
        !triangle.every(
          (p) =>
            p.x >= west - tolerance &&
            p.x <= east + tolerance &&
            -p.z >= south - tolerance &&
            -p.z <= north + tolerance &&
            Math.abs(p.y - y) < tolerance,
        ) ||
        y <= b.elevation
      )
        continue;
      const height = heights.find((h) => Math.abs(h - y) < tolerance) ?? y;
      if (!heights.includes(height)) heights.push(height);
      faces.push({
        height,
        corners: triangle.map((p) => pointIndex(p.x, p.z)),
      });
    }
  });
  if (!faces.length) return null;

  // Roof rectangles meet at T-junctions. Split edges there before cancelling
  // shared spans, so the strips used to triangulate a roof never become gold lines.
  function spans(a: number, b: number) {
    const start = points[a],
      end = points[b];
    const edge = end.clone().sub(start);
    const length = edge.length();
    if (length < tolerance) return [];
    edge.divideScalar(length);
    return points
      .map((p, id) => {
        const offset = p.clone().sub(start);
        return {
          id,
          along: offset.dot(edge),
          across: Math.abs(offset.cross(edge)),
        };
      })
      .filter(
        (p) =>
          p.across < tolerance &&
          p.along >= -tolerance &&
          p.along <= length + tolerance,
      )
      .sort((p, q) => p.along - q.along)
      .map((p) => p.id);
  }

  const walls: number[] = [];
  let bottom = b.elevation;
  for (const top of heights.sort((a, b) => a - b)) {
    const rim = new Map<string, [number, number]>();
    for (const { height, corners } of faces) {
      if (height < top) continue;
      for (let k = 0; k < 3; k++) {
        const path = spans(corners[k], corners[(k + 1) % 3]);
        for (let i = 1; i < path.length; i++) {
          const a = path[i - 1],
            b = path[i];
          const key = a < b ? `${a}/${b}` : `${b}/${a}`;
          if (!rim.delete(key)) rim.set(key, [a, b]);
        }
      }
    }
    // The exposed walls of each storey band share vertices horizontally and
    // vertically. EdgesGeometry removes coplanar joints and keeps the roof step.
    for (const [a, c] of rim.values()) {
      const p = points[a],
        q = points[c];
      const p0 = [p.x, bottom, p.y],
        p1 = [p.x, top, p.y];
      const q0 = [q.x, bottom, q.y],
        q1 = [q.x, top, q.y];
      walls.push(...p0, ...q0, ...q1, ...p0, ...q1, ...p1);
    }
    bottom = top;
  }
  const shell = new THREE.BufferGeometry();
  shell.setAttribute('position', new THREE.Float32BufferAttribute(walls, 3));
  const outline = new THREE.EdgesGeometry(shell, 30);
  shell.dispose();
  return outline;
}

/** World-space edges. A selected Third Teaching Building waits for the base roof. */
export function buildingSelectionEdges(
  b: Building,
  base: THREE.Object3D | null,
  zones: StreamAsset[],
) {
  if (b.id === THIRD_TEACHING) {
    if (!base) return null;
    const id = zones.find((zone) => zone.featureIds?.includes(b.id))?.id;
    const chunk = id && base.getObjectByName(id);
    if (chunk) {
      const outline = teachingThreeOutline(b, chunk);
      if (outline) return outline;
    }
  }
  const footprint = footprintGeometry(b);
  const edges = new THREE.EdgesGeometry(footprint, 30);
  footprint.dispose();
  return edges.translate(0, b.elevation, 0);
}
