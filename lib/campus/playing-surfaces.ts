import { Color, type MeshStandardMaterial } from 'three';

// The west stand aerial has a near-uniform playing surface. The east courts
// aerial shows high contrast bands. Keep the existing survey frame and lines.
export const fieldPalette = {
  'sports-west-track': {
    fieldGreen: '#63933d',
    fieldStripe: '#679940',
    track: '#b24e3d',
    trackAlt: '#b65340',
    trackApron: '#a84c3e',
  },
  'sports-east-track': {
    fieldGreen: '#476e3e',
    fieldStripe: '#8eae4f',
    track: '#b7614c',
    trackAlt: '#bc6650',
    trackApron: '#ac5949',
  },
  'north-campus-sports': {
    pitch: '#bddab8',
    track: '#ad5747',
    trackApron: '#865847',
  },
};
const finishes = new Map(
  Object.entries(fieldPalette).map(([site, palette]) => [
    site,
    new Map(
      Object.entries(palette).map(([name, tint]) => [name, new Color(tint)]),
    ),
  ]),
);

export function playingColor(site: string, material: MeshStandardMaterial) {
  return finishes.get(site)?.get(material.name) ?? material.color;
}

/** The coloured sports surfaces are already batched, so one varying is
 * sufficient for the short grass tufts, rubber speckle and court wear.
 * Fade grains below a pixel, keeping painted lines in the separate pass. */
export function finishPlayingSurface(material: MeshStandardMaterial) {
  material.onBeforeCompile = (shader) => {
    shader.vertexShader =
      'varying vec2 sportPosition;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nsportPosition = (modelMatrix * vec4(transformed,1.)).xz;',
      );
    shader.fragmentShader =
      `
    varying vec2 sportPosition;
    float trackGrain(vec2 p){
      vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
      q+=dot(q,q.yzx+33.33);
      return fract((q.x+q.y)*q.z);
    }
    float trackPatch(vec2 p){
      vec2 a=floor(p),t=fract(p);t=t*t*(3.-2.*t);
      return mix(mix(trackGrain(a),trackGrain(a+vec2(1,0)),t.x),mix(trackGrain(a+vec2(0,1)),trackGrain(a+vec2(1)),t.x),t.y);
    }
    ` +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        `#include <color_fragment>
      float turf=step(diffuseColor.r*1.22,diffuseColor.g);
      vec2 pp=sportPosition*mix(vec2(37.),vec2(43.,17.),turf);
      vec2 screen=fwidth(pp);
      float residue=trackPatch(sportPosition*.54)-.5;
      float grain=trackGrain(floor(pp))-.5;
      float weight=1.-smoothstep(.44,1.94,max(screen.x,screen.y));
      diffuseColor.rgb*=1.+residue*mix(.108,.15,turf)+weight*grain*mix(.21,.36,turf);
    `,
      );
  };
  material.customProgramCacheKey = () => 'gxu-running-surface-v1';
}
