import {
  Box3,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RedFormat,
  Vector4,
  type Triangle,
  type Vector3,
} from 'three';

/** Bake distance to the actual mesh perimeter, including island shores.
 * GLB vertices can be split at seams, so match positions rather than indices.
 */
export function shoreMask(lakes: { triangle: Triangle; box: Box3 }[]) {
  const bounds = new Box3();
  const outline = new Map<string, [Vector3, Vector3]>();
  function edge(a: Vector3, b: Vector3) {
    const first = a.toArray().join(',');
    const last = b.toArray().join(',');
    const key = first < last ? first + '|' + last : last + '|' + first;
    if (!outline.delete(key)) outline.set(key, [a, b]);
  }
  for (const {
    triangle: { a, b, c },
    box,
  } of lakes) {
    bounds.union(box);
    edge(a, b);
    edge(b, c);
    edge(c, a);
  }

  const radius = 8;
  bounds.expandByScalar(radius);
  const meters = Math.max(
    1,
    (bounds.max.x - bounds.min.x) / 1024,
    (bounds.max.z - bounds.min.z) / 1024,
  );
  const width = Math.ceil((bounds.max.x - bounds.min.x) / meters);
  const height = Math.ceil((bounds.max.z - bounds.min.z) / meters);
  const data = new Uint8Array(width * height);
  const { x, z } = bounds.min;
  for (const [a, b] of outline.values()) {
    const dx = b.x - a.x,
      dz = b.z - a.z;
    const lengthSq = dx * dx + dz * dz;
    if (lengthSq === 0) continue;
    const left = Math.max(
      0,
      Math.floor((Math.min(a.x, b.x) - radius - x) / meters),
    );
    const right = Math.min(
      width,
      Math.ceil((Math.max(a.x, b.x) + radius - x) / meters),
    );
    const start = Math.max(
      0,
      Math.floor((Math.min(a.z, b.z) - radius - z) / meters),
    );
    const end = Math.min(
      height,
      Math.ceil((Math.max(a.z, b.z) + radius - z) / meters),
    );
    for (let j = start; j < end; j++)
      for (let i = left; i < right; i++) {
        const u = x + (i + 0.5) * meters - a.x;
        const v = z + (j + 0.5) * meters - a.z;
        const t = Math.max(0, Math.min(1, (u * dx + v * dz) / lengthSq));
        const d2 = (u - t * dx) ** 2 + (v - t * dz) ** 2;
        if (d2 >= radius * radius) continue;
        const k = j * width + i;
        data[k] = Math.max(data[k], 255 * (1 - Math.sqrt(d2) / radius) ** 2);
      }
  }
  const texture = new DataTexture(data, width, height, RedFormat);
  texture.generateMipmaps = true;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.needsUpdate = true;
  return {
    texture,
    extent: new Vector4(x, z, width * meters, height * meters),
  };
}
