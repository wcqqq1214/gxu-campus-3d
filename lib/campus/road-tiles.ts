import { BufferGeometry, BufferAttribute, type TypedArray } from 'three';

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
  const invScale = 1 / (3 * size);
  const idxArr = indexBuffer.array;
  const idxCount = indexBuffer.count;
  if (p instanceof BufferAttribute && p.itemSize === 3) {
    const pos = p.array;
    for (let i = 0; i < idxCount; i += 3) {
      const a = idxArr[i],
        b = idxArr[i + 1],
        c = idxArr[i + 2];
      const x = Math.floor((pos[a * 3] + pos[b * 3] + pos[c * 3]) * invScale);
      const z = Math.floor(
        (pos[a * 3 + 2] + pos[b * 3 + 2] + pos[c * 3 + 2]) * invScale,
      );
      const id = z * width + x;
      let cell = cells.get(id);
      if (!cell) {
        cell = [];
        cells.set(id, cell);
      }
      cell.push(a, b, c);
    }
  } else {
    for (let i = 0; i < idxCount; i += 3) {
      const a = idxArr[i],
        b = idxArr[i + 1],
        c = idxArr[i + 2];
      const x = Math.floor((p.getX(a) + p.getX(b) + p.getX(c)) * invScale);
      const z = Math.floor((p.getZ(a) + p.getZ(b) + p.getZ(c)) * invScale);
      const id = z * width + x;
      let cell = cells.get(id);
      if (!cell) {
        cell = [];
        cells.set(id, cell);
      }
      cell.push(a, b, c);
    }
  }
  if (cells.size < 2) return [geometry];

  const slots = new Int32Array(p.count).fill(-1),
    sources: number[] = [];
  const attrNames = Object.keys(geometry.attributes);
  const parts: BufferGeometry[] = [];
  for (const indices of cells.values()) {
    sources.length = 0;
    const len = indices.length;
    for (let i = 0; i < len; i++) {
      const index = indices[i];
      if (slots[index] < 0) slots[index] = sources.push(index) - 1;
      indices[i] = slots[index];
    }
    const tile = new BufferGeometry().setIndex(indices);
    const numVerts = sources.length;
    for (let a = 0; a < attrNames.length; a++) {
      const name = attrNames[a];
      const attr = geometry.getAttribute(name) as BufferAttribute;
      const src = attr.array;
      const n = attr.itemSize;
      const TypedCtor = src.constructor as new (len: number) => TypedArray;
      const dest = new TypedCtor(n * numVerts);
      if (n === 3) {
        for (let i = 0; i < numVerts; i++) {
          const s3 = sources[i] * 3;
          const d3 = i * 3;
          dest[d3] = src[s3];
          dest[d3 + 1] = src[s3 + 1];
          dest[d3 + 2] = src[s3 + 2];
        }
      } else if (n === 2) {
        for (let i = 0; i < numVerts; i++) {
          const s2 = sources[i] * 2;
          const d2 = i * 2;
          dest[d2] = src[s2];
          dest[d2 + 1] = src[s2 + 1];
        }
      } else {
        for (let i = 0; i < numVerts; i++)
          for (let k = 0; k < n; k++) dest[i * n + k] = src[sources[i] * n + k];
      }
      const copy = new BufferAttribute(dest, n, attr.normalized);
      copy.gpuType = attr.gpuType;
      tile.setAttribute(name, copy);
    }
    for (let i = 0; i < numVerts; i++) slots[sources[i]] = -1;
    parts.push(tile);
  }
  return parts;
}
