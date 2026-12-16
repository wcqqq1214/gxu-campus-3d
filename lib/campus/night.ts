import { mathSconces, studyMaterials } from './study-rooms.ts';
import { studyColour, studyEmission, studyFragment } from './study-windows.ts';
import type { courtReflections } from './court-reflections.ts';
import type { plazaReflection } from './time-reflection.ts';
import { finishLobbyGlass } from './portico.ts';
import {
  neighbourhood,
  reflectedSurroundings,
  type WindowSurroundings,
} from './window-reflection.ts';
import {
  atriumFinish,
  libraryDoors,
  isFoyerGlazing,
  civilGlazing,
  workshopBay,
  isWindow,
  measureWindows,
  windowVertex,
  windowFragment,
} from './window-finish.ts';
import {
  AdditiveBlending,
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  MeshStandardMaterial,
  Points,
  RedFormat,
  ShaderMaterial,
  type Vector3,
  type Texture,
  Vector4,
  type Material,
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
  const idxArr = index?.array;
  for (let i = 0; i < indexCount; i += 3) {
    const a = idxArr ? idxArr[i] : i;
    const ra = find(a);
    const v1 = idxArr ? idxArr[i + 1] : i + 1;
    const v2 = idxArr ? idxArr[i + 2] : i + 2;
    parent[find(v1)] = ra;
    parent[find(v2)] = ra;
  }
  const posArr =
    position instanceof BufferAttribute && position.itemSize === 3
      ? position.array
      : null;
  // Separate triangles without an index can still share corners in the same pane.
  let cap = 16;
  while (cap < count * 2) cap <<= 1;
  const mask = cap - 1;
  const tableQx = new Int32Array(cap);
  const tableQy = new Int32Array(cap);
  const tableQz = new Int32Array(cap);
  const tableFirst = new Int32Array(cap).fill(-1);
  for (let i = 0; i < count; i++) {
    const qx = posArr
      ? Math.round(posArr[i * 3] * 1000) | 0
      : Math.round(position.getX(i) * 1000) | 0;
    const qy = posArr
      ? Math.round(posArr[i * 3 + 1] * 1000) | 0
      : Math.round(position.getY(i) * 1000) | 0;
    const qz = posArr
      ? Math.round(posArr[i * 3 + 2] * 1000) | 0
      : Math.round(position.getZ(i) * 1000) | 0;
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
    if (posArr) {
      const i3 = i * 3;
      sumX[root] += posArr[i3];
      sumY[root] += posArr[i3 + 1];
      sumZ[root] += posArr[i3 + 2];
    } else {
      sumX[root] += position.getX(i);
      sumY[root] += position.getY(i);
      sumZ[root] += position.getZ(i);
    }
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
    const civil = civilGlazing(wx, wy, wz);
    if (civil !== undefined) {
      rootLight[root] = civil;
      continue;
    }
    const shop = workshopBay(wx, wy, wz);
    if (shop >= 0) {
      rootLight[root] = shop % 5 < 2 ? 0.226 : 0;
      continue;
    }
    if (isFoyerGlazing(wx, wy, wz)) {
      rootLight[root] = 0.24;
      continue;
    }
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

// The brick material is shared with distant façades. Let light fall off
// around the actual spiral, below the roof and the water tank.
const towerFinishes = new Set([
  'studentTowerMasonry',
  'studentTowerBrick',
  'studentTowerTank',
  'cafeCopperRail',
  'cafeStairSteel',
  'cafeChequerPlate',
]);

const auditoriumFinishes = new Set([
  'auditoriumGranite',
  'auditoriumStone',
  'auditoriumAshlar',
  'auditoriumIvory',
  'auditoriumBrass',
  'auditoriumFrame',
]);

// A broad pool from the downlights, and a pair of narrower beams at the
// outer piers. Dimensions are metres, relative to the centre of the porch.
const porchLight = `
  vec3 hall = porchOffset / vec3(16.35, 12.65, 7.06);
  vec3 pier = (abs(porchOffset) - vec3(8.115,0.,0.)) / vec3(2.66, 8.43, 3.12);
  float porch = 1. - smoothstep(.03,1., dot(hall,hall));
  float accent = 1. - smoothstep(.01,1., dot(pier,pier));
  totalEmissiveRadiance *= .72 * porch + .65 * accent;
`;

type IndirectLight = {
  key: string;
  tint: string;
  intensity: number;
  projection?: { origin: string; offset: string; falloff: string };
};

const indirect = new Map<string, IndirectLight>();
function lightMaterials(names: Iterable<string>, light: IndirectLight) {
  for (const name of names) indirect.set(name, light);
}

lightMaterials(towerFinishes, {
  key: 'tower-wash-v1',
  tint: '#ffd9ad',
  intensity: 0.54,
  projection: {
    origin: 'vec3(239.9,6.54,-50.12)',
    offset: 'towerOffset',
    falloff:
      'totalEmissiveRadiance *= 1. - smoothstep(1.8,6.65,length(towerOffset));',
  },
});
lightMaterials(auditoriumFinishes, {
  key: 'auditorium-wash-v1',
  tint: '#ffe0b9',
  intensity: 0.395,
  projection: {
    origin: 'vec3(-380.5105,7.58,666.58)',
    offset: 'porchOffset',
    falloff: porchLight,
  },
});
lightMaterials(['artsPorticoLimestone', 'artsLettering'], {
  key: 'arts-porch-v1',
  tint: '#ffddb2',
  intensity: 0.32,
  projection: {
    origin: 'vec3(351.62,5.46,132.13)',
    offset: 'artsOffset',
    falloff:
      'totalEmissiveRadiance *= 1. - smoothstep(2.64,9.82,length(artsOffset));',
  },
});
lightMaterials(['sportsCollegeCreamStone', 'sportsCollegeLettering'], {
  key: 'sports-porch-v1',
  tint: '#ffdda9',
  intensity: 0.415,
  projection: {
    origin: 'vec3(-163.38,4.31,437.92)',
    offset: 'sportsOffset',
    falloff:
      'totalEmissiveRadiance *= 1. - smoothstep(1.45,4.562,length(sportsOffset));',
  },
});
lightMaterials(['gymCladding'], {
  key: 'west-stadium-v1',
  tint: '#ffe4bd',
  intensity: 0.184,
  projection: {
    origin: 'vec3(-85.46,8.52,395.828)',
    offset: 'stadiumOffset',
    falloff:
      'totalEmissiveRadiance *= 1. - smoothstep(8.21,27.3,length(stadiumOffset));',
  },
});
// timeLetter also appears on other buildings. Limit the small amount
// of light reflected from the lawn to the bronze letters on this plinth.
lightMaterials(['timeLetter'], {
  key: 'plaza-tablet-v1',
  tint: '#dec68d',
  intensity: 0.276,
  projection: {
    origin: 'vec3(191.224,2.823,355.219)',
    offset: 'tabletOffset',
    falloff:
      'totalEmissiveRadiance *= 1. - smoothstep(.81,1.65,length(tabletOffset));',
  },
});
lightMaterials(['libraryInk'], {
  key: 'library-letters-v1',
  tint: '#ffd484',
  intensity: 2.21,
  projection: {
    origin: 'vec3(208.003,15.18,487.953)',
    offset: 'libraryLetter',
    falloff:
      'totalEmissiveRadiance *= 1. - smoothstep(41.2,42.8,length(libraryLetter));',
  },
});
const {
  center: [mx, mn, mz],
  scale: [sx, sn, sz],
} = mathSconces;
lightMaterials(['mathPorticoStone'], {
  key: 'mathematics-wall-lights',
  tint: '#ffdbac',
  intensity: 1.21,
  projection: {
    origin: `vec3(${mx},${mz},${-mn})`,
    offset: 'mathPorch',
    falloff: `
      vec3 lampDelta = abs(mathPorch) - vec3(${mathSconces.offset},0.,0.);
      float lampDist = length(lampDelta*vec3(${sx},${sz},${sn}));
      totalEmissiveRadiance *= mix(1.,${mathSconces.indirect},smoothstep(0.,${mathSconces.radius},lampDist));`,
  },
});
lightMaterials(['mathFoyer'], {
  key: 'mathematics-lobby',
  tint: '#ffe4c7',
  intensity: 1.32,
});
lightMaterials(['campusExhibition'], {
  key: 'gallery-indirect-v1',
  tint: '#ffe6bf',
  intensity: 1.46,
});

function projectLight(material: MeshStandardMaterial, light: IndirectLight) {
  const compile = material.onBeforeCompile.bind(material);
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    compile(shader, renderer);
    if (light.projection) {
      const { offset, origin } = light.projection;
      const varying = 'varying vec3 ' + offset + ';\n';
      shader.vertexShader =
        varying +
        shader.vertexShader.replace(
          '#include <worldpos_vertex>',
          `#include <worldpos_vertex>
        vec4 washPoint = vec4(transformed,1.);
        #ifdef USE_BATCHING
          washPoint = batchingMatrix * washPoint;
        #endif
        #ifdef USE_INSTANCING
          washPoint = instanceMatrix * washPoint;
        #endif
        ${offset} = (modelMatrix * washPoint).xyz - ${origin};`,
        );
      shader.fragmentShader = varying + shader.fragmentShader;
    }
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <emissivemap_fragment>',
      '#include <emissivemap_fragment>\n' +
        (material.name === 'libraryInk'
          ? ''
          : 'totalEmissiveRadiance *= diffuseColor.rgb;\n') +
        (light.projection?.falloff ?? ''),
    );
  };
  material.customProgramCacheKey = () => key + '+' + light.key;
  material.needsUpdate = true;
}

const DARKENED_MATERIALS = new Set([
  'grass',
  'green',
  'road',
  'asphalt',
  'path',
  'treeCanopy',
]);

export function createNightStyle(
  sky?: Texture,
  surrounds?: WindowSurroundings,
  plaza?: ReturnType<typeof plazaReflection>,
  courts?: ReturnType<typeof courtReflections>,
) {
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
        if (DARKENED_MATERIALS.has(material.name)) {
          if (!albedos.has(material))
            albedos.set(material, material.color.clone());
          material.color
            .copy(albedos.get(material)!)
            .multiplyScalar(night ? 0.6 : 1);
        }
        if (material.name === 'timeSilver' && plaza) {
          if (!prepared.has(material)) {
            plaza.finish(material);
            prepared.add(material);
          }
          continue;
        }
        const light = indirect.get(material.name);
        if (light) {
          if (!prepared.has(material)) {
            prepared.add(material);
            projectLight(material, light);
          }
          material.emissive.set(light.tint);
          material.emissiveIntensity = night ? light.intensity : 0;
          continue;
        }
        if (material.name === 'laboratory_shell') {
          material.emissive.set('#ffdfb2');
          material.emissiveIntensity = night ? 0.112 : 0;
          continue;
        }
        if (material.name === 'mathSignInk') {
          material.emissive.set('#ffcf75');
          material.emissiveIntensity = night ? 2.06 : 0;
          continue;
        }
        if (material.name === 'mechSignBlue') {
          // Reflected canopy light on the raised navy lettering.
          material.emissive.set('#94a7bf');
          material.emissiveIntensity = night ? 0.19 : 0;
          continue;
        }
        if (material.name === 'huixueLettering') {
          material.emissive.set('#ffedd0');
          material.emissiveIntensity = night ? 0.38 : 0;
          continue;
        }
        if (material.name === 'campusLanternSilk') {
          material.emissive.set('#fb4117');
          material.emissiveIntensity = night ? 0.591 : 0;
          continue;
        }
        if (
          material.name === 'huiLobbyLight' ||
          material.name === 'libraryReadingLamp'
        ) {
          material.emissive.set('#fede99');
          material.emissiveIntensity = night ? 2.26 : 0.45;
          continue;
        }
        if (
          material.name === 'lampGlass' ||
          material.name === 'campusGardenLamp'
        ) {
          material.emissive.set('#fff0d0');
          material.emissiveIntensity = night ? 3.5 : 0;
          continue;
        }
        if (
          ['gateStone', 'gateTrim', 'gateRecess', 'gateRed'].includes(
            material.name,
          )
        ) {
          const name = material.name;
          material.emissive.set(name === 'gateRed' ? '#ec3015' : '#ffce93');
          material.emissiveIntensity = night
            ? ({
                gateStone: 0.32,
                gateTrim: 0.46,
                gateRecess: 0.105,
                gateRed: 1.19,
              }[name] ?? 0)
            : 0;
          continue;
        }
        if (
          material.name === 'libraryDoorPane' ||
          material.name === 'cafeClearPane'
        ) {
          if (sky && !prepared.has(material)) {
            prepared.add(material);
            libraryDoors(material, sky);
          }
          continue;
        }
        if (material.name === 'agriFoyerGlass') {
          if (sky && !prepared.has(material)) {
            prepared.add(material);
            atriumFinish(material, sky);
          }
          material.emissive.set('#ffc890');
          material.emissiveIntensity = night ? 0.98 : 0;
          continue;
        }
        if (
          sky &&
          surrounds?.lobby &&
          (material.name === 'huiDoorGlass' ||
            material.name === 'huiMirror' ||
            material.name === 'huiSkyGlass')
        ) {
          let light = nightUniforms.get(material);
          if (!light) {
            light = { value: 0 };
            nightUniforms.set(material, light);
            finishLobbyGlass(material, sky, surrounds, surrounds.lobby, light);
          }
          light.value = night ? 1 : 0;
          continue;
        }
        if (!isWindow(material.name)) continue;
        const study =
          surrounds?.study &&
          studyMaterials.has(material.name.replace(/\.\d+$/, ''))
            ? surrounds.study
            : undefined;
        study?.prepare(night);
        if (
          !mesh.geometry.hasAttribute('campusPane') &&
          mesh.geometry.hasAttribute('position')
        ) {
          mesh.geometry.setAttribute(
            'campusPane',
            measureWindows(mesh.geometry),
          );
        }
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
          const glass = courts?.program;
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
            if (study) {
              shader.uniforms.studyRooms = study.sampler;
              shader.fragmentShader = studyFragment + shader.fragmentShader;
            }
            shader.vertexShader =
              'attribute vec4 campusPane; varying vec4 vPane; varying float vBlind; attribute float windowLight; varying float vWindowLight;\n' +
              shader.vertexShader;
            shader.vertexShader = shader.vertexShader.replace(
              '#include <begin_vertex>',
              '#include <begin_vertex>\nvWindowLight = windowLight;' +
                windowVertex,
            );
            shader.fragmentShader =
              'varying vec4 vPane; varying float vBlind; uniform float uNightWindows; varying float vWindowLight;\n' +
              shader.fragmentShader;
            shader.fragmentShader = shader.fragmentShader.replace(
              '#include <color_fragment>',
              '#include <color_fragment>\n' +
                windowFragment +
                (study ? studyColour : ''),
            );
            if (sky && surrounds) {
              shader.uniforms.paneCover = { value: surrounds.mask };
              shader.uniforms.paneBounds = { value: surrounds.bounds };
              shader.uniforms.paneLayers = surrounds.contact;
              shader.uniforms.paneSky = { value: sky };
              if (glass) Object.assign(shader.uniforms, glass.uniforms);
              shader.fragmentShader =
                (glass?.functions ?? '') +
                neighbourhood +
                shader.fragmentShader.replace(
                  '#include <lights_fragment_end>',
                  '#include <lights_fragment_end>\n' +
                    reflectedSurroundings(glass?.code),
                );
            }
            shader.fragmentShader = shader.fragmentShader.replace(
              '#include <emissivemap_fragment>',
              `#include <emissivemap_fragment>
               vec3 lampTemp = mix(vec3(1.08,.89,.66), vec3(.71,.98,1.43), smoothstep(.26,.88,fract(vBlind*13.01)));
               totalEmissiveRadiance *= mix(vec3(1.),lampTemp * vWindowLight * roomLight, uNightWindows);\n${study ? studyEmission : ''}`,
            );
          };
          material.customProgramCacheKey = () => {
            const prev = previousCacheKey
              ? previousCacheKey.call(material)
              : '';
            return (
              prev +
              (sky && surrounds ? '+campus-glazing-v5' : '+campus-window-v5') +
              (glass ? '+court-horizon' : '') +
              (study ? '+study-rooms' : '')
            );
          };
          material.needsUpdate = true;
        }
        material.emissive.set('#ffe2b5');
        material.emissiveIntensity = night
          ? material.name === 'libraryRibbon'
            ? 0.76
            : material.name === 'artsCourtyardGlass'
              ? 0.885
              : 1.5
          : 0;
      }
    },
  };
}

/** Project the existing lamps onto pavement and lawn without adding hundreds
 * of point lights. The single channel is allocated only on the first night. */
export function roadIllumination(lamps: Points) {
  const geometry = lamps.geometry;
  geometry.computeBoundingBox();
  const bounds = geometry.boundingBox!.clone().expandByScalar(14);
  if (bounds.isEmpty()) return null;
  const { min, max } = bounds;
  const size = 1536;
  const data = new Uint8Array(size * size);
  const dx = (max.x - min.x) / size;
  const dz = (max.z - min.z) / size;
  const positions = geometry.getAttribute('position');
  for (let i = 0; i < positions.count; i++) {
    const x = positions.getX(i) - min.x;
    const z = positions.getZ(i) - min.z;
    for (let y = Math.floor((z - 13) / dz); y < (z + 13) / dz; y++) {
      for (let u = Math.floor((x - 13) / dx); u < (x + 13) / dx; u++) {
        const d2 = ((u + 0.5) * dx - x) ** 2 + ((y + 0.5) * dz - z) ** 2;
        if (d2 >= 169) continue;
        const k = y * size + u;
        data[k] = Math.max(
          data[k],
          (255 * (1 - d2 / 169) ** 2) / (1 + d2 / 46),
        );
      }
    }
  }
  // The 18 recessed downlights in huicui_front.hotel_lobby share two warm
  // pools on the polished steps. Retain the true lamp locations on the road.
  // This raster is also packed in the Blender master for the night preset.
  for (const [e, n, rx, rz, power] of [
    [-84.9, 606.7, 8.35, 5.2, 0.78],
    [-84.94, 603.4, 8.68, 5.09, 0.51],
    // Time Plaza. Three upward beams and the low garden lanterns.
    [193.17, 345.738, 16.45, 16.45, 0.232],
    [201.046, 343.118, 7.47, 7.47, 0.709],
    [186.963, 340.227, 7.47, 7.47, 0.681],
    [191.501, 353.868, 7.47, 7.47, 0.735],
    [188.3642, 384.4225, 7.08, 7.08, 0.644],
    [205.1057, 379.4144, 7.08, 7.08, 0.644],
    [182.8837, 367.1766, 7.08, 7.08, 0.644],
    [203.2357, 361.8988, 7.08, 7.08, 0.644],
    [175.3036, 344.9841, 7.08, 7.08, 0.644],
    [209.3535, 338.7312, 7.08, 7.08, 0.644],
    [184.7406, 329.6861, 7.08, 7.08, 0.644],
    [203.2698, 323.7451, 7.08, 7.08, 0.644],
    [188.2172, 309.5386, 7.08, 7.08, 0.644],
    [199.2655, 308.2965, 7.08, 7.08, 0.644],
    [167.7488, 312.0421, 7.08, 7.08, 0.644],
    [153.7018, 314.8771, 7.08, 7.08, 0.644],
    [208.6974, 303.5499, 7.08, 7.08, 0.644],
    [183.6437, 291.3485, 7.08, 7.08, 0.644],
    [195.2033, 288.4376, 7.08, 7.08, 0.644],
    [180.0011, 273.0673, 7.08, 7.08, 0.644],
    [191.8066, 275.0792, 7.08, 7.08, 0.644],
    [189.5065, 260.9518, 7.08, 7.08, 0.644],
    [168.8163, 265.0436, 7.08, 7.08, 0.644],
    [199.1544, 258.3766, 7.08, 7.08, 0.644],
    // Hospital. Two porches, the covered cycle rack and four low lamps.
    [380.744, 262.201, 4.732, 4.573, 0.547],
    [381.012, 265.035, 4.811, 4.73, 0.641],
    [382.063, 267.633, 4.753, 4.574, 0.547],
    [405.363, 240.125, 4.979, 5.35, 0.807],
    [384.695, 284.364, 4.238, 3.891, 0.512],
    [379.214, 285.691, 4.347, 3.931, 0.512],
    [394.137, 282.138, 2.919, 3.097, 0.587],
    [410.854, 278.089, 2.919, 3.097, 0.587],
    [427.084, 274.158, 2.919, 3.097, 0.587],
    [436.969, 271.764, 2.919, 3.097, 0.587],
    // Agriculture. Two nine-globe lamps, plus the recessed central bay.
    [290.318, 357.823, 8.264, 7.694, 0.801],
    [329.123, 348.654, 8.264, 7.694, 0.801],
    ...[-1, 0, 1].map((s) => [
      305.692 + s * 4.71,
      344.61 - s * 1.068,
      5.409,
      6.021,
      0.77,
    ]),
    // Forestry's five soffit lamps and the recessed Animal Science porch.
    ...[-1, 0, 1].map((s) => [
      154.988 + s * 3.91,
      121.234 - s * 0.851,
      4.33,
      4.58,
      0.713,
    ]),
    ...[-1, 0, 1].map((s) => [
      300.368 + s * 3.481,
      254.634 - s * 0.697,
      4.062,
      5.133,
      0.753,
    ]),
    // Life Sciences. Follow the six soffit lights down the diagonal
    // south front, with a separate pair of heads towards the west lawn.
    ...Array.from({ length: 6 }, (_, i) => [
      54.572 + 5.8626 * i,
      230.226 - 1.2764 * i,
      4.313,
      8.851,
      0.729,
    ]),
    [51.462, 250.876, 7.16, 7.51, 0.684],
    // The angled Sports College entrance and the two training hall hoods.
    [-163.627, 437.649, 4.6, 4.9, 0.737],
    [-153.502, 413.918, 4.8, 4.21, 0.703],
    [-153.424, 391.972, 4.8, 4.21, 0.703],
    // Opal standards at the outside beds, the three south hoods and the
    // west entrance below the stadium gallery.
    ...[-1, 1].map((s) => [-85.46 + s * 14.15, 412.63, 8.31, 8.68, 0.78]),
    ...[-1, 0, 1].map((s) => [-85.46 + s * 7.8, 394.721, 4.88, 3.739, 0.717]),
    [-85.46, 405.803, 20.63, 12.284, 0.427],
    [-85.46, 412.616, 14.32, 11.51, 0.246],
    [-129.341, 355.9, 5.38, 5.46, 0.748],
    // Pairs of recessed lights along the open passage into Journalism.
    [-43.437, 663.059, 4.84, 4.51, 0.698],
    ...Array.from({ length: 7 }, (_, i) => [
      -66.466 + 3.6398 * i,
      627.649 - 0.03733 * i,
      4.1,
      3.84,
      0.671,
    ]),
    // Two piers under the swept canopy and the lamps on the north wall.
    [-266.334, 1047.13, 6.361, 6.82, 0.633],
    [-261.11, 1044.211, 4.619, 4.373, 0.579],
    ...[0, 2, 4, 6, 8].map((i) => [
      -257.3274 + (i + 0.5) * (42.04 / 9),
      1042.376,
      4.55,
      4.439,
      i === 6 ? 0.836 : 0.57,
    ]),
    // Beneath both projecting canopies of Teaching Six. The central
    // passage continues past the columns, then opens on the three courts.
    ...[-1, 1].flatMap((side) =>
      [-20, -10, 0, 10, 20].map((u) => [
        263.969865 + 0.979999 * u - 0.199004 * 33 * side,
        135.710212 - 0.199004 * u - 0.979999 * 33 * side,
        8.97,
        7.91,
        0.645,
      ]),
    ),
    ...[-25, -17, -9, -2, 7, 15, 23].map((v) => [
      263.969865 - 0.199004 * v,
      135.710212 - 0.979999 * v,
      5.88,
      7.48,
      0.518,
    ]),
    // Four pairs on the flank passages. Match the underside strips
    // between the existing beams and the two outer canopy fittings.
    ...[-1, 1].flatMap((side) =>
      [41.64, 45.96, 50.28, 54.6, 58.631].map((u) => [
        263.969865 + 0.979999 * u * side,
        135.710212 - 0.199004 * u * side,
        4.66,
        4.42,
        0.424,
      ]),
    ),
    // Long-armed lamps beyond the openings to the two bicycle stands.
    ...[-1, 1].map((sign) => {
      const u = -0.55 + sign * 9.891;
      return [
        208.0031 + 0.979523 * u - 0.201333 * 59.6,
        487.9534 - 0.201333 * u - 0.979523 * 59.6,
        8.75,
        8.65,
        0.732,
      ];
    }),
    // Two bicycle canopies at right angles, across the ends of the walk.
    ...[
      ...[-57.066, -53.246, -49.426].map((u) => [u, 51.968]),
      ...[-2, -1, 0, 1, 2].map((i) => [59.91, 37.48 + i * 3.7904]),
    ].map(([u, v]) => [
      208.0031 + 0.979523 * u - 0.201333 * v,
      487.9534 - 0.201333 * u - 0.979523 * v,
      4.288,
      4.14,
      0.372,
    ]),
    // Library north entrance. Beam centres and the inner line of lights
    // follow the mapped local axis of the eight-column portico.
    ...[37.8, 31.55, 26.32, 23.05].flatMap((v) =>
      (v > 36
        ? [-11.2, -6.72, -2.24, 2.24, 6.72, 11.2]
        : v > 30
          ? [-6.72, -2.24, 2.24, 6.72]
          : [-3.23, 0, 3.23]
      ).map((u) => [
        207.46436 + 0.979523 * u - 0.201333 * v,
        488.064107 - 0.201333 * u - 0.979523 * v,
        v > 30 ? 6.39 : 3.83,
        v > 30 ? 6.87 : 4.27,
        v > 30 ? 0.57 : 0.83,
      ]),
    ),
    // South reading-room threshold, side returns and the stair landing.
    ...[-16.6, -11.79, -6.99, -2.29, 2.29, 6.99, 11.79, 16.6].map((u) => [
      217.7825 + 0.979523 * u,
      526.5917 - 0.201333 * u,
      6.83,
      7.9,
      0.57,
    ]),
    [216.155, 518.706, 4.83, 6.51, 0.86],
    [209.91, 518.12, 5.643, 4.282, 0.336],
    [221.67, 515.72, 5.643, 4.282, 0.336],
    // Comprehensive Laboratory. The high ceiling gives broad, overlapping
    // pools. The low transom lights are more concentrated on the two doors.
    ...[-9.584, -3.594, 3.594, 9.584].flatMap((u) =>
      [-2, -1, 0, 1, 2].map((i) => [
        -377.64571 + u,
        907.61422 + i * 7.304,
        10.42,
        11.65,
        0.406,
      ]),
    ),
    ...[-1, 1].flatMap((s) => [
      [-377.64571 + s * 12.521, 907.61422, 4.82, 5.65, 0.738],
      ...[-1, 1].flatMap((j) =>
        [3.94, 11.82, 19.7, 27.58, 35.46].map((x) => [
          -377.64571 + s * x,
          907.61422 + j * 22.36,
          10.64,
          13.6,
          0.413,
        ]),
      ),
    ]),
    // Rose-tiled east porch and shallow north arch at Teaching Eleven.
    [457.027, 238.621, 3.811, 4.314, 0.762],
    [424.727, 237.271, 3.843, 4.73, 0.702],
    // The lecture hall entrance, and two pairs of column lights in the beds.
    ...[-1, 1].flatMap((s) => [
      [159.70631 + s * 1.65, -522.956, 5.994, 4.52, 0.782],
      [159.70631 + s * 15.47, -518.074, 5.608, 5.42, 0.684],
      [159.70631 + s * 25.92, -509.15, 5.817, 5.82, 0.704],
    ]),
    // Two pairs of warm downlights under each Electrical canopy.
    ...[-361.4, -314.35].flatMap((x) =>
      [-1.92, 1.92].map((dx) => [x + dx, 826.218, 3.954, 4.161, 0.674]),
    ),
    [-304.498, 813.5, 3.268, 6.802, 0.536],
    [-371.245, 813.5, 3.314, 6.751, 0.557],
    // Recessed lamps inside the three-sided Civil Engineering portico.
    ...[
      [-11.94, -8.15, -4.32, -0.47, 1.299],
      [-10.9, -7.337, -3.751, -0.521],
      [-8.81, -6.027, -3.439],
    ].flatMap((row, j) =>
      row.map((u) => [
        -476.7697 + u,
        838.05036 + [1.55, 3.801, 5.976][j],
        4.675,
        4.21,
        0.714 - j * 0.093,
      ]),
    ),
    // The eight surface-mounted fixtures share four pools on the narrow
    // walk through Teaching Building 16. Local north follows its skew axis.
    ...[-9.734, -4.377, 2.746, 8.941].map((v) => [
      6.89026 + v * 0.111764,
      -1253.38579 - v * 0.993735,
      3.633,
      4.561,
      0.676,
    ]),
    ...[-8.021, -1.562, 4.757, 10.489].map((v) => [
      1.91695 + v * 0.130834,
      -1203.85726 - v * 0.991404,
      3.525,
      4.221,
      0.647,
    ]),
    // Recessed lights inside the food engineering portico.
    [-567.893, 1102.68, 4.974, 3.83, 0.711],
    [-567.893, 1107.32, 4.974, 3.83, 0.711],
    [-598.32, 1069.75, 4.142, 4.209, 0.536],
    // Continuous mechanical college lobby behind four double doors.
    ...[-4.547, -1.512, 1.512, 4.547].map((dx) => [
      -268.35 + dx,
      1027.672,
      3.584,
      4.011,
      0.705,
    ]),
    [-283.228, 1015, 3.84, 2.897, 0.582],
    // Lamp under the shallow west hood of the two-storey red house.
    [-131.49, 729.313, 3.68, 3.37, 0.596],
    // East foyer spill and the two flower beds flanking the steps.
    ...Array.from({ length: 7 }, (_, i) => [
      -182.05,
      510.725 + (i - 3) * 2.545,
      4.55,
      3.56,
      0.424,
    ]),
    [-178.8, 510.725, 7.2, 14.7, 0.205],
    ...[-17.99, 17.99].map((offset) => [
      -175.195,
      510.725 + offset,
      5.9,
      5.7,
      0.496,
    ]),
    // White forked lamps on each side of the west porch at Huixue Hall.
    [-281.94, 510.725, 5.6, 8.4, 0.78],
    ...[-29.09, -10.72, 10.72, 29.09].map((offset) => [
      -289.923,
      510.725 + offset,
      5.86,
      5.7,
      0.662,
    ]),
    ...[-35.146, 35.146].map((offset) => [
      -158.033,
      510.725 + offset,
      5.86,
      5.7,
      0.662,
    ]),
    // Yulin Hall's two recessed entrances and the globes between the trees.
    [-100.565, 805.82, 5.982, 4.57, 0.829],
    [-61.171, 804.87, 5.982, 4.57, 0.829],
    ...[-115.606, -107.274, -93.74, -74.006, -54.93, -43.541].map((x) => [
      x,
      815.354,
      x < -100 ? 6.69 : 7.247,
      5.42,
      0.741,
    ]),
    // Six downlights in the School of Arts portico.
    ...[-1.64, -5.97].flatMap((v) =>
      [-3.3, 0, 3.3].map((u) => [
        348.5625 - 0.228837 * u - 0.973465 * v,
        132.8493 - 0.973465 * u + 0.228837 * v,
        3.65,
        3.82,
        0.67,
      ]),
    ),
    [347.86, 132.98, 4.54, 5.81, 0.312],
    // Auditorium downlights, two low lamps and the eastern side door.
    ...[-3, -1, 1, 3].map((i) => [
      -380.5105 + i * 1.598,
      667.24,
      6.12,
      7.88,
      0.69,
    ]),
    ...[-1, 1].map((i) => [-380.5105 + i * 8.115, 666.75, 4.36, 5.5, 0.603]),
    [-365.57, 635.057, 4.45, 4.21, 0.687],
    // Activity Centre. Ring of downlights around the old water tower,
    // six lamps over the gallery return and five across the two entrances.
    ...Array.from({ length: 10 }, (_, i) => {
      const angle = ((i + 0.25) * Math.PI) / 5;
      return [
        239.9 + Math.cos(angle) * 5.29,
        -50.12 - Math.sin(angle) * 5.29,
        4.52,
        4.52,
        0.612,
      ];
    }),
    ...[68.39, 58.701, 53.164, 50.396, 46.243, 37.938].map((north) => [
      255.05,
      -north,
      3.8,
      3.67,
      0.628,
    ]),
    ...[
      [274.46, -23.866],
      [280.527, -23.278],
      [283.697, -22.525],
      [319.396, -36.866],
      [320.073, -39.781],
    ].map(([x, z]) => [x, z, 4.91, 4.26, 0.728]),
    // Globe standards and grille lights at the materials college.
    [-497.46, 887.48, 5.67, 5.61, 0.635],
    [-502.83, 911.38, 5.63, 5.61, 0.635],
    [-514.45, 899.49, 5.38, 5.48, 0.553],
    // Round columns at the western colonnade and central entry of Teaching Four.
    ...Array.from({ length: 3 }, (_, i) => [
      -268.334 - 5.73 * i,
      822.164,
      4.921,
      4.563,
      0.646,
    ]),
    [-239.17, 821.498, 3.729, 3.76, 0.583],
    // The red building and Mathematics face each other across the garden.
    [-222.06, 851.28, 4.632, 4.41, 0.769],
    ...Array.from({ length: 8 }, (_, i) => [
      -282.54 + 3.982 * i,
      848.66,
      3.54,
      3.33,
      0.499,
    ]),
    [-264.35, 865.584, 5.143, 4.49, 0.701],
    [-223.12, 867.146, 4.859, 3.86, 0.696],
    [-274.416, 885.344, 6.791, 5.316, 0.825],
    [-227.28, 879.531, 6.213, 4.617, 0.668],
    ...[
      [-224.831, 860.823],
      [-239.182, 857.038],
      [-255.856, 857.304],
      [-205.762, 860.884],
      [-273.282, 858.866],
    ].map(([x, z]) => [x, z, 4.321, 4.337, 0.635]),
    // Eight small soffit lamps across the splayed entrance of Teaching Ten.
    [168.033, 206.354, 4.14, 4.59, 0.725],
    [170.374, 205.702, 4.14, 4.59, 0.725],
    [172.715, 205.05, 4.14, 4.59, 0.725],
    // The square luminaires along the computing arcade.
    ...Array.from({ length: 7 }, (_, i) => [
      -234 + 4 * i,
      748.71,
      4.65,
      4.95,
      0.648,
    ]),
    // Two short green lamps at the outside of the curved paving in Buyu Garden.
    [243.583, 193.405, 5.4, 5.4, 0.584],
    [305.686, 180.794, 5.4, 5.4, 0.584],
  ]) {
    const x = e - min.x,
      z = n - min.z;
    for (
      let y = Math.max(0, Math.floor((z - rz) / dz));
      y < Math.min(size, (z + rz) / dz);
      y++
    )
      for (
        let u = Math.max(0, Math.floor((x - rx) / dx));
        u < Math.min(size, (x + rx) / dx);
        u++
      ) {
        const r2 =
          (((u + 0.5) * dx - x) / rx) ** 2 + (((y + 0.5) * dz - z) / rz) ** 2;
        if (r2 >= 1) continue;
        const k = y * size + u;
        data[k] = Math.max(data[k], 255 * power * (1 - r2) ** 1.55);
      }
  }
  const texture = new DataTexture(data, size, size, RedFormat);
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return {
    texture,
    extent: new Vector4(min.x, min.z, max.x - min.x, max.z - min.z),
  };
}

/** Same lamp head centres as the physical posts in the day scene. */
export function createRoadLights(heads: Vector3[]) {
  const geometry = new BufferGeometry();
  geometry.setAttribute(
    'position',
    new BufferAttribute(new Float32Array(heads.flatMap((p) => p.toArray())), 3),
  );
  const material = new ShaderMaterial({
    uniforms: {
      lampColor: { value: new Color('#ffd18b').multiplyScalar(3.5) },
      pixelRatio: { value: 1 },
    },
    vertexShader: `uniform float pixelRatio;
      void main() { vec4 p = modelViewMatrix * vec4(position,1.0);
        // Show the core in front of the housing without disabling depth tests.
        p.xyz -= normalize(p.xyz)*.33;
        gl_Position = projectionMatrix * p;
        gl_PointSize = clamp(1960.0 / max(1.0, -p.z), 5.0, 102.0) * pixelRatio; }`,
    fragmentShader: `uniform vec3 lampColor;
      void main() { float radius = length(gl_PointCoord - 0.5);
        float alpha = min(1.,exp(-radius*radius*430.)+.091*exp(-radius*radius*29.))*(1.-smoothstep(.34,.50,radius));
        if(alpha<0.002) discard;
        gl_FragColor = vec4(lampColor,alpha);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    transparent: true,
    blending: AdditiveBlending,
    depthWrite: false,
  });
  const lights = new Points(geometry, material);
  lights.name = 'road-night-lights';
  return lights;
}
