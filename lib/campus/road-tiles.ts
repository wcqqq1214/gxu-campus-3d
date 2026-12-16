import { BufferGeometry, BufferAttribute } from 'three';

// Static roads may span two kilometres under one material. Keep each
// triangle intact and use its centre to assign it to one culling cell.
export function roadTiles(geometry: BufferGeometry, size = 144) {
  const p = geometry.getAttribute('position'),
    indexBuffer = geometry.index;
  const box = geometry.boundingBox;
  if (
    !indexBuffer ||
    !box ||
    indexBuffer.count < 12000 ||
    Math.max(box.max.x - box.min.x, box.max.z - box.min.z) < size * 1.5
  )
    return [geometry];
  // Use a row stride covering both partial cells at the bounds.
  const cells = new Map<number, number[]>();
  const width = Math.floor((box.max.x - box.min.x) / size) + 2;
  for (let i = 0; i < indexBuffer.count; i += 3) {
    const a = indexBuffer.getX(i),
      b = indexBuffer.getX(i + 1),
      c = indexBuffer.getX(i + 2);
    const x = Math.floor((p.getX(a) + p.getX(b) + p.getX(c)) / (3 * size));
    const z = Math.floor((p.getZ(a) + p.getZ(b) + p.getZ(c)) / (3 * size));
    const id = z * width + x;
    let cell = cells.get(id);
    if (!cell) {
      cell = [];
      cells.set(id, cell);
    }
    cell.push(a, b, c);
  }
  if (cells.size < 2) return [geometry];

  const slots = new Int32Array(p.count).fill(-1),
    sources: number[] = [];
  const parts: BufferGeometry[] = [];
  for (const indices of cells.values()) {
    sources.length = 0;
    for (let i = 0; i < indices.length; i++) {
      const index = indices[i];
      if (slots[index] < 0) slots[index] = sources.push(index) - 1;
      indices[i] = slots[index];
    }
    const tile = new BufferGeometry().setIndex(indices);
    for (const name of Object.keys(geometry.attributes)) {
      const attr = geometry.getAttribute(name) as BufferAttribute;
      const n = attr.itemSize;
      const dest = attr.array.slice(0, n * sources.length);
      for (let i = 0; i < sources.length; i++)
        for (let k = 0; k < n; k++)
          dest[i * n + k] = attr.array[sources[i] * n + k];
      const copy = new BufferAttribute(dest, n, attr.normalized);
      copy.gpuType = attr.gpuType;
      tile.setAttribute(name, copy);
    }
    for (const index of sources) slots[index] = -1;
    parts.push(tile);
  }
  return parts;
}
