import * as THREE from 'three';

/** Pack baked normals before the first upload. Road verges share the flag. */
function packTerrainNormals(geometry: THREE.BufferGeometry) {
  const normal = geometry.getAttribute('normal');
  if (
    !(normal instanceof THREE.BufferAttribute) ||
    !(normal.array instanceof Float32Array)
  )
    return;
  const source = normal.array;
  const packed = new THREE.Int16BufferAttribute(source.length, 3, true);
  for (let i = 0; i < source.length; i++)
    packed.array[i] = Math.round(source[i] * 32767);
  geometry.setAttribute('normal', packed);
}

/** Drop exactly collapsed ground faces and narrow eligible ground indices before upload. */
export function pruneGroundTriangles(root: THREE.Object3D) {
  const visited = new Set<THREE.BufferGeometry>();
  let removed = 0;
  root.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) return;
    let owner: THREE.Object3D | null = object;
    while (owner && !owner.userData.layer) owner = owner.parent;
    if (!['terrain', 'roads'].includes(owner?.userData.layer)) return;
    const geometry = object.geometry;
    const material = object.material;
    if (
      object instanceof THREE.SkinnedMesh ||
      object instanceof THREE.InstancedMesh ||
      !(material instanceof THREE.MeshStandardMaterial) ||
      material.wireframe ||
      material.displacementMap ||
      geometry.groups.length ||
      Object.keys(geometry.morphAttributes).length ||
      geometry.drawRange.start !== 0 ||
      geometry.drawRange.count !== Infinity ||
      visited.has(geometry)
    )
      return;
    visited.add(geometry);
    const positions = geometry.getAttribute('position');
    const index = geometry.getIndex();
    if (!positions || !index || index.count % 3) return;
    if (
      owner?.userData.layer === 'terrain' &&
      owner.userData.campusTerrainNormals === true
    )
      packTerrainNormals(geometry);
    const indices = index.array;
    let collapsed: Uint8Array | undefined;
    let dropped = 0;
    let maxIndex = 0;
    for (let i = 0; i < index.count; i += 3) {
      const a = indices[i],
        b = indices[i + 1],
        c = indices[i + 2];
      const x = positions.getX(a),
        z = positions.getZ(a);
      const ux = positions.getX(b) - x;
      const uz = positions.getZ(b) - z;
      const vx = positions.getX(c) - x;
      const vz = positions.getZ(c) - z;
      // A nonzero XZ projection rules out collapse without reading heights.
      if (uz * vx - ux * vz === 0) {
        const y = positions.getY(a);
        const uy = positions.getY(b) - y;
        const vy = positions.getY(c) - y;
        if (uy * vz - uz * vy === 0 && ux * vy - uy * vx === 0) {
          collapsed ??= new Uint8Array(index.count / 3);
          collapsed[i / 3] = 1;
          dropped++;
          continue;
        }
      }
      maxIndex = Math.max(maxIndex, a, b, c);
    }
    if (!collapsed) {
      if (indices instanceof Uint32Array && maxIndex < 65535)
        geometry.setIndex(new THREE.Uint16BufferAttribute(indices, 1));
      return;
    }
    // Match Three's fixed primitive restart reservation for index 65535.
    const IndexArray = maxIndex >= 65535 ? Uint32Array : Uint16Array;
    const retained = new IndexArray(index.count - dropped * 3);
    let write = 0;
    for (let face = 0; face < collapsed.length; face++) {
      if (collapsed[face]) continue;
      const i = face * 3;
      retained[write++] = indices[i];
      retained[write++] = indices[i + 1];
      retained[write++] = indices[i + 2];
    }
    removed += dropped;
    geometry.setIndex(new THREE.BufferAttribute(retained, 1));
  });
  return removed;
}
