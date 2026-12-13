import {
  BufferAttribute,
  BufferGeometry,
  Color,
  Mesh,
  MeshStandardMaterial,
  Points,
  ShaderMaterial,
  Vector3,
  type Material,
  type Object3D,
} from 'three';

/** Connected panes (or continuous glass floors) share one deterministic light. */
export function windowLights(
  geometry: BufferGeometry,
  matrix: Mesh['matrixWorld'],
) {
  const position = geometry.getAttribute('position');
  const count = position.count;
  if (count === 0) return new Float32Array(0);
  const parent = new Int32Array(count);
  for (let i = 0; i < count; i++) parent[i] = i;
  function find(i: number): number {
    while (parent[i] !== i) {
      parent[i] = parent[parent[i]];
      i = parent[i];
    }
    return i;
  }
  const index = geometry.index;
  const indexCount = index?.count ?? count;
  for (let i = 0; i < indexCount; i += 3) {
    const a = index ? index.getX(i) : i;
    const ra = find(a);
    for (let k = 1; k < 3; k++) {
      const v = index ? index.getX(i + k) : i + k;
      parent[find(v)] = ra;
    }
  }
  // Separate triangles without an index can still share corners in the same pane.
  let cap = 16;
  while (cap < count * 2) cap <<= 1;
  const mask = cap - 1;
  const tableQx = new Int32Array(cap);
  const tableQy = new Int32Array(cap);
  const tableQz = new Int32Array(cap);
  const tableFirst = new Int32Array(cap).fill(-1);
  for (let i = 0; i < count; i++) {
    const qx = Math.round(position.getX(i) * 1000) | 0;
    const qy = Math.round(position.getY(i) * 1000) | 0;
    const qz = Math.round(position.getZ(i) * 1000) | 0;
    let slot =
      (Math.imul(qx, 73856093) ^
        Math.imul(qy, 19349663) ^
        Math.imul(qz, 83492791)) &
      mask;
    while (true) {
      const first = tableFirst[slot];
      if (first === -1) {
        tableQx[slot] = qx;
        tableQy[slot] = qy;
        tableQz[slot] = qz;
        tableFirst[slot] = i;
        break;
      }
      if (
        tableQx[slot] === qx &&
        tableQy[slot] === qy &&
        tableQz[slot] === qz
      ) {
        parent[find(i)] = find(first);
        break;
      }
      slot = (slot + 1) & mask;
    }
  }
  const sumX = new Float64Array(count);
  const sumY = new Float64Array(count);
  const sumZ = new Float64Array(count);
  const counts = new Int32Array(count);
  const roots: number[] = [];
  for (let i = 0; i < count; i++) {
    const root = find(i);
    if (counts[root] === 0) roots.push(root);
    sumX[root] += position.getX(i);
    sumY[root] += position.getY(i);
    sumZ[root] += position.getZ(i);
    counts[root]++;
  }
  const m = matrix.elements;
  const rootLight = new Float32Array(count);
  for (let r = 0; r < roots.length; r++) {
    const root = roots[r];
    const inv = 1 / counts[root];
    const cx = sumX[root] * inv;
    const cy = sumY[root] * inv;
    const cz = sumZ[root] * inv;
    const wx = m[0] * cx + m[4] * cy + m[8] * cz + m[12];
    const wy = m[1] * cx + m[5] * cy + m[9] * cz + m[13];
    const wz = m[2] * cx + m[6] * cy + m[10] * cz + m[14];
    const key = `${Math.round(wx * 10)},${Math.round(wy * 10)},${Math.round(wz * 10)}`;
    let hash = 2166136261;
    for (let j = 0; j < key.length; j++)
      hash = Math.imul(hash ^ key.charCodeAt(j), 16777619) >>> 0;
    rootLight[root] =
      hash / 4294967296 < 0.47 ? 0.78 + ((hash >>> 8) % 23) / 100 : 0;
  }
  const result = new Float32Array(count);
  for (let i = 0; i < count; i++) result[i] = rootLight[find(i)];
  return result;
}

export function createNightStyle() {
  const prepared = new WeakSet<MeshStandardMaterial>();
  const albedos = new WeakMap<MeshStandardMaterial, Color>();
  const nightUniforms = new WeakMap<MeshStandardMaterial, { value: number }>();
  return {
    copyDayColor(source: MeshStandardMaterial, target: MeshStandardMaterial) {
      target.color.copy(albedos.get(source) ?? source.color);
    },
    apply(mesh: Mesh, night: boolean) {
      for (const material of Array.isArray(mesh.material)
        ? mesh.material
        : [mesh.material]) {
        if (!(material instanceof MeshStandardMaterial)) continue;
        if (
          ['grass', 'green', 'road', 'asphalt', 'path', 'treeCanopy'].includes(
            material.name,
          )
        ) {
          if (!albedos.has(material))
            albedos.set(material, material.color.clone());
          material.color
            .copy(albedos.get(material)!)
            .multiplyScalar(night ? 0.6 : 1);
        }
        if (material.name === 'lampGlass') {
          material.emissive.set('#fff0d0');
          material.emissiveIntensity = night ? 3.5 : 0;
          continue;
        }
        if (!/glass$/i.test(material.name) || material.name === 'courtGlass')
          continue;
        if (night && !mesh.geometry.hasAttribute('windowLight')) {
          mesh.updateWorldMatrix(true, false);
          mesh.geometry.setAttribute(
            'windowLight',
            new BufferAttribute(
              windowLights(mesh.geometry, mesh.matrixWorld),
              1,
            ),
          );
        }
        let uniform = nightUniforms.get(material);
        if (!uniform) {
          uniform = { value: 0 };
          nightUniforms.set(material, uniform);
        }
        uniform.value = night ? 1 : 0;
        material.userData.nightWindows = night;
        if (!prepared.has(material)) {
          prepared.add(material);
          const previousCompile = Object.getOwnPropertyDescriptor(
            material,
            'onBeforeCompile',
          )?.value as Material['onBeforeCompile'] | undefined;
          const previousCacheKey = Object.getOwnPropertyDescriptor(
            material,
            'customProgramCacheKey',
          )?.value as Material['customProgramCacheKey'] | undefined;
          material.onBeforeCompile = (shader, renderer) => {
            previousCompile?.call(material, shader, renderer);
            shader.uniforms.uNightWindows = uniform;
            shader.vertexShader =
              'attribute float windowLight; varying float vWindowLight;\n' +
              shader.vertexShader;
            shader.vertexShader = shader.vertexShader.replace(
              '#include <begin_vertex>',
              '#include <begin_vertex>\nvWindowLight = windowLight;',
            );
            shader.fragmentShader =
              'uniform float uNightWindows; varying float vWindowLight;\n' +
              shader.fragmentShader;
            shader.fragmentShader = shader.fragmentShader.replace(
              '#include <emissivemap_fragment>',
              '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= mix(1.0, vWindowLight, uNightWindows);',
            );
          };
          material.customProgramCacheKey = () => {
            const prev = previousCacheKey ? previousCacheKey.call(material) : '';
            return prev
              ? `${prev}+campus-window-light-v2`
              : 'campus-window-light-v2';
          };
          material.needsUpdate = true;
        }
        material.emissive.set('#ffe2b5');
        material.emissiveIntensity = night ? 1.5 : 0;
      }
    },
  };
}

/** Schematic road-edge lamps follow existing curb vertices, never add real lights. */
export function createRoadLights(root: Object3D) {
  root.updateMatrixWorld(true);
  const cells = new Map<string, Vector3>();
  const point = new Vector3();
  root.traverse((o) => {
    if (
      !(o instanceof Mesh) ||
      !(o.material instanceof MeshStandardMaterial) ||
      o.material.name !== 'curb'
    )
      return;
    const positions = o.geometry.getAttribute('position');
    for (let i = 0; i < positions.count; i++) {
      point.fromBufferAttribute(positions, i).applyMatrix4(o.matrixWorld);
      const key = `${Math.floor(point.x / 42)},${Math.floor(point.z / 42)}`;
      if (!cells.has(key))
        cells.set(key, point.clone().add(new Vector3(0, 5.8, 0)));
    }
  });
  const geometry = new BufferGeometry();
  geometry.setAttribute(
    'position',
    new BufferAttribute(
      new Float32Array([...cells.values()].flatMap((p) => p.toArray())),
      3,
    ),
  );
  const material = new ShaderMaterial({
    uniforms: {
      lampColor: { value: new Color('#ffdfad').multiplyScalar(3.5) },
      pixelRatio: { value: 1 },
    },
    vertexShader: `uniform float pixelRatio;
      void main() { vec4 p = modelViewMatrix * vec4(position,1.0); gl_Position = projectionMatrix * p;
        gl_PointSize = clamp(1600.0 / max(1.0, -p.z), 1.4, 5.0) * pixelRatio; }`,
    fragmentShader: `uniform vec3 lampColor;
      void main() { float radius = length(gl_PointCoord - 0.5);
        float alpha = 1.0 - smoothstep(0.12,0.5,radius); if(alpha<0.02) discard;
        gl_FragColor = vec4(lampColor,alpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    transparent: true,
    depthWrite: false,
  });
  const lights = new Points(geometry, material);
  lights.name = 'road-night-lights';
  return lights;
}
