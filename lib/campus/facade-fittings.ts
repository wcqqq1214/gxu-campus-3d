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
  const batches = new Map(
    Object.entries(plan.templates).map(([name, template]) => {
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
      return [name, { mesh, range: template[0] ** 2 }] as const;
    }),
  );
  const zones = new Map<string, Stack[]>();
  for (const [key, rows] of Object.values(plan.blocks)) {
    let stacks = zones.get(key);
    if (!stacks) zones.set(key, (stacks = []));
    stacks.push(...rows);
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
      for (const { mesh } of batches.values()) mesh.count = 0;
      // A detailed wall, its joinery and its cast shadow appear together.
      // Never draw a condenser or screen over a flat placeholder balcony.
      for (const [key, root] of loaded) {
        if (!root.visible) continue;
        const rows = zones.get(key);
        if (!rows) continue;
        for (const row of rows) {
          const { mesh, range } = batches.get(row[0])!;
          const x = row[1] * 0.001,
            z = -row[2] * 0.001;
          const horizontal =
            (camera.position.x - x) ** 2 + (camera.position.z - z) ** 2;
          if (horizontal > range * factor) continue;
          let computed = false;
          for (let i = 7; i < row.length; i++) {
            const y = Number(row[i]) * 0.001;
            if (horizontal + (camera.position.y - y) ** 2 > range * factor)
              continue;
            bounds.center.set(x, y, z);
            if (!frustum.intersectsSphere(bounds)) continue;
            if (!computed) {
              const angle = row[3] * 0.00001,
                c = Math.cos(angle),
                s = Math.sin(angle);
              const sx = row[4] * 0.0001,
                sy = row[6] * 0.0001,
                sz = row[5] * 0.0001;
              matrix.set(
                c * sx,
                0,
                s * sz,
                x,
                0,
                sy,
                0,
                y,
                -s * sx,
                0,
                c * sz,
                z,
                0,
                0,
                0,
                1,
              );
              computed = true;
            }
            matrix.elements[13] = y;
            mesh.setMatrixAt(mesh.count++, matrix);
          }
        }
      }
      for (const { mesh } of batches.values()) {
        mesh.visible = mesh.count > 0;
        if (!mesh.visible) continue;
        mesh.instanceMatrix.clearUpdateRanges();
        mesh.instanceMatrix.addUpdateRange(0, mesh.count * 16);
        mesh.instanceMatrix.needsUpdate = true;
      }
    },
  };
}
