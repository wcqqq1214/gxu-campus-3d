import { reflectionAtlas } from './reflection-atlas.ts';
import locations from '../../data/campus-reflections.json' with { type: 'json' };

const subjects = [
  'stadium',
  'teaching-six',
  'library',
  'student-center',
  'huixue',
  'huicui',
];
const rows = Object.keys(locations);
type Row = keyof typeof locations;

// The half-height crop spans ±45 degrees. Texture coordinates run from
// bottom to top, while the Cycles renders are stacked in catalogue order.
function sample(row: Row, side: string, tint: string) {
  const [east, north, z] = locations[row];
  const position = [east, z, -north].map((n) => n.toFixed(3)).join(',');
  const v = 1 - (rows.indexOf(row) + 0.5) / rows.length;
  return `reflectCourt(glassWorld,reflectedRay,vec3(${position}),${v},${side},${tint},rim,sharpGlaze,reflectedLight.indirectSpecular);`;
}

const front = 'vec3(0.,0.,1.)';
const back = 'vec3(0.,0.,-1.)';
const neutral = 'vec3(.169,.204,.241)';
const clear = 'vec3(.235,.284,.311)';
// Both scene batchers name their combined material "glass". Bound the
// reflection by world-space facade extents in both rendering paths.
const code = `
  if(courtReady>0.){
    vec2 q=glassWorld.xz;
    if(abs(q.x+85.46)<27.4 && abs(q.y-394.2)<.62 && glassWorld.y>6.8){
      ${sample('stadium', front, 'vec3(.14,.404,.525)')}
      float overhead=smoothstep(-.08,.35,skyFacing);
      vec3 azure=mix(vec3(.004,.036,.055),vec3(.012,.114,.155),overhead);
      reflectedLight.indirectSpecular+=azure*sharpGlaze;
    } else if(abs(q.x-264.)<62. && q.y>164. && q.y<177.){
      ${sample('six', front, neutral)}
    } else if(abs(q.x+85.)<44. && q.y>603. && q.y<615.){
      ${sample('hotel', back, neutral)}
    } else if(abs(q.x-205.)<66. && q.y>443. && q.y<464.){
      ${sample('libraryNorth', back, clear)}
    } else if(abs(q.x-205.)<66. && q.y>516. && q.y<531.){
      ${sample('librarySouth', front, neutral)}
    } else if(q.x>248. && q.x<326. && q.y< -5. && q.y> -76.){
      if(q.x<271. && q.y< -17.){
        ${sample('lake', 'vec3(-.81,0.,.586)', clear)}
      } else if(q.y> -33.){
        ${sample('activity', front, clear)}
      }
    } else if(q.x< -180. && q.x> -189. && abs(q.y-510.)<17.){
      ${sample('hall', 'vec3(1.,0.,0.)', 'vec3(.178,.199,.227)')}
    }
  }
`;

const functions = `
  uniform sampler2D courtStrip;
  uniform float courtReady;
  void reflectCourt(vec3 p,vec3 ray,vec3 origin,float row,vec3 face,vec3 tint,float rim,float glaze,inout vec3 specular){
    // Reproject onto the courtyard ground or its distant skyline. Reject
    // rays which would cross back into the building or a neighbouring row.
    float reach=clamp((p.y-2.)/max(.001,-ray.y),9.,56.);
    vec3 d=normalize(p-origin+ray*reach);
    float horizon=1.-smoothstep(.46,.689,abs(d.y));
    float facing=smoothstep(.14,.51,dot(d,face));
    float amount=glaze*courtReady*horizon*facing;
    if(amount>.001){
      vec2 uv=vec2(.5+atan(d.x,-d.z)*.159154943,row+asin(clamp(d.y,-.702,.702))*(.63661977/${rows.length}.0));
      vec3 skyLine=textureLod(courtStrip,uv,.68+smoothstep(58.,161.,length(p-cameraPosition))).rgb;
      specular=mix(specular,specular*.76+skyLine*tint*(1.+1.6*rim),amount);
    }
  }`;

// One texture shared by all near/far window programs. The distant overview,
// hidden layers and the lightweight quality setting need no additional fetch.
export function courtReflections(redraw: () => void) {
  const atlas = reflectionAtlas(
    new URL('./assets/campus-glass.webp', import.meta.url),
    'GXU entrance horizons',
    redraw,
  );
  return {
    setActive(
      daylight: boolean,
      details: ReadonlyMap<string, { visible: boolean }>,
    ) {
      atlas.setActive(
        daylight &&
          subjects.some((id) => details.get('landmark-' + id)?.visible),
      );
    },
    ready: atlas.settled,
    program: {
      functions,
      code,
      uniforms: { courtStrip: atlas.image, courtReady: atlas.ready },
    },
    dispose: atlas.dispose,
  };
}
