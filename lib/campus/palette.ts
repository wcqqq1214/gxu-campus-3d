import {
  BufferAttribute,
  Mesh,
  MeshStandardMaterial,
  Vector3,
  type Object3D,
} from 'three';
import type { Building } from './types';
import { finishMasonry } from './architecture-finish.ts';

const FACADES = [
  [1.04, 0.99, 0.94], // living: warm limestone
  [0.98, 1.015, 1.04], // teaching: soft cool mineral
  [1.015, 1.01, 0.985], // administration/laboratory: pale neutral
  [1.03, 1.0, 0.97], // other: light sand
];
const ROOFS = [
  [0.86, 0.86, 0.86],
  [0.78, 0.743, 0.687],
  [0.649, 0.679, 0.691],
  [0.956, 0.939, 0.887],
  [0.565, 0.573, 0.558],
];
export const WALL_MATERIALS = new Set([
  'stone',
  'stoneWarm',
  'stoneCool',
  'livingWarm',
  'livingCool',
  'pink',
]);
function hash(value: string) {
  let h = 2166136261;
  for (const c of value) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  return h;
}

/** Classification is presentation-only; does not claim verified facade colours. */
function facadePalette(building: Pick<Building, 'category' | 'name'>) {
  if (building.category === 'living' || /宿舍|公寓/.test(building.name))
    return 0;
  if (/行政|办公|实验|科研/.test(building.name)) return 2;
  return building.category === 'academic' ? 1 : 3;
}

interface BuildingTint {
  axis: [number, number];
  bounds: Building['bounds'];
  elevation: number;
  roofR: number;
  roofG: number;
  roofB: number;
  wallR: number;
  wallG: number;
  wallB: number;
}

const cellKey = (x: number, y: number) => (x + 32768) * 65536 + (y + 32768);

export function buildingTint(b: Building): BuildingTint {
  const seed = hash(b.id);
  const scale = 0.985 + (seed % 31) / 1000;
  const roofRgb = ROOFS[seed % ROOFS.length];
  const wallRgb = FACADES[facadePalette(b)];
  let longest = 0;
  let axis: [number, number] = [1, 0];
  for (const [ring] of b.polygons ?? []) {
    for (let i = 1; i < ring.length; i++) {
      const dx = ring[i][0] - ring[i - 1][0],
        dn = ring[i][1] - ring[i - 1][1];
      const length = Math.hypot(dx, dn);
      if (length > longest) {
        longest = length;
        axis = [dx / length, dn / length];
      }
    }
  }
  return {
    axis,
    bounds: b.bounds,
    elevation: b.elevation,
    roofR: roofRgb[0] * scale,
    roofG: roofRgb[1] * scale,
    roofB: roofRgb[2] * scale,
    wallR: wallRgb[0] * scale,
    wallG: wallRgb[1] * scale,
    wallB: wallRgb[2] * scale,
  };
}

export function createPalette(buildings: Building[]) {
  const cells = new Map<number, BuildingTint[]>();
  for (const b of buildings) {
    if (!b.insideCampus || b.landmark) continue;
    const entry = buildingTint(b);
    const [x0, y0, x1, y1] = b.bounds;
    for (let x = Math.floor((x0 - 3) / 64); x <= Math.floor((x1 + 3) / 64); x++)
      for (
        let y = Math.floor((y0 - 3) / 64);
        y <= Math.floor((y1 + 3) / 64);
        y++
      ) {
        const key = cellKey(x, y);
        let list = cells.get(key);
        if (!list) {
          list = [];
          cells.set(key, list);
        }
        list.push(entry);
      }
  }
  const styled = new WeakSet<MeshStandardMaterial>();
  const smoothed = new WeakSet();
  function* terrainSteps(mesh: Mesh) {
    if (
      !(mesh.material instanceof MeshStandardMaterial) ||
      mesh.material.name !== 'grass' ||
      // GLTFLoader puts node extras on the group for multi-primitive meshes.
      mesh.userData.campusTerrainNormals === true ||
      mesh.parent?.userData.campusTerrainNormals === true ||
      smoothed.has(mesh.geometry)
    )
      return;
    smoothed.add(mesh.geometry);
    const positions = mesh.geometry.getAttribute('position');
    const normals = mesh.geometry.getAttribute('normal');
    if (!normals) return;
    const groups = new Map<string, number>();
    const sums: Vector3[] = [];
    const vertexGroup = new Int32Array(positions.count);
    const normal = new Vector3();
    for (let i = 0; i < positions.count; i++) {
      const key = `${positions.getX(i).toFixed(2)},${positions.getY(i).toFixed(2)},${positions.getZ(i).toFixed(2)}`;
      let id = groups.get(key);
      if (id === undefined) {
        id = sums.length;
        groups.set(key, id);
        sums.push(new Vector3());
      }
      vertexGroup[i] = id;
      sums[id].add(normal.fromBufferAttribute(normals, i));
      if ((i + 1) % 4096 === 0) yield;
    }
    for (let i = 0; i < sums.length; i++) {
      const n = sums[i];
      if (n.x === 0 && n.y === 0 && n.z === 0) n.set(0, 1, 0);
      else n.normalize();
      if ((i + 1) % 4096 === 0) yield;
    }
    for (let i = 0; i < positions.count; i++) {
      const n = sums[vertexGroup[i]];
      normals.setXYZ(i, n.x, n.y, n.z);
      if ((i + 1) % 4096 === 0) yield;
    }
    normals.needsUpdate = true;
  }
  return {
    terrainSteps,
    terrain(mesh: Mesh) {
      const steps = terrainSteps(mesh);
      while (!steps.next().done) {
        /* Synchronous path for small detail meshes. */
      }
    },
    surface(material: MeshStandardMaterial) {
      if (styled.has(material)) return;
      styled.add(material);
      finishMasonry(material);
      if (material.name === 'grass') material.color.setRGB(1.02, 0.97, 0.83);
      if (material.name === 'path') material.color.setRGB(1.13, 1.13, 1.1);
      if (material.name === 'water') material.color.set('#397b83');
    },
    buildings(root: Object3D, key: string) {
      root.updateMatrixWorld(true);
      const materials = new Map<MeshStandardMaterial, MeshStandardMaterial>();
      const point = new Vector3();
      const isChunkKey = key.startsWith('chunk-');
      root.traverse((object) => {
        if (
          !(object instanceof Mesh) ||
          !(object.material instanceof MeshStandardMaterial)
        )
          return;
        let ordinary = isChunkKey;
        for (let node: Object3D | null = object; node; node = node.parent) {
          if (node.userData.landmark || node.name.startsWith('landmark-'))
            return;
          if (node.name.startsWith('chunk-')) ordinary = true;
        }
        const material = object.material;
        const roof = material.name === 'paleRoof';
        if (!ordinary || (!roof && !WALL_MATERIALS.has(material.name))) return;
        const positions = object.geometry.getAttribute('position');
        const count = positions.count;
        const colors = new Float32Array(count * 3);
        const roofPoints = roof ? new Float32Array(count * 2) : null;
        const e = object.matrixWorld.elements;
        const isIdentity =
          e[0] === 1 &&
          e[1] === 0 &&
          e[2] === 0 &&
          e[3] === 0 &&
          e[4] === 0 &&
          e[5] === 1 &&
          e[6] === 0 &&
          e[7] === 0 &&
          e[8] === 0 &&
          e[9] === 0 &&
          e[10] === 1 &&
          e[11] === 0 &&
          e[12] === 0 &&
          e[13] === 0 &&
          e[14] === 0 &&
          e[15] === 1;
        const posArr =
          positions instanceof BufferAttribute && positions.itemSize === 3
            ? (positions.array as Float32Array)
            : null;
        for (let i = 0; i < count; i++) {
          let x: number, py: number, y: number;
          if (posArr) {
            const p3 = i * 3;
            const lx = posArr[p3];
            const ly = posArr[p3 + 1];
            const lz = posArr[p3 + 2];
            if (isIdentity) {
              x = lx;
              py = ly;
              y = -lz;
            } else {
              x = e[0] * lx + e[4] * ly + e[8] * lz + e[12];
              py = e[1] * lx + e[5] * ly + e[9] * lz + e[13];
              y = -(e[2] * lx + e[6] * ly + e[10] * lz + e[14]);
            }
          } else {
            point
              .fromBufferAttribute(positions, i)
              .applyMatrix4(object.matrixWorld);
            x = point.x;
            py = point.y;
            y = -point.z;
          }
          const candidates =
            cells.get(cellKey(Math.floor(x / 64), Math.floor(y / 64))) ?? [];
          let building: BuildingTint | undefined;
          for (let j = 0; j < candidates.length; j++) {
            const b = candidates[j];
            if (
              x >= b.bounds[0] - 2 &&
              x <= b.bounds[2] + 2 &&
              y >= b.bounds[1] - 2 &&
              y <= b.bounds[3] + 2
            ) {
              building = b;
              break;
            }
          }
          const base = i * 3;
          if (roofPoints) {
            const [u, v] = building?.axis ?? [1, 0];
            roofPoints[2 * i] = x * u + y * v;
            roofPoints[2 * i + 1] = y * u - x * v;
          }
          if (building) {
            if (roof) {
              colors[base] = building.roofR;
              colors[base + 1] = building.roofG;
              colors[base + 2] = building.roofB;
            } else {
              // Cool the lower storeys where the sky is occluded. Work in
              // metres above each foundation, including on sloping streets.
              const lower = Math.max(
                0,
                1 - Math.max(0, py - building.elevation) / 7,
              );
              colors[base] = building.wallR * (1 - 0.31 * lower);
              colors[base + 1] = building.wallG * (1 - 0.26 * lower);
              colors[base + 2] = building.wallB * (1 - 0.17 * lower);
            }
          } else {
            colors[base] = 1;
            colors[base + 1] = 1;
            colors[base + 2] = 1;
          }
        }
        if (roofPoints)
          object.geometry.setAttribute(
            'roofPoint',
            new BufferAttribute(roofPoints, 2),
          );
        object.geometry.setAttribute('color', new BufferAttribute(colors, 3));
        let clone = materials.get(material);
        if (!clone) {
          clone = material.clone();
          clone.vertexColors = true;
          if (roof) {
            styled.add(clone);
            finishMasonry(clone, true);
          }
          materials.set(material, clone);
        }
        object.material = clone;
      });
      // Originals may also be used by unchanged meshes; their lifecycle stays with the GLTF root.
      const used = new Set<MeshStandardMaterial>();
      root.traverse((o) => {
        if (o instanceof Mesh)
          for (const m of Array.isArray(o.material) ? o.material : [o.material])
            used.add(m);
      });
      for (const original of materials.keys())
        if (!used.has(original)) original.dispose();
    },
  };
}
