import * as THREE from 'three';

/** Pack static data before its first upload. Skip non-unit colour ranges
 * (e.g. HDR) and leave interleaved or previously packed buffers intact. */
export function packUnitAttribute(
  geometry: THREE.BufferGeometry,
  key: 'normal' | 'color',
) {
  const attr = geometry.getAttribute(key);
  if (
    !(attr instanceof THREE.BufferAttribute) ||
    !(attr.array instanceof Float32Array) ||
    attr.normalized
  )
    return;
  const source = attr.array;
  const len = source.length;
  const signed = key === 'normal';
  const limit = signed ? 32767 : 65535;
  const minVal = signed ? -1 : 0;
  const packed = signed
    ? new THREE.Int16BufferAttribute(len, attr.itemSize, true)
    : new THREE.Uint16BufferAttribute(len, attr.itemSize, true);
  const dst = packed.array;
  for (let i = 0; i < len; i++) {
    const value = source[i];
    if (!(value >= minVal && value <= 1)) return;
    dst[i] = Math.round(value * limit);
  }
  geometry.setAttribute(key, packed);
}

/** Drop exactly collapsed ground faces and narrow eligible ground indices before upload. */
export function pruneGroundTriangles(root: THREE.Object3D) {
  const visited = new Set<THREE.BufferGeometry>();
  let removed = 0;
  root.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) return;
    let owner: THREE.Object3D | null = object;
    while (owner && !owner.userData.layer) owner = owner.parent;
    const layer = owner?.userData.layer;
    if (layer !== 'terrain' && layer !== 'roads') return;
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
    if (layer === 'terrain' && owner!.userData.campusTerrainNormals === true)
      packUnitAttribute(geometry, 'normal');
    const indices = index.array;
    const indexCount = index.count;
    let collapsed: Uint8Array | undefined;
    let dropped = 0;
    let maxIndex = 0;
    if (positions instanceof THREE.BufferAttribute && positions.itemSize === 3) {
      const pos = positions.array;
      for (let i = 0; i < indexCount; i += 3) {
        const a = indices[i],
          b = indices[i + 1],
          c = indices[i + 2];
        const a3 = a * 3,
          b3 = b * 3,
          c3 = c * 3;
        const x = pos[a3],
          z = pos[a3 + 2];
        const ux = pos[b3] - x;
        const uz = pos[b3 + 2] - z;
        const vx = pos[c3] - x;
        const vz = pos[c3 + 2] - z;
        // A nonzero XZ projection rules out collapse without reading heights.
        if (uz * vx - ux * vz === 0) {
          const y = pos[a3 + 1];
          const uy = pos[b3 + 1] - y;
          const vy = pos[c3 + 1] - y;
          if (uy * vz - uz * vy === 0 && ux * vy - uy * vx === 0) {
            collapsed ??= new Uint8Array(indexCount / 3);
            collapsed[i / 3] = 1;
            dropped++;
            continue;
          }
        }
        if (a > maxIndex) maxIndex = a;
        if (b > maxIndex) maxIndex = b;
        if (c > maxIndex) maxIndex = c;
      }
    } else {
      for (let i = 0; i < indexCount; i += 3) {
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
            collapsed ??= new Uint8Array(indexCount / 3);
            collapsed[i / 3] = 1;
            dropped++;
            continue;
          }
        }
        maxIndex = Math.max(maxIndex, a, b, c);
      }
    }
    if (!collapsed) {
      if (indices instanceof Uint32Array && maxIndex < 65535)
        geometry.setIndex(new THREE.Uint16BufferAttribute(indices, 1));
      return;
    }
    // Match Three's fixed primitive restart reservation for index 65535.
    const IndexArray = maxIndex >= 65535 ? Uint32Array : Uint16Array;
    const retained = new IndexArray(indexCount - dropped * 3);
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
