import * as THREE from 'three';
import { disposeObject } from './resources.ts';
import { isFeaturedBuilding } from './navigation.ts';
import { buildingSelectionEdges } from './teaching-three-outline.ts';
import type { Building, Landmark } from './types';
import type { StreamAsset } from './streaming';

export function clearSelection(group: THREE.Group) {
  for (const c of group.children.slice()) {
    group.remove(c);
    disposeObject(c);
  }
}

function selectionRing(radius: number, center: number[], elevation: number) {
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(radius, radius + 0.6, 64),
    new THREE.MeshBasicMaterial({
      color: '#d9ae56',
      transparent: true,
      opacity: 0.8,
      side: THREE.DoubleSide,
      depthWrite: false,
    }),
  );
  ring.rotation.x = -Math.PI / 2;
  ring.position.set(center[0], elevation + 0.6, -center[1]);
  return ring;
}

export function highlightLandmark(highlight: THREE.Group, l: Landmark) {
  clearSelection(highlight);
  // Bridges are already distinct; a ring would cut across them.
  if (l.placeKind !== 'bridge') {
    const [x0, y0, x1, y1] = l.bounds;
    const radius = Math.max(12, Math.hypot(x1 - x0, y1 - y0) * 0.54);
    highlight.add(selectionRing(radius, l.center, l.elevation));
  }
}

export function highlightBuilding(
  highlight: THREE.Group,
  b: Building,
  baseRoot: THREE.Object3D | null,
  zones: StreamAsset[],
) {
  clearSelection(highlight);
  const featured = isFeaturedBuilding(b.id);
  const edges = buildingSelectionEdges(b, baseRoot, zones);
  if (edges) {
    const outline = new THREE.LineSegments(
      edges,
      new THREE.LineBasicMaterial({
        color: '#e0b552',
        transparent: true,
        opacity: 0.95,
        // Tour stops have a visible name tag. Keep hidden wings behind
        // the facade, retaining through-wall outlines for unlabelled results.
        depthTest: featured,
        depthWrite: false,
      }),
    );
    outline.renderOrder = 10;
    highlight.add(outline);
  }
  const [x0, y0, x1, y1] = b.modelBounds ?? b.bounds;
  // The catalogue centre can lie on a single wing of a multi-building site.
  // The camera and the projected name use the midpoint of its full bounds.
  const center = [(x0 + x1) / 2, (y0 + y1) / 2];
  const radius = Math.max(10, Math.hypot(x1 - x0, y1 - y0) * 0.54);
  highlight.add(selectionRing(radius, center, b.elevation));
}
