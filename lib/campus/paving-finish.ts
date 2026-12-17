import type { MeshStandardMaterial } from 'three';
import { finishHall, hallReflection } from './laboratory-stone.ts';

// Dimensions in metres, also read by the Blender side of the project.
// The red sidewalk strips already have UVs in 0.8 metre units.
export const pavingCourses = {
  yucaiSidewalkAggregate: { size: [0.236, 0.118], joint: 0.0037, bond: 0.5 },
  laboratory_granite: {
    size: [0.935, 0.935],
    joint: 0.0043,
    bond: 0,
    axis: { x: -377.64571, north: -907.614224, slope: 0 },
  },
  // Stone bands are modelled. Carry the joints across the two walks
  // in the same 11.73 degree plan as blender/time_plaza.py.
  timePlazaGranite: {
    size: [0.62, 0.464],
    joint: 0.0043,
    bond: 0,
    axis: { x: 191.97887, north: -390.886672, slope: -0.207636158 },
  },
  labCourtGranite: {
    size: [0.624, 0.312],
    joint: 0.0045,
    bond: 0.5,
    axis: { x: -377.64571, north: -857.416, slope: 0 },
  },
  // North portico, aligned with the library rather than the road grid.
  // Each tread is one slab deep. World X and north are the flight toes.
  libraryTread: {
    size: [1.22, 0.35],
    joint: 0.004,
    bond: 0,
    axis: { x: 199.123121, north: -447.482478, slope: -0.205542246 },
  },
  libraryLanding: {
    size: [1.04, 0.35],
    joint: 0.0035,
    bond: 0,
    axis: { x: 200.164014, north: -452.546611, slope: -0.205542246 },
  },
  libraryApproach: {
    size: [0.606, 0.606],
    joint: 0.004,
    bond: 0,
    axis: { x: 199.123121, north: -447.482478, slope: -0.205542246 },
  },
  // Rongjiang Road. Square blocks west of the drain. Wider poured
  // panels run right up to the classroom forecourts across the road.
  rongjiangFlags: {
    size: [0.478, 0.478],
    joint: 0.0054,
    bond: 0,
    axis: { x: -139.48865, north: -512, slope: -0.020518 },
  },
  rongjiangApron: {
    size: [3.1, 4.36],
    joint: 0.008,
    bond: 0,
    axis: { x: -139.48865, north: -512, slope: -0.020518 },
  },
  // Service courts share the library's plan. Keep the joints running
  // through the sweep of the drives and up to the stone landing.
  libraryBocuiBrick: {
    size: [0.235, 0.1175],
    joint: 0.0038,
    bond: 0.5,
    axis: { x: 190.4, north: -555.6, slope: -0.20274 },
  },
  libraryBroomFinish: {
    size: [3.494, 4.957],
    joint: 0.009,
    bond: 0,
    axis: { x: 208.0030977, north: -487.9533736, slope: -0.205542246 },
  },
  librarySideSlabs: {
    size: [0.312, 0.611],
    joint: 0.0054,
    bond: 0.5,
    axis: { x: 208.0030977, north: -487.9533736, slope: -0.205542246 },
  },
  libraryAshlar: {
    size: [1.17, 0.623],
    joint: 0.004,
    bond: 0,
    axis: { x: 207.46436, north: -488.064107, slope: -0.205542246 },
  },
};
export const lawnAxis = { x: -139.48865, north: -512, slope: -0.020518 };

const noise = `
  float blockShade(vec2 uv) {
    vec3 p = fract(uv.xyx * vec3(.1031,.1030,.0973));
    p += dot(p,p.yzx+33.33);
    return fract((p.x + p.y)*p.z);
  }
  float blockGrain(vec2 uv) {
    vec2 a=floor(uv), t=fract(uv);
    t=t*t*(3.-2.*t);
    return mix(mix(blockShade(a),blockShade(a+vec2(1.,0.)),t.x),
        mix(blockShade(a+vec2(0.,1.)),blockShade(a+1.),t.x),t.y);
  }
`;

// The footprint of a pixel controls both the visible joint width and
// contrast. In the overhead view the bricks merge into a quiet red walk.
export function finishPaving(material: MeshStandardMaterial) {
  const name = material.name;
  if (
    name !== 'yucaiSidewalkAggregate' &&
    name !== 'labCourtGranite' &&
    name !== 'timePlazaGranite' &&
    name !== 'libraryTread' &&
    name !== 'libraryLanding' &&
    name !== 'libraryApproach' &&
    name !== 'rongjiangFlags' &&
    name !== 'rongjiangApron' &&
    name !== 'libraryBocuiBrick' &&
    name !== 'libraryBroomFinish' &&
    name !== 'librarySideSlabs' &&
    name !== 'libraryAshlar' &&
    name !== 'laboratory_granite'
  )
    return false;
  const brick = name === 'yucaiSidewalkAggregate';
  if (brick && !material.map) return false;
  const hall = name === 'laboratory_granite';
  const library = name.startsWith('library') || name.startsWith('rongjiang');
  const plaza = name === 'timePlazaGranite';
  const project = hall || library || plaza;
  const course = pavingCourses[name];
  const { size, joint, bond } = course;
  const axis = 'axis' in course ? course.axis : lawnAxis;
  const worldVarying =
    'varying vec3 coursePosition;\n' +
    (project ? 'varying vec3 courseFace;\n' : '');
  const before = material.onBeforeCompile.bind(material);
  const key = material.customProgramCacheKey();
  const variant = brick
    ? 'brick'
    : hall
      ? 'hall'
      : name === 'libraryBroomFinish' || name === 'rongjiangApron'
        ? 'broom'
        : name === 'labCourtGranite' || library || plaza
          ? 'granite'
          : 'walk';
  const courseScale = library || plaza ? 1 / Math.hypot(1, axis.slope) : 1;
  material.onBeforeCompile = (shader, renderer) => {
    before(shader, renderer);
    shader.uniforms.courseSize = { value: size };
    shader.uniforms.courseJoint = { value: joint };
    shader.uniforms.courseBond = { value: bond };
    shader.uniforms.courseScale = { value: courseScale };
    if (!brick) {
      shader.uniforms.courseDatum = {
        value: [axis.x, axis.north, axis.slope],
      };
      shader.vertexShader =
        worldVarying +
        shader.vertexShader.replace(
          '#include <worldpos_vertex>',
          `#include <worldpos_vertex>
          vec4 lawnVertex=vec4(transformed,1.);
          #ifdef USE_BATCHING
            lawnVertex=batchingMatrix*lawnVertex;
          #endif
          coursePosition=(modelMatrix*lawnVertex).xzy*vec3(1.,-1.,1.);
          ${project ? 'courseFace=abs(inverseTransformDirection(normalize(transformedNormal),viewMatrix));' : ''}`,
        );
    }
    shader.fragmentShader =
      noise +
      (brick ? '' : 'uniform vec3 courseDatum;\n' + worldVarying) +
      'uniform vec2 courseSize; uniform float courseJoint; uniform float courseBond; uniform float courseScale;\n' +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        `#include <color_fragment>
        {
          ${
            brick
              ? 'vec2 p=vMapUv*.8;'
              : `
          vec2 local=coursePosition.xy-courseDatum.xy;
          vec2 p=mat2(1.,courseDatum.z,-courseDatum.z,1.)*local;`
          }
          ${
            project
              ? `
          p *= courseScale;
          if (courseFace.y < .5)
            p=vec2(courseFace.x>courseFace.z?p.y:p.x,coursePosition.z);
          `
              : ''
          }
          vec2 pixel=max(fwidth(p),vec2(.0003));
          float span=max(pixel.x,pixel.y);
          vec2 q=p/courseSize;
          q.x+=courseBond*mod(floor(q.y),2.);
          vec2 d=abs(fract(q+.5)-.5)*courseSize;
          vec2 mortar=1.-smoothstep(courseJoint-.62*pixel,courseJoint+.62*pixel,d);
          mortar*=min(vec2(1.),2.35*courseJoint/pixel);
          float groove=max(mortar.x,mortar.y);
          float panel=blockShade(floor(q))-.5;
          float variation=blockGrain(p*.333)-.5;
          float grain=(blockGrain(p*51.7)-.5)*(1.-smoothstep(.006,.042,span));
          ${
            brick
              ? `
            float closeUp=1.-smoothstep(.03,.103,span);
            vec3 stone=diffuseColor.rgb*vec3(.852,1.021,1.059)+vec3(.008,.012,.012);
            diffuseColor.rgb=stone*(.963+.18*variation+.23*grain+
              closeUp*(.274*panel-.474*groove));
          `
              : hall
                ? `
            // Riser edges follow the actual geometry. Carry the cross joints
            // over the nosings and keep separate treads out of the reflection.
            float noiseStone=blockGrain(p*vec2(3.1,3.7))-.5;
            diffuseColor.rgb *= vec3(1.315,1.269,1.179)*
              (.971+.181*variation+.297*grain+.143*noiseStone+
              (.147*panel-.551*groove)*(1.-smoothstep(.104,.47,span)));
            `
                : variant === 'broom'
                  ? `
            float drag=(blockGrain(p*vec2(47.,1.54))-.5)*(1.-smoothstep(.004,.04,span));
            float wear=blockGrain(p*vec2(.812,.563))-.5;
            diffuseColor.rgb*=.979+.197*variation+.204*grain+.193*drag+.127*wear+
              (.109*panel-.568*groove)*(1.-smoothstep(.103,.54,span));
          `
                  : variant === 'granite'
                    ? `
            float courses=1.-smoothstep(.085,.26,span);
            float mottling=blockGrain(p*vec2(5.1,7.7))-.5;
            diffuseColor.rgb *= .983+.153*variation+.183*grain+
              courses*(.224*panel-.564*groove+.113*mottling);
          `
                    : `
            float brush=(blockGrain(p*vec2(3.92,142.))-.5)*(1.-smoothstep(.005,.025,span));
            float edge=smoothstep(3.21,3.76,abs(p.x));
            diffuseColor.rgb*=.989+variation*.153+grain*.215+brush*.171-.147*edge+
              (.108*panel-.56*groove)*(1.-smoothstep(.122,.56,span));
          `
          }
        }`,
      );
    if (hall) {
      shader.fragmentShader =
        hallReflection +
        shader.fragmentShader.replace(
          '#include <lights_fragment_end>',
          '#include <lights_fragment_end>\n' + finishHall,
        );
    }
  };
  const pavingKey = `${key}-pavement-3-${variant}${project ? '-p' : ''}`;
  material.customProgramCacheKey = () => pavingKey;
  material.needsUpdate = true;
  return true;
}
