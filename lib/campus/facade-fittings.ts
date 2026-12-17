import * as THREE from 'three';

// Exported from the saved Blender source. Retain one copy of each template.
// Each wall stack stores horizontal position in mm, yaw in 1e-5 rad,
// scale in 1e-4 units and one or more floor elevations in mm.
type Template = [number, number[], number[]];
type Stack = [
  string,
  number,
  number,
  number,
  number,
  number,
  number,
  ...number[],
];
export interface FacadePlan {
  templates: Record<string, Template>;
  blocks: Record<string, [string, Stack[]]>;
}

export function fittingGeometry([, vertices, faces]: Template) {
  const geometry = new THREE.BufferGeometry();
  const positions = new Float32Array((faces.length / 4) * 9);
  const colors = new Float32Array(positions.length);
  const color = new THREE.Color();
  let v = 0;
  for (let i = 0; i < faces.length; i += 4) {
    color.setHex(faces[i]);
    for (let j = i + 1; j <= i + 3; j++) {
      const start = faces[j] * 3;
      color.toArray(colors, v);
      positions[v++] = vertices[start] * 0.0001;
      positions[v++] = vertices[start + 2] * 0.0001;
      positions[v++] = -vertices[start + 1] * 0.0001;
    }
  }
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.computeVertexNormals();
  return geometry;
}

interface PreparedStack {
  batchIndex: number;
  range: number;
  x: number;
  z: number;
  m00: number;
  m02: number;
  m11: number;
  m20: number;
  m22: number;
  ys: Float32Array;
}

interface PreparedZone {
  id: number;
  sphere: THREE.Sphere;
  stacks: PreparedStack[];
}

export function createFacadeFittings(plan: FacadePlan) {
  const group = new THREE.Group();
  group.name = 'facade-fittings';
  const material = new THREE.MeshStandardMaterial({
    name: 'campusJoinery',
    vertexColors: true,
    roughness: 0.68,
    metalness: 0.13,
  });
  const sizes = new Map<string, number>();
  for (const [, rows] of Object.values(plan.blocks)) {
    for (const row of rows)
      sizes.set(row[0], (sizes.get(row[0]) ?? 0) + row.length - 7);
  }
  const batchEntries = Object.entries(plan.templates).map(
    ([name, template], index) => {
      const mesh = new THREE.InstancedMesh(
        fittingGeometry(template),
        material,
        sizes.get(name) ?? 0,
      );
      mesh.name = name;
      mesh.frustumCulled = false;
      mesh.visible = false;
      mesh.count = 0;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      group.add(mesh);
      return {
        name,
        index,
        mesh,
        range: template[0] ** 2,
        arr: mesh.instanceMatrix.array as Float32Array,
        slots: new Float64Array(sizes.get(name) ?? 0).fill(-1),
        firstDirty: -1,
      };
    },
  );
  const batches = new Map(batchEntries.map((b) => [b.name, b] as const));
  const zones = new Map<string, PreparedZone>();
  const rawZones = new Map<string, Stack[]>();
  for (const [key, rows] of Object.values(plan.blocks)) {
    let list = rawZones.get(key);
    if (!list) rawZones.set(key, (list = []));
    list.push(...rows);
  }
  const pt = new THREE.Vector3();
  const box = new THREE.Box3();
  let nextZoneId = 1;
  for (const [key, rows] of rawZones) {
    box.makeEmpty();
    const stacks: PreparedStack[] = [];
    for (let r = 0; r < rows.length; r++) {
      const row = rows[r];
      const batch = batches.get(row[0])!;
      const x = row[1] * 0.001;
      const z = -row[2] * 0.001;
      const angle = row[3] * 0.00001;
      const c = Math.cos(angle);
      const s = Math.sin(angle);
      const sx = row[4] * 0.0001;
      const sz = row[5] * 0.0001;
      const sy = row[6] * 0.0001;
      const ys = new Float32Array(row.length - 7);
      for (let i = 7; i < row.length; i++) {
        const y = Number(row[i]) * 0.001;
        ys[i - 7] = y;
        box.expandByPoint(pt.set(x, y, z));
      }
      stacks.push({
        batchIndex: batch.index,
        range: batch.range,
        x,
        z,
        m00: c * sx,
        m02: s * sz,
        m11: sy,
        m20: -s * sx,
        m22: c * sz,
        ys,
      });
    }
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    sphere.radius += 3.6;
    zones.set(key, { id: nextZoneId++, sphere, stacks });
  }
  const frustum = new THREE.Frustum();
  const matrix = new THREE.Matrix4();
  const bounds = new THREE.Sphere(undefined, 3.6);
  return {
    group,
    prepare(
      camera: THREE.PerspectiveCamera,
      level: number,
      loaded: ReadonlyMap<string, THREE.Object3D>,
    ) {
      if (!group.visible) return;
      camera.updateMatrixWorld();
      frustum.setFromProjectionMatrix(
        matrix.multiplyMatrices(
          camera.projectionMatrix,
          camera.matrixWorldInverse,
        ),
      );
      const factor = [1, 0.58, 0.24][level];
      for (let b = 0; b < batchEntries.length; b++) {
        batchEntries[b].mesh.count = 0;
        batchEntries[b].firstDirty = -1;
      }
      const ex = camera.position.x;
      const ey = camera.position.y;
      const ez = camera.position.z;
      // A detailed wall, its joinery and its cast shadow appear together.
      // Never draw a condenser or screen over a flat placeholder balcony.
      for (const [key, root] of loaded) {
        if (!root.visible) continue;
        const zone = zones.get(key);
        if (!zone || !frustum.intersectsSphere(zone.sphere)) continue;
        const stacks = zone.stacks;
        for (let s = 0; s < stacks.length; s++) {
          const st = stacks[s];
          const maxRange = st.range * factor;
          const horizontal = (ex - st.x) ** 2 + (ez - st.z) ** 2;
          if (horizontal > maxRange) continue;
          const batch = batchEntries[st.batchIndex];
          const mesh = batch.mesh;
          const arr = batch.arr;
          const slots = batch.slots;
          const ys = st.ys;
          for (let i = 0; i < ys.length; i++) {
            const y = ys[i];
            if (horizontal + (ey - y) ** 2 > maxRange) continue;
            bounds.center.set(st.x, y, st.z);
            if (!frustum.intersectsSphere(bounds)) continue;
            const slotKey = (zone.id * 65536 + s) * 256 + i;
            const idx = mesh.count++;
            if (slots[idx] !== slotKey) {
              slots[idx] = slotKey;
              const o = idx * 16;
              arr[o] = st.m00;
              arr[o + 1] = 0;
              arr[o + 2] = st.m20;
              arr[o + 3] = 0;
              arr[o + 4] = 0;
              arr[o + 5] = st.m11;
              arr[o + 6] = 0;
              arr[o + 7] = 0;
              arr[o + 8] = st.m02;
              arr[o + 9] = 0;
              arr[o + 10] = st.m22;
              arr[o + 11] = 0;
              arr[o + 12] = st.x;
              arr[o + 13] = y;
              arr[o + 14] = st.z;
              arr[o + 15] = 1;
              if (batch.firstDirty < 0) batch.firstDirty = idx;
            }
          }
        }
      }
      for (let b = 0; b < batchEntries.length; b++) {
        const batch = batchEntries[b];
        const mesh = batch.mesh;
        mesh.visible = mesh.count > 0;
        if (!mesh.visible || batch.firstDirty < 0) continue;
        mesh.instanceMatrix.clearUpdateRanges();
        mesh.instanceMatrix.addUpdateRange(
          batch.firstDirty * 16,
          (mesh.count - batch.firstDirty) * 16,
        );
        mesh.instanceMatrix.needsUpdate = true;
      }
    },
  };
}
