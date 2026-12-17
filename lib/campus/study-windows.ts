import { DataTexture, LinearFilter, LinearMipmapLinearFilter } from 'three';
import {
  entranceProfiles,
  studyAtlas,
  studyFronts,
  studyShades,
} from './study-rooms.ts';

// Reuse one GPU sampler across all elevations and lighting presets.
// Night radiance uses square-root encoding to preserve shadow hues.
export function studyWindows() {
  const sampler = { value: null as DataTexture | null };
  const maps = new Map<boolean, DataTexture>();
  return {
    sampler,
    prepare(night: boolean) {
      let map = maps.get(night);
      if (!map) {
        const { width, height, pixels } = night ? studyAtlas() : studyShades();
        map = new DataTexture(pixels, width, height);
        map.name = night ? 'GXU reading rooms' : 'GXU study window shades';
        map.minFilter = LinearMipmapLinearFilter;
        map.magFilter = LinearFilter;
        map.generateMipmaps = true;
        map.needsUpdate = true;
        maps.set(night, map);
      }
      sampler.value = map;
    },
    dispose() {
      for (const texture of maps.values()) texture.dispose();
      maps.clear();
      sampler.value = null;
    },
  };
}

const decimal = (v: number) => v.toFixed(8);
function projection({ origin, axis, strips }: (typeof studyFronts)[number]) {
  const [east, north, z] = origin.map(decimal);
  const [c, s] = axis.map(decimal);
  return `
 {
   vec3 plane=enu-vec3(${east},${north},${z});
   if(abs(plane.x)<69.&&abs(plane.y)<62.){
     vec2 local=mat2(${c},-${s},${s},${c})*plane.xy;
     ${strips
       .map((row) => {
         const [lo, hi, half, low, high, offset] = row.map(decimal);
         return `
       if(local.y>${lo}&&local.y<${hi}&&abs(local.x)<${half}&&plane.z>${low}&&plane.z<${high}){
         vec2 point = vec2(64.+local.x, ${offset}+plane.z);
         return point/vec2(128.,144.);
       }`;
       })
       .join('')}
   }
 }
 `;
}

// Use a geometric level-of-detail estimate inside non-uniform branches.
// Computing derivatives before branching also keeps edge pixels stable.
export const studyFragment = `
  uniform sampler2D studyRooms;
  vec2 studyProjection(vec3 enu) {
    ${studyFronts.map(projection).join('')}
    return vec2(-1.);
  }
`;

export const studyColour = `
  vec3 sitePoint=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
  vec3 enu=sitePoint.xzy*vec3(1.,-1.,1.);
  float studyArea=max(length(dFdx(enu)),length(dFdy(enu)));
  vec2 studyUV=studyProjection(enu);
  vec3 studySample=vec3(0.);
  if(studyUV.x>0.){
    float texels=4.+4.*uNightWindows;
    float mip=clamp(log2(max(1.,studyArea*texels)),0.,5.);
    studySample=textureLod(studyRooms,studyUV,mip).rgb;
    if(uNightWindows<.5)diffuseColor.rgb*=studySample*2.5;
  }
`;

export function entranceWashProfileIndex(name: string) {
  return entranceProfiles.findIndex((p) => p.materials.includes(name));
}

// Restrict the reflected glow to the lower storeys. Without a height
// term a spot on the pavement washes all the way up both library towers.
export function entranceWash(name: string) {
  const profile = entranceProfiles.find((p) => p.materials.includes(name));
  if (!profile) return '';
  const { datum, stops, tint, beams } = profile;
  const wash = beams
    ? `
    vec3 p=vec3(campusPosition, pierHeight+${decimal(datum)});
    vec3 zoom=vec3(${beams.scale.map(decimal).join(',')});
    float nearest=min(${beams.centres.map((v) => `length((p-vec3(${v.map(decimal).join(',')}))*zoom)`).join(',')});
    reflected+=${decimal(beams.strength)}*(1.-smoothstep(.16,1.,nearest));
  `
    : '';
  return `
    float pierHeight = cameraPosition.y - (vec4(vViewPosition,0.)*viewMatrix).y - ${decimal(datum)};
    float reflected = ${decimal(stops[0][1])};
    ${stops
      .slice(1)
      .map(([y, power], i) => {
        const [previous, gain] = stops[i];
        if (power === gain) return '';
        return `reflected += ${decimal(power - gain)} * smoothstep(${decimal(previous)}, ${decimal(y)}, pierHeight);`;
      })
      .join('\n')}
    ${wash}
    lampTint = vec3(${tint.map(decimal).join(',')}) * max(0.,reflected);
  `;
}

export const studyEmission = `
  if (uNightWindows>.5 && studyUV.x>0.) {
    totalEmissiveRadiance=1.4*studySample*studySample*min(1.,roomLight*1.68);
  }
`;
