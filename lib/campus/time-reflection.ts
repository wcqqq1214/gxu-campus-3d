import type { MeshStandardMaterial } from 'three';
import { reflectionAtlas } from './reflection-atlas.ts';
import type { Preset } from './types.ts';

// One vertical strip per time of day. Baked with render_time_plaza.py
// from the campus itself. A reflection probe replaces six live camera
// passes and is shared by the near and far sculpture.
export function plazaReflection(redraw: () => void) {
  const row = { value: 0.625 };
  const atlas = reflectionAtlas(
    new URL('./assets/time-plaza.webp', import.meta.url),
    'GXU Time Plaza',
    redraw,
  );
  return {
    ready: atlas.settled,
    setPreset(p: Preset) {
      row.value = { morning: 0.875, day: 0.625, evening: 0.375, night: 0.125 }[
        p
      ];
    },
    finish(material: MeshStandardMaterial) {
      atlas.setActive(true);
      const before = material.onBeforeCompile.bind(material);
      const key = material.customProgramCacheKey();
      material.onBeforeCompile = (shader, renderer) => {
        before(shader, renderer);
        shader.uniforms.plazaAtlas = atlas.image;
        shader.uniforms.plazaRow = row;
        shader.uniforms.plazaReady = atlas.ready;
        shader.fragmentShader =
          irradiance +
          shader.fragmentShader.replace(
            '#include <lights_fragment_end>',
            '#include <lights_fragment_end>\n' + reflection,
          );
      };
      material.customProgramCacheKey = () => key + '+plaza-horizon-v2';
      material.needsUpdate = true;
    },
    dispose: atlas.dispose,
  };
}

const irradiance = `
  uniform sampler2D plazaAtlas;
  uniform float plazaRow,plazaReady;
  // The atlas was taken with the sculpture removed. Intersect reflected
  // rays with the feet and shoulder instead of showing lawn through steel.
  // Coordinates are east, up and south in the sculpture's own frame.
  vec3 sculptureFrame(vec3 p) {
    return vec3(.979575*p.x+.201078*p.z,p.y,-.201078*p.x+.979575*p.z);
  }
  float maskedSky(vec3 p,vec3 r,vec3 center,vec3 size) {
    vec3 v=(center-p)/size, d=normalize(r/size);
    float t=dot(v,d);
    vec3 side=v-t*d;
    return smoothstep(.08,.48,t)*(1.-smoothstep(.42,1.35,dot(side,side)));
  }
  float steelOcclusion(vec3 p,vec3 r) {
    vec3 shaft=vec3(1.32,6.76,1.16);
    float left=maskedSky(p,r,vec3(-3.11,4.95,1.44),shaft);
    float right=maskedSky(p,r,vec3(3.31,4.71,1.48),shaft);
    float back=maskedSky(p,r,vec3(.13,4.82,-2.2),vec3(1.26,6.58,1.19));
    float arch=maskedSky(p,r,vec3(.1,9.94,-.06),vec3(4.3,1.4,3.1));
    return max(max(left,right),max(back,arch));
  }
  vec3 silverBeam(vec3 local, vec3 n, vec3 ray, vec3 lamp, vec3 tint) {
    vec3 v = lamp-local;
    float d2 = dot(v,v);
    vec3 l = v*inversesqrt(max(d2,.001));
    float axial = dot(normalize(lamp-vec3(0.,6.892,0.)),l);
    float cone = smoothstep(.1,.913,axial);
    float skirt = .34+.66*cone;
    float rim = max(0.,dot(n,l));
    float halfCone = max(0.,dot(l,ray));
    float specular = smoothstep(.78,.99,halfCone)+1.4*pow(halfCone,78.);
    return tint*skirt*(rim*(.056+.23*rim)+.87*specular)/(1.+.0045*d2);
  }
`;
// Project downward rays onto the ground before converting to angles.
// The camera is six metres above the island. This keeps the stone ring
// under the feet and the more distant building reflections at the horizon.
const reflection = `
  vec3 silverNormal = inverseTransformDirection(normal, viewMatrix);
  vec3 silverRay = inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);
  vec3 gateWorld = cameraPosition - (vec4(vViewPosition,0.)*viewMatrix).xyz;
  vec3 local=gateWorld-vec3(193.16995,2.486,345.73766);
  float t=min(42.,max(.03,local.y)/max(.0001,-silverRay.y));
  vec3 atProbe=normalize(local-vec3(0.,5.994,0.)+silverRay*t);
  vec2 uvProbe=vec2(.5+atan(atProbe.x,-atProbe.z)*.15915494,
                    plazaRow+clamp(asin(clamp(atProbe.y,-1.,1.))*.07957747,-.112,.112));
  float distanceToGate=length(vViewPosition);
  float mip=clamp(.47+log2(max(1.,distanceToGate/40.)),.47,3.6);
  vec3 panorama=textureLod(plazaAtlas,uvProbe,mip).rgb;
  vec3 reflectionColor=pow(panorama,vec3(1.14))*vec3(1.22,1.20,1.18);
  float silverLuma=dot(reflectionColor,vec3(.2126,.7152,.0722));
  reflectionColor=mix(reflectionColor,vec3(silverLuma),.29);
  vec3 steelPoint=sculptureFrame(local);
  float mask=steelOcclusion(steelPoint,sculptureFrame(silverRay));
  // The small unobstructed patch of sky beneath the arch contributes
  // much less fill than it does on the convex outer shoulders.
  float inside=smoothstep(2.,5.,local.y)*(1.-smoothstep(8.9,10.55,local.y))
             *(1.-smoothstep(1.8,3.47,length(steelPoint.xz)));
  float vault=inside*smoothstep(.18,.78,-silverNormal.y);
  float openness=(1.-.82*mask)*(1.-.51*inside-.25*vault);
  float below=1.-smoothstep(-.43,.08,silverRay.y);
  reflectionColor=pow(reflectionColor,vec3(1.14))*(1.-.33*below)*openness;
  reflectionColor*=mix(vec3(1.),vec3(.77,.82,.85),inside);
  if (plazaRow<.2) {
    vec3 sky=vec3(.048,.092,.154)*(.44+.56*max(0.,silverRay.y));
    sky+=vec3(.021,.039,.059)*smoothstep(8.8,12.78,local.y);
    vec3 reflectedLawn=vec3(.019,.042,.065);
    reflectionColor += mix(reflectedLawn,sky,smoothstep(-.18,.22,silverRay.y));
    reflectionColor += silverBeam(local,silverNormal,silverRay,vec3(7.876,.216,-2.620),vec3(.81,.73,.964));
    reflectionColor += silverBeam(local,silverNormal,silverRay,vec3(-6.207,.216,-5.511),vec3(.615,.911,1.));
    reflectionColor += silverBeam(local,silverNormal,silverRay,vec3(-1.669,.216,8.130),vec3(.804,.885,1.));
  }
  float weight=plazaReady*(1.-smoothstep(160.,512.,distanceToGate));
  reflectedLight.indirectSpecular *= mix(1.,.135*openness,weight);
  reflectedLight.directSpecular *= mix(1.,1.-.87*mask,weight);
  totalEmissiveRadiance=mix(totalEmissiveRadiance,reflectionColor,weight);
`;
