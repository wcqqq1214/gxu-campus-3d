import {
  CanvasTexture,
  Color,
  Vector2,
  Vector4,
  type DataTexture,
  type InstancedMesh,
  type MeshStandardMaterial,
  type Points,
} from 'three';
import type { Building } from './types';
import type { CampusBoundary } from './boundary';
import { foliageTile, styleCanopy } from './foliage.ts';
import { studyWindows, entranceWash, entranceWashProfileIndex } from './study-windows.ts';
import { roadIllumination } from './night.ts';
import { finishLanding, northLobby } from './portico.ts';
import { applyRoadSurface, lampReceivers } from './road-surface.ts';

/** A presentation-only mask: the existing campus outline stays geographically unchanged. */
export function createContextStyle(buildings: Building[]) {
  const foliage = foliageTile();
  const study = studyWindows();
  const lobby = northLobby(
    buildings.find((b) => b.landmark === 'huicui'),
    foliage,
  );
  const canvas = document.createElement('canvas');
  canvas.width = 1152;
  canvas.height = 1504;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = 'red';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const mask = new CanvasTexture(canvas);
  mask.flipY = false;
  const bounds = new Vector4(0, 0, 1, 1);
  const applied = new WeakSet<MeshStandardMaterial>();
  // R is the geographic boundary. G and B hold soft contact shading for
  // buildings and visible trees, independently switchable without a re-bake.
  const contact = { value: new Vector2() };
  const lampMap = { value: null as DataTexture | null };
  const lampExtent = { value: new Vector4(0, 0, 1, 1) };
  const lampPower = { value: 0 };
  let sectors: InstancedMesh[] = [];
  let baked = false;
  function point(x: number, y: number) {
    return [
      ((x - bounds.x) / bounds.z) * canvas.width,
      ((y - bounds.y) / bounds.w) * canvas.height,
    ];
  }
  let avenueTrees: number[][] = [];
  const treeStamp = document.createElement('canvas');
  treeStamp.width = treeStamp.height = 32;
  {
    const brush = treeStamp.getContext('2d')!;
    const gradient = brush.createRadialGradient(16, 16, 0, 16, 16, 16);
    gradient.addColorStop(0, '#0000ff');
    gradient.addColorStop(0.5, '#000070');
    gradient.addColorStop(1, '#000000');
    brush.fillStyle = gradient;
    brush.fillRect(0, 0, 32, 32);
  }
  function shadeTrees() {
    if (!baked) return;
    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    ctx.fillStyle = '#ffff00';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.globalCompositeOperation = 'lighter';
    const invW = canvas.width / bounds.z;
    const invH = canvas.height / bounds.w;
    const bx = bounds.x;
    const by = bounds.y;
    for (let k = 0; k < avenueTrees.length; k++) {
      const row = avenueTrees[k];
      const u = (row[0] - bx) * invW;
      const v = (row[1] - by) * invH;
      const r = Math.max(1.3, 0.46 * row[2] * invW);
      ctx.drawImage(treeStamp, u - r, v - r, 2 * r, 2 * r);
    }
    for (let s = 0; s < sectors.length; s++) {
      const sector = sectors[s];
      const m = sector.instanceMatrix.array;
      const len = sector.count * 16;
      for (let i = 0; i < len; i += 16) {
        const u = (m[i + 12] - bx) * invW;
        const v = (-m[i + 14] - by) * invH;
        const r = Math.max(1.5, 5 * Math.hypot(m[i], m[i + 2]) * invW);
        ctx.drawImage(treeStamp, u - r, v - r, 2 * r, 2 * r);
      }
    }
    ctx.restore();
    mask.needsUpdate = true;
  }
  return {
    foliage,
    surroundings: { mask, bounds, contact, lobby, study },
    setRoadLights(lamps: Points) {
      if (!lampMap.value && lamps.visible) {
        const pools = roadIllumination(lamps);
        if (pools) {
          lampMap.value = pools.texture;
          lampExtent.value.copy(pools.extent);
        }
      }
      lampPower.value = lamps.visible && lampMap.value ? 1.35 : 0;
    },
    setLayers(buildingsOn: boolean, treesOn: boolean) {
      contact.value.set(buildingsOn ? 0.56 : 0, treesOn ? 0.51 : 0);
    },
    setStreetTrees(rows: number[][]) {
      avenueTrees = rows;
      shadeTrees();
    },
    setTrees(meshes: InstancedMesh[]) {
      sectors = meshes;
      shadeTrees();
    },
    setBoundary(data: CampusBoundary) {
      const points = data.rings.flat();
      const xs = points.map((p) => p[0]),
        ys = points.map((p) => p[1]);
      const x0 = Math.min(...xs, -1220) - 24,
        y0 = Math.min(...ys, -1608) - 24;
      bounds.set(
        x0,
        y0,
        Math.max(...xs, 1220) - x0 + 24,
        Math.max(...ys, 1608) - y0 + 24,
      );
      ctx.fillStyle = 'black';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = 'red';
      ctx.beginPath();
      for (const ring of data.rings) {
        ring.forEach(([x, y], i) => {
          const u = ((x - bounds.x) / bounds.z) * canvas.width;
          const v = ((y - bounds.y) / bounds.w) * canvas.height;
          if (i === 0) ctx.moveTo(u, v);
          else ctx.lineTo(u, v);
        });
        ctx.closePath();
      }
      ctx.fill('evenodd');
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.beginPath();
      for (const b of buildings) {
        if (!b.insideCampus) continue;
        for (const polygon of b.polygons)
          for (const ring of polygon) {
            ring.forEach(([x, y], i) => {
              const [u, v] = point(x, y);
              if (i) ctx.lineTo(u, v);
              else ctx.moveTo(u, v);
            });
            ctx.closePath();
          }
      }
      ctx.lineJoin = 'round';
      for (const [width, color] of [
        [5, '#001d00'],
        [2.5, '#003900'],
        [1, '#006500'],
      ] as const) {
        ctx.lineWidth = width;
        ctx.strokeStyle = color;
        ctx.stroke();
      }
      ctx.restore();
      baked = true;
      shadeTrees();
    },
    apply(material: MeshStandardMaterial) {
      if (
        /^(?:leaf[23]?|campusHedge)(?:\.\d+)?$/.test(material.name) &&
        !applied.has(material)
      ) {
        applied.add(material);
        styleCanopy(
          material,
          foliage,
          true,
          material.name.startsWith('campusHedge'),
        );
        return;
      }

      if (!lampReceivers.has(material.name) || applied.has(material)) return;
      applied.add(material);
      const previousKey = material.customProgramCacheKey();
      const outsideMix = ['grass', 'road', 'asphalt'].includes(material.name)
        ? 0.39
        : 0;
      const isHuiColumn = material.name === 'huiColumn';
      const turfMode =
        material.name === 'grass'
          ? 'grass'
          : material.name === 'green'
            ? 'green'
            : '';
      const washIndex = entranceWashProfileIndex(material.name);
      const finish = material.onBeforeCompile.bind(material);
      material.onBeforeCompile = (shader, renderer) => {
        shader.uniforms.contactStrength = contact;
        shader.uniforms.lampMap = lampMap;
        shader.uniforms.lampExtent = lampExtent;
        shader.uniforms.lampPower = lampPower;
        shader.uniforms.contextMask = { value: mask };
        shader.uniforms.contextBounds = { value: bounds };
        shader.uniforms.uOutsideMix = { value: outsideMix };
        shader.uniforms.contextTint = {
          value: new Color(material.name === 'grass' ? '#b9c0ab' : '#a3aaa3'),
        };
        shader.vertexShader =
          'varying vec2 campusPosition;\n' + shader.vertexShader;
        shader.vertexShader = shader.vertexShader.replace(
          '#include <worldpos_vertex>',
          `#include <worldpos_vertex>
          vec4 worldSurface = vec4(transformed,1.);
          #ifdef USE_BATCHING
            worldSurface=batchingMatrix*worldSurface;
          #endif
          campusPosition = (modelMatrix * worldSurface).xz * vec2(1.,-1.);`,
        );
        shader.fragmentShader =
          `uniform vec2 contactStrength;
           uniform sampler2D contextMask, lampMap;
           uniform vec4 contextBounds, lampExtent;
           uniform float lampPower, uOutsideMix;
           uniform vec3 contextTint;
           varying vec2 campusPosition;
          ` + shader.fragmentShader;
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <map_fragment>',
          `#include <map_fragment>
          vec2 campusUV = (campusPosition - contextBounds.xy) / contextBounds.zw;
          vec3 contextSample = texture2D(contextMask, campusUV).rgb;
          float campusInside = contextSample.r;
          ${isHuiColumn ? 'diffuseColor.rgb *= vec3(1.58,1.36,1.16);' : ''}
          diffuseColor.rgb *= 1. - mix(.72,1.,campusInside) * min(.65,dot(contactStrength,contextSample.gb));
          diffuseColor.rgb = mix(diffuseColor.rgb, contextTint, (1.0 - campusInside) * uOutsideMix);
        `,
        );
        shader.fragmentShader = shader.fragmentShader.replace(
          '#include <emissivemap_fragment>',
          `#include <emissivemap_fragment>
           if (lampPower > 0.) {
             vec2 lampUV = (campusPosition*vec2(1.,-1.)-lampExtent.xy)/lampExtent.zw;
             float lightPool=texture2D(lampMap,lampUV).r;
             vec2 gate=abs(campusPosition-vec2(-373.291,-1246.02));
             float beam=1.-smoothstep(1.,14.,gate.y);
             lightPool=max(lightPool,beam*beam*(1.-smoothstep(16.,24.,gate.x))*.51);
             vec3 poolAlbedo=min(vec3(.34),diffuseColor.rgb*1.1+vec3(.048));
             float plaza=1.-smoothstep(10.9,16.7,length(campusPosition-vec2(193.17,-345.738)));
             vec3 lampTint=mix(vec3(1.,.59,.27),vec3(.63,.84,1.),plaza);
             ${entranceWash(material.name)}
             totalEmissiveRadiance += poolAlbedo * lampTint * lightPool * lampPower;
           }`,
        );
        if (material.name === 'grass' || material.name === 'green') {
          shader.uniforms.turf = { value: foliage };
          shader.fragmentShader =
            'uniform sampler2D turf;\n' +
            shader.fragmentShader.replace(
              '#include <color_fragment>',
              `#include <color_fragment>
             float lawn=texture2D(turf, campusPosition*.00067).g;
             float grassPatch=texture2D(turf, campusPosition*.0048).b;
             float grain=texture2D(turf, campusPosition*.042).g;
             vec3 field = mix(vec3(.55,.77,.88),vec3(.95,1.06,.84),lawn);
             field *= 1.+.27*(grassPatch-.5)+.34*(grain-.5);
             float margin=texture2D(turf,campusPosition*.000149).g;
             vec3 verge=mix(vec3(.58,.68,.59),vec3(.92,.99,.94),margin);
             diffuseColor.rgb *= mix(verge*field,field,campusInside);
             ${
               material.name === 'green'
                 ? `
             // Huixue Hall's open lawn is a lighter green than the shaded
             // verge. Keep the same local bounds and tones in campus_look.py.
             vec2 south = campusPosition - vec2(-86.46,-515.2);
             south += .00493 * vec2(south.y,-south.x);
             vec2 edge = vec2(47.62,66.49) - abs(south);
             float turfMix = smoothstep(0.,6.2,min(edge.x,edge.y));
             float sunlit = smoothstep(.17,.84,.55*lawn+.33*grassPatch+.12*grain);
             vec3 grassTone = mix(vec3(1.28,1.02,.78),vec3(1.94,1.125,.61),sunlit);
             diffuseColor.rgb *= mix(vec3(1.),grassTone,turfMix);`
                 : ''
             }`,
            );
        }
        // The tile glaze acts on the map first. The room and tree masks then
        // darken it without changing the authored UV scale.
        finish(shader, renderer);
      };
      const contextKey =
        `${previousKey ? previousKey + '+' : ''}campus-context-v2` +
        `${isHuiColumn ? '+hui' : ''}` +
        `${turfMode ? '+' + turfMode : ''}` +
        `${washIndex >= 0 ? '+wash' + washIndex : ''}`;
      material.customProgramCacheKey = () => contextKey;
      material.needsUpdate = true;
      applyRoadSurface(material);
      finishLanding(material, lobby);
    },
    dispose: () => {
      mask.dispose();
      lampMap.value?.dispose();
      study.dispose();
      foliage.dispose();
    },
  };
}
