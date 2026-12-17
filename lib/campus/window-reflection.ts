import type { studyWindows } from './study-windows.ts';
import type { Texture, Vector2, Vector4 } from 'three';

/** The density-aware ground shading map, shared by all window materials. */
export type WindowSurroundings = {
  mask: Texture;
  study?: ReturnType<typeof studyWindows>;
  lobby?: { axis: number[]; origin: number[]; grain: Texture };
  bounds: Vector4;
  contact: { value: Vector2 };
};

// Taps along the reflected ray continue across panes. Heights only
// approximate coverage. No second scene, cube camera or texture allocation.
export const neighbourhood = `
  uniform sampler2D paneSky, paneCover;
  uniform vec4 paneBounds;
  uniform vec2 paneLayers;
  vec2 facadeCover(vec3 p) {
    vec2 uv = (p.xz * vec2(1.,-1.) - paneBounds.xy) / paneBounds.zw;
    vec2 silhouettes = texture2D(paneCover,uv).gb;
    vec2 upper = 1. - smoothstep(vec2(15.,9.),vec2(23.,15.),vec2(p.y));
    vec2 lower = smoothstep(vec2(.5,4.),vec2(3.,8.),vec2(p.y));
    return silhouettes * upper * lower;
  }
`;

export const reflectedSurroundings = (court = '') => `
  vec3 eyeRay = normalize(vViewPosition);
  vec3 reflectedRay = inverseTransformDirection(reflect(-eyeRay,normal),viewMatrix);
  float skyFacing = reflectedRay.y;
  float glazing = (1.-smoothstep(.32,.67,roughnessFactor))*(1.-uNightWindows);
  float sharpGlaze = glazing * (1.-visiblePane*max(frame,.68*blind))
                    * (1.-smoothstep(86.,210.,length(vViewPosition)));
  reflectedLight.directDiffuse *= mix(vec3(1.),vec3(.62,.69,.8),glazing);
  reflectedLight.indirectSpecular *= 1. + glazing * (.45+1.47*smoothstep(-.18,.3,skyFacing));
  if (sharpGlaze > .001) {
    vec3 glassWorld = cameraPosition - (vec4(vViewPosition,0.)*viewMatrix).xyz;
    vec2 occlusion = max(facadeCover(glassWorld+reflectedRay*7.),facadeCover(glassWorld+reflectedRay*12.));
    occlusion = max(occlusion,facadeCover(glassWorld+reflectedRay*18.));
    occlusion = max(occlusion,facadeCover(glassWorld+reflectedRay*25.));
    occlusion = max(occlusion,facadeCover(glassWorld+reflectedRay*34.));
    vec2 shadowLine = smoothstep(vec2(.014),vec2(.364,.286),occlusion*paneLayers);
    vec3 clouds = texture2D(paneSky,equirectUv(reflectedRay)).rgb;
    float slope = smoothstep(-.20,.15,skyFacing);
    float rim = pow(1.-clamp(dot(eyeRay,normal),0.,1.),3.);
    vec3 reflectedSite = mix(vec3(.15,.163,.142),clouds,slope);
    reflectedSite = mix(reflectedSite,vec3(.14,.158,.177),.87*shadowLine.x);
    reflectedSite = mix(reflectedSite,vec3(.052,.104,.085),.92*shadowLine.y);
    float shade = max(shadowLine.x,shadowLine.y);
    reflectedLight.indirectSpecular *= 1. - sharpGlaze * (.21+.65*shade);
    reflectedLight.indirectDiffuse *= 1. - sharpGlaze * (.14+.26*shade);
    reflectedLight.indirectSpecular += reflectedSite * vec3(.8,.93,1.) * (.086+.18*rim)*sharpGlaze;
    ${court}
  }
`;
