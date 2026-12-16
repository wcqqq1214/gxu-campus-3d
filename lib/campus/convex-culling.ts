import * as THREE from 'three';

interface ClosedPart {
  faces: number[];
  planes: THREE.Plane[];
  bounds: THREE.Box3;
  localSphere: THREE.Sphere;
}

/** Find small, closed, consistently outward convex solids in one material mesh. */
export function closedConvexParts(
  geometry: THREE.BufferGeometry,
): ClosedPart[] {
  const position = geometry.getAttribute('position'),
    index = geometry.index;
  if (!position || !index || index.count % 3) return [];
  const points: THREE.Vector3[] = [],
    canonical = new Int32Array(position.count),
    keys = new Map<string, number>();
  const posArr =
    position instanceof THREE.BufferAttribute && position.itemSize === 3
      ? position.array
      : null;
  for (let i = 0; i < position.count; i++) {
    const px = posArr ? posArr[i * 3] : position.getX(i);
    const py = posArr ? posArr[i * 3 + 1] : position.getY(i);
    const pz = posArr ? posArr[i * 3 + 2] : position.getZ(i);
    if (!Number.isFinite(px) || !Number.isFinite(py) || !Number.isFinite(pz))
      return [];
    const key = `${px},${py},${pz}`;
    let id = keys.get(key);
    if (id === undefined) {
      id = points.length;
      keys.set(key, id);
      points.push(new THREE.Vector3(px, py, pz));
    }
    canonical[i] = id;
  }
  const count = index.count / 3,
    parents = new Int32Array(count);
  for (let i = 0; i < count; i++) parents[i] = i;
  const find = (i: number): number => {
    while (parents[i] !== i) {
      parents[i] = parents[parents[i]];
      i = parents[i];
    }
    return i;
  };
  const faces = new Int32Array(count * 3),
    edges = new Map<number, { face: number; sign: number }[]>();
  const idxArr = index.array;
  const numPts = points.length;
  for (let i = 0; i < count; i++) {
    const f3 = i * 3;
    const i0 = canonical[idxArr[f3]],
      i1 = canonical[idxArr[f3 + 1]],
      i2 = canonical[idxArr[f3 + 2]];
    faces[f3] = i0;
    faces[f3 + 1] = i1;
    faces[f3 + 2] = i2;
    for (let k = 0; k < 3; k++) {
      const a = faces[f3 + k],
        b = faces[f3 + ((k + 1) % 3)],
        lo = a < b ? a : b,
        hi = a < b ? b : a,
        key = lo * numPts + hi;
      let owners = edges.get(key);
      if (!owners) {
        owners = [];
        edges.set(key, owners);
      } else {
        parents[find(i)] = find(owners[0].face);
      }
      owners.push({ face: i, sign: a < b ? 1 : -1 });
    }
  }
  const groups = new Map<number, number[]>(),
    invalid = new Set<number>();
  for (let i = 0; i < count; i++) {
    const root = find(i);
    let list = groups.get(root);
    if (!list) {
      list = [];
      groups.set(root, list);
    }
    list.push(i);
  }
  for (const owners of edges.values())
    if (owners.length !== 2 || owners[0].sign === owners[1].sign)
      invalid.add(find(owners[0].face));
  const result: ClosedPart[] = [];
  const edgeAB = new THREE.Vector3(),
    edgeAC = new THREE.Vector3();
  for (const [root, ids] of groups) {
    if (invalid.has(root) || ids.length < 4 || ids.length > 24) continue;
    const seen = new Set<number>();
    const vertices: THREE.Vector3[] = [];
    for (let j = 0; j < ids.length; j++) {
      const f3 = ids[j] * 3;
      for (let k = 0; k < 3; k++) {
        const vid = faces[f3 + k];
        if (!seen.has(vid)) {
          seen.add(vid);
          vertices.push(points[vid]);
        }
      }
    }
    const bounds = new THREE.Box3().setFromPoints(vertices),
      center = bounds.getCenter(new THREE.Vector3());
    const epsilon =
      Math.max(1, bounds.getSize(new THREE.Vector3()).length()) * 1e-9;
    const planes: THREE.Plane[] = [];
    let valid = true;
    for (let j = 0; j < ids.length; j++) {
      const f3 = ids[j] * 3;
      const a = points[faces[f3]],
        b = points[faces[f3 + 1]],
        c = points[faces[f3 + 2]];
      const normal = edgeAB.subVectors(b, a).cross(edgeAC.subVectors(c, a));
      if (normal.lengthSq() === 0) {
        valid = false;
        break;
      }
      const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(
        normal.clone().normalize(),
        a,
      );
      // Reject inward winding, nonconvex parts and zero-volume sheets. All
      // vertices must be on or behind every outward face plane.
      if (
        plane.distanceToPoint(center) >= -epsilon ||
        vertices.some((p) => plane.distanceToPoint(p) > epsilon)
      ) {
        valid = false;
        break;
      }
      planes.push(plane);
    }
    if (valid)
      result.push({
        faces: ids,
        planes,
        bounds,
        localSphere: bounds.getBoundingSphere(new THREE.Sphere()),
      });
  }
  return result;
}

/** Skip hidden exit faces of proven closed solids only when shadows are off.
 * May prepare after first GPU upload. One index buffer and one draw per mesh stay.
 */
export function createConvexCulling(root: THREE.Object3D) {
  const tiles: { mesh: THREE.Mesh; bounds: THREE.Box3 }[] = [];
  const hiddenTiles: THREE.Mesh[] = [];
  const uses = new Map<THREE.BufferGeometry, number>();
  root.traverse((o) => {
    if (o instanceof THREE.Mesh)
      uses.set(o.geometry, (uses.get(o.geometry) ?? 0) + 1);
  });
  const records: {
    mesh: THREE.Mesh;
    index: THREE.BufferAttribute;
    original: THREE.TypedArray;
    hidden: Uint8Array;
    parts: ClosedPart[];
    inverse: THREE.Matrix4;
    cachedMatrix: Float32Array;
    worldSpheres: THREE.Sphere[];
    active: boolean;
  }[] = [];
  root.traverse((object) => {
    if (
      !(object instanceof THREE.Mesh) ||
      object instanceof THREE.SkinnedMesh ||
      object instanceof THREE.InstancedMesh ||
      object instanceof THREE.BatchedMesh
    )
      return;
    let owner: THREE.Object3D | null = object;
    while (owner && !owner.userData.layer) owner = owner.parent;
    const material = object.material,
      geometry = object.geometry;
    // GLTFLoader puts the baked node extras on the group of static primitives.
    if (
      owner === object.parent &&
      owner?.userData.layer === 'terrain' &&
      owner.userData.campusTerrainNormals === true &&
      !object.matrixWorldAutoUpdate &&
      !object.children.length &&
      object.frustumCulled &&
      geometry.boundingBox
    ) {
      tiles.push({
        mesh: object,
        bounds: geometry.boundingBox.clone().applyMatrix4(object.matrixWorld),
      });
    }
    if (
      owner?.userData.layer !== 'buildings' ||
      uses.get(geometry) !== 1 ||
      !(material instanceof THREE.MeshStandardMaterial) ||
      material.transparent ||
      material.opacity !== 1 ||
      material.alphaMap ||
      material.alphaTest ||
      material.alphaHash ||
      material.displacementMap ||
      material.wireframe ||
      material.side === THREE.BackSide ||
      !material.depthTest ||
      !material.depthWrite ||
      material.depthFunc !== THREE.LessEqualDepth ||
      material.stencilWrite ||
      material.clippingPlanes?.length ||
      geometry.groups.length ||
      Object.keys(geometry.morphAttributes).length ||
      geometry.drawRange.start !== 0 ||
      geometry.drawRange.count !== Infinity ||
      !geometry.index
    )
      return;
    const parts = closedConvexParts(geometry);
    if (!parts.length) return;
    // Keep the existing usage hint: preparation may happen after GPU upload.
    // needsUpdate below supports subsequent writes with either usage hint.
    records.push({
      mesh: object,
      index: geometry.index,
      original: geometry.index.array.slice(),
      hidden: new Uint8Array(geometry.index.count / 3),
      parts,
      inverse: new THREE.Matrix4(),
      cachedMatrix: new Float32Array(16).fill(NaN),
      worldSpheres: parts.map(() => new THREE.Sphere()),
      active: false,
    });
  });
  const eye = new THREE.Vector3(),
    direction = new THREE.Vector3(),
    localEye = new THREE.Vector3();
  const projection = new THREE.Matrix4(),
    frustum = new THREE.Frustum();
  return {
    meshes: records.length,
    parts: records.reduce((n, r) => n + r.parts.length, 0),
    render(
      camera: THREE.PerspectiveCamera,
      enabled: boolean,
      draw: () => void,
    ) {
      this.update(camera, enabled);
      if (!enabled) return draw();
      try {
        for (const { mesh, bounds } of tiles) {
          if (!mesh.visible || frustum.intersectsBox(bounds)) continue;
          hiddenTiles.push(mesh);
          mesh.visible = false;
        }
        draw();
      } finally {
        for (const mesh of hiddenTiles) mesh.visible = true;
        hiddenTiles.length = 0;
      }
    },
    update(camera: THREE.PerspectiveCamera, enabled: boolean) {
      camera.updateMatrixWorld();
      camera.getWorldPosition(eye);
      camera.getWorldDirection(direction);
      frustum.setFromProjectionMatrix(
        projection.multiplyMatrices(
          camera.projectionMatrix,
          camera.matrixWorldInverse,
        ),
      );
      for (const r of records) {
        if (!enabled) {
          if (!r.active) continue;
          r.index.array.set(r.original);
          r.index.clearUpdateRanges();
          r.index.addUpdateRange(0, r.original.length);
          r.index.needsUpdate = true;
          r.mesh.geometry.setDrawRange(0, Infinity);
          r.hidden.fill(0);
          r.active = false;
          continue;
        }
        let visible = true,
          parent: THREE.Object3D | null = r.mesh;
        while (parent) {
          visible &&= parent.visible;
          parent = parent.parent;
        }
        if (!visible) continue;
        if (r.mesh.matrixWorldAutoUpdate) r.mesh.updateWorldMatrix(true, false);
        if (r.mesh.frustumCulled && !frustum.intersectsObject(r.mesh)) continue;
        const elements = r.mesh.matrixWorld.elements;
        let matrixDirty = false;
        for (let i = 0; i < 16; i++) {
          if (r.cachedMatrix[i] !== elements[i]) {
            matrixDirty = true;
            break;
          }
        }
        if (matrixDirty) {
          r.cachedMatrix.set(elements);
          r.inverse.copy(r.mesh.matrixWorld).invert();
          for (let k = 0; k < r.parts.length; k++) {
            r.worldSpheres[k]
              .copy(r.parts[k].localSphere)
              .applyMatrix4(r.mesh.matrixWorld);
          }
        }
        localEye.copy(eye).applyMatrix4(r.inverse);
        let changed = false;
        for (let k = 0; k < r.parts.length; k++) {
          const part = r.parts[k];
          const ws = r.worldSpheres[k];
          // A near-plane cut can expose exit faces. So can a camera inside a
          // solid: preserve both sides whenever either situation is possible.
          const fullSolid =
            !part.bounds.containsPoint(localEye) &&
            direction.x * (ws.center.x - eye.x) +
              direction.y * (ws.center.y - eye.y) +
              direction.z * (ws.center.z - eye.z) -
              ws.radius >
              camera.near;
          for (let i = 0; i < part.faces.length; i++) {
            const face = part.faces[i];
            const hidden = Number(
              fullSolid && part.planes[i].distanceToPoint(localEye) < -1e-6,
            );
            if (r.hidden[face] !== hidden) {
              r.hidden[face] = hidden;
              changed = true;
            }
          }
        }
        if (!changed) continue;
        let length = 0;
        for (let i = 0; i < r.hidden.length; i++) {
          if (r.hidden[i]) continue;
          for (let k = 0; k < 3; k++)
            r.index.array[length++] = r.original[i * 3 + k];
        }
        r.mesh.geometry.setDrawRange(0, length);
        if (length) {
          r.index.clearUpdateRanges();
          r.index.addUpdateRange(0, length);
          r.index.needsUpdate = true;
        }
        r.active = true;
      }
    },
  };
}
