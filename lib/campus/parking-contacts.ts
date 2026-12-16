import * as THREE from 'three';

interface Parking {
  cycles: number[][];
  shuttles?: number[][];
}

const density = 40; // texels per campus metre
const maskName = 'campusWheelContact';

// Keep the long sides of large courtyards out of the texture. The slab
// can extend far beyond these UVs. The material fades to white at the edge.
export function parkingContacts(
  geometry: THREE.BufferGeometry,
  { cycles, shuttles = [] }: Parking,
) {
  if (!cycles.length && !shuttles.length) return null;
  const box = new THREE.Box2();
  const p = new THREE.Vector2();
  function reserve(rows: number[][], r: number) {
    for (const [x, n] of rows) {
      box.expandByPoint(p.set(x - r, -n - r));
      box.expandByPoint(p.set(x + r, -n + r));
    }
  }
  reserve(cycles, 1.03);
  reserve(shuttles, 2.82);
  // Include a small neutral margin to allow for filtering at grazing angles.
  const x0 = Math.floor(box.min.x * density) - 7;
  const z0 = Math.floor(box.min.y * density) - 7;
  const w = Math.ceil(box.max.x * density) + 7 - x0;
  const h = Math.ceil(box.max.y * density) + 7 - z0;
  const positions = geometry.getAttribute('position');
  const uv = new Float32Array(2 * positions.count);
  for (let i = 0; i < positions.count; i++) {
    uv[2 * i] = (positions.getX(i) * density - x0) / w;
    uv[2 * i + 1] = (positions.getZ(i) * density - z0) / h;
  }
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));

  // All marks have the same tint. Store only their combined opacity. Visit
  // pixels in each oriented ellipse rather than scanning the whole slab.
  const pixels = new Uint8Array(w * h);
  function vehicle(row: number[], bus: boolean) {
    const [x, n, , angle] = row;
    const baseX = x * density - x0,
      baseZ = -n * density - z0;
    const c = Math.cos(angle),
      s = Math.sin(angle);
    function shade(
      u: number,
      v: number,
      length: number,
      width: number,
      strength: number,
    ) {
      const cx = baseX + (u * c + v * s) * density;
      const cz = baseZ + (v * c - u * s) * density;
      const rx = length * density,
        rz = width * density;
      const dx = Math.hypot(rx * c, rz * s),
        dz = Math.hypot(rx * s, rz * c);
      const left = Math.floor(cx - dx),
        right = Math.ceil(cx + dx);
      const top = Math.floor(cz - dz),
        bottom = Math.ceil(cz + dz);
      for (let j = top; j < bottom; j++) {
        const b = j + 0.5 - cz;
        for (let i = left; i < right; i++) {
          const a = i + 0.5 - cx;
          const l = (a * c - b * s) / rx,
            d = (a * s + b * c) / rz;
          const r = Math.sqrt(l * l + d * d);
          if (r >= 1) continue;
          // Match the former ramp at the centre, .42 and the outer edge.
          const middle = 129 / 255;
          const value =
            r < 0.42
              ? 1 - ((1 - middle) * r) / 0.42
              : (middle * (1 - r)) / 0.58;
          const index = j * w + i;
          pixels[index] += Math.round((255 - pixels[index]) * strength * value);
        }
      }
    }
    if (bus) {
      shade(0, 0, 2.82, 1.08, 0.48);
      for (const u of [-1.43, 1.43])
        for (const v of [-0.681, 0.681]) {
          shade(u, v, 0.49, 0.28, 0.47);
          shade(u, v, 0.24, 0.14, 0.72);
        }
    } else {
      shade(0, 0, 1.03, 0.43, 0.25);
      for (const u of [-0.51, 0.51]) {
        shade(u, 0, 0.33, 0.14, 0.36);
        shade(u, 0, 0.16, 0.06, 0.68);
      }
    }
  }
  for (const row of cycles) vehicle(row, false);
  for (const row of shuttles) vehicle(row, true);

  const map = new THREE.DataTexture(pixels, w, h, THREE.RedFormat);
  map.name = maskName;
  map.generateMipmaps = true;
  map.magFilter = THREE.LinearFilter;
  map.minFilter = THREE.LinearMipmapLinearFilter;
  map.anisotropy = 4;
  map.needsUpdate = true;
  return map;
}

// Apply last so the mask composes with the road lighting and stone courses.
// A clamped mip can otherwise project a long streak across an empty apron.
export function finishParking(material: THREE.MeshStandardMaterial) {
  if (material.map?.name !== maskName) return;
  const compile = material.onBeforeCompile.bind(material);
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    compile(shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <map_fragment>',
      `
      vec2 border = min(vMapUv,1.-vMapUv)/max(fwidth(vMapUv),vec2(.000001));
      float wheelShadow=texture2D(map,vMapUv).r*smoothstep(0.,1.,min(border.x,border.y));
      diffuseColor.rgb *= mix(vec3(1.),vec3(17.,24.,32.)/255.,wheelShadow);
      `,
    );
  };
  material.customProgramCacheKey = () => key + '-parking-r8';
  material.needsUpdate = true;
}
