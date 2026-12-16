import type { MeshStandardMaterial } from 'three';

// Linear tint and coverage. Soften the deep printed joints without erasing
// the texture's scale, UV seams, per-building tint or lower-storey shading.
export const surfaceGlaze: Record<string, [number, number, number, number]> = {
  // The Arts portico, annex and curved stairs share cream ceramic stock
  // with the dining hall. Only the Arts pieces have the dusty rose wash.
  biIvoryTile: [0.693, 0.371, 0.364, 0.57],
  biRoseTile: [0.742, 0.363, 0.277, 0.63],
  dongPorcelain: [0.729, 0.708, 0.657, 0.74],
  sixthTilepale: [0.65, 0.631, 0.572, 0.39],
  stone: [0.545, 0.52, 0.473, 0.3],
  'teaching23Ceramic-ivory': [0.708, 0.579, 0.442, 0.245],
  'teaching23Ceramic-plinth': [0.249, 0.277, 0.275, 0.32],
  // The pale rose and ivory ceramic modules are shared by Teaching 1 and 11.
  classroomPinkCeramic: [0.742, 0.437, 0.358, 0.267],
  classroomIvoryCeramic: [0.753, 0.685, 0.519, 0.224],
  huixueBronze: [0.24, 0.101, 0.053, 0.4],
};

// Approximate modules in metres, shared with the editable Cycles materials.
// Keep named wall finishes distinct from mapped photographs, trim and glass.
export const tileSizes: Record<string, [number, number]> = {
  'Office brick': [0.244, 0.065],
  EastDorm_brick: [0.235, 0.076],
  WestDormExterior_clay: [0.222, 0.074],
  facultySalmonTile: [0.196, 0.072],
  libraryTile: [0.194, 0.098],
  sixthGranite: [1.19, 0.91],
  laboratory_shell: [0.98, 0.438],
  sixthLimestone: [1.33, 0.91],
  huiLimestone: [1.14, 0.82],
  trainingBlueTile: [0.125, 0.125],
  trainingBasalt: [0.476, 0.176],
  teachingFourCeramic: [0.098, 0.098],
  mathCentreClay: [0.194, 0.083],
  physicsWarmTile: [0.195, 0.096],
  GXUWestCourtyardTile: [0.195, 0.098],
};
export const stucco = new Set([
  'pink',
  'dormRose',
  'dormConcreteLight',
  'dormXingjianOffWhite',
  'dormPeijiaIvory',
  'WestDormExterior_cream',
  'Office ochre',
  'Office cream',
  'Office sand',
  'Office ivory',
  'EastDorm_cream',
  'EastDorm_render',
  'EastDorm_shellPink',
  'eastHighPlaster',
  'courtPlasterIvory',
  'peijiaShellPink',
  'southDorm_buff',
  'tenWall',
  'residenceWhite',
]);

// Dark, weathered waterproofing visible above the second and third
// teaching blocks. Both LODs keep their original outline geometry.
export const teachingRoof = [0.092, 0.094, 0.093] as const;

// Respect the original maps and local rotations. A procedural membrane on
// top gives flat roofs patch repairs, panel joints and subtle tonal changes.
const grain = `
float masonry(vec2 p) {
  vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
  q+=dot(q,q.yzx+33.33);
  return fract((q.x+q.y)*q.z);
}
float surfacePatch(vec2 p) {
  vec2 a=floor(p),t=fract(p);t=t*t*(3.-2.*t);
  return mix(mix(masonry(a),masonry(a+vec2(1.,0.)),t.x),mix(masonry(a+vec2(0.,1.)),masonry(a+vec2(1.)),t.x),t.y);
}
`;
const membrane = `
  vec2 uv=campusRoofUv;
  vec2 size=vec2(3.2,5.6);
  vec2 q=uv/size;
  vec2 dd=max(fwidth(uv),vec2(.001));
  vec2 line=abs(fract(q+.5)-.5)*size;
  vec2 seams=1.-smoothstep(.017-dd*.58,.017+dd*.58,line);
  float range=length(vViewPosition);
  float panel=(masonry(floor(q))-.5)*(1.-smoothstep(.28,1.86,max(dd.x,dd.y)));
  float wear=(surfacePatch(uv*.148)-.5)*.21+(surfacePatch(uv*.74)-.5)*.075;
  float seal=max(seams.x,seams.y)*(1.-smoothstep(.1,.8,max(dd.x,dd.y)));
  float repair=step(.948,masonry(floor(q)+vec2(2.,14.)))*(1.-smoothstep(115.,260.,range));
  float roof=clamp(.89+panel*.155+wear-.34*seal-.084*repair,.50,1.11);
  diffuseColor.rgb*=mix(vec3(1.),vec3(.956,.98,1.027)*roof,smoothstep(.69,.94,abs(campusFace.y)));
`;

const courses = `
  vec3 nw=abs(campusFace);
  vec2 uv=nw.y>max(nw.x,nw.z)?campusStone.xz:vec2(nw.x>nw.z?campusStone.z:campusStone.x,campusStone.y);
  vec2 dd=max(fwidth(uv),vec2(.001));
  vec2 size=vec2(1.55,.792);
  vec2 q=uv/size;
  vec2 seams=1.-smoothstep(.012-dd*.6,.012+dd*.6,abs(fract(q+.5)-.5)*size);
  float filterNear=1.-smoothstep(.045,.22,max(dd.x,dd.y));
  float course=(masonry(floor(q))-.5)*.059;
  float relief=max(seams.x,seams.y)*.24;
  float stipple=(surfacePatch(uv*24.)-.5)*.12;
  diffuseColor.rgb*=(.973+filterNear*(course+stipple-relief)+(surfacePatch(uv*.48)-.5)*.08);
`;

// Anchor joints in the same world coordinates on both sides of a streaming
// transition. Fade the bond before the projected rows become subpixel.
const plaster = `
  vec3 n=abs(campusFace);
  vec2 uv=vec2(n.x>n.z?-campusStone.z:campusStone.x,campusStone.y);
  vec2 dd=max(fwidth(uv),vec2(.0002));
  float pixel=max(dd.x,dd.y);
  float patina=(surfacePatch(uv*vec2(.49,.28))-.5)*.113
              +(surfacePatch(uv*vec2(2.1,.49))-.5)*.062;
  float grain=(surfacePatch(uv*31.)-.5)*.123*(1.-smoothstep(.008,.055,pixel));
  diffuseColor.rgb*=1.+(patina+grain)*(1.-n.y);
`;
const tiles = `
  vec2 q=uv/tileSize;
  q.x+=tileBond*.5*mod(floor(q.y),2.);
  float closeUp=(1.-smoothstep(.026,.109,pixel))*(1.-n.y);
  vec2 edge=abs(fract(q+.5)-.5)*tileSize;
  vec2 joint=1.-smoothstep(.0029-dd*.62,.0029+dd*.62,edge);
  float mortar=max(joint.x,joint.y);
  vec3 fired=diffuseColor.rgb*(1.+tileContrast*(masonry(floor(q))-.5));
  vec3 cement=mix(diffuseColor.rgb*.74,vec3(.55,.53,.46),.41);
  cement=mix(cement,diffuseColor.rgb*vec3(.62,.93,1.23),tileBond);
  diffuseColor.rgb=mix(diffuseColor.rgb, mix(fired,cement,mortar),closeUp);
`;
const sedum = `
  vec2 p=campusStone.xz;
  float pixel=max(length(fwidth(p)),.001);
  float mass=surfacePatch(p*.136)*.37+surfacePatch(p*.57)*.3;
  float fine=(surfacePatch(p*3.45)-.5)*.24*(1.-smoothstep(.14,.46,pixel));
  vec3 tint=mix(vec3(.64,.76,.75),vec3(1.28,1.1,.9),mass*1.47);
  diffuseColor.rgb*=tint*(.91+fine);
`;
// Grazing spill at the four south gate piers and a subdued central plaque.
// Multiplying the emission preserves the material's day/night toggle.
// Paired pools on the inner walls below the high laboratory bridge.
// Keep the upper classrooms and the exterior of the two wings dark.
const hallWash = `
  vec3 q=abs(campusStone-vec3(-377.64571,7.78,907.61422));
  q=(q-vec3(12.85,0.,0.))/vec3(4.3,10.7,23.6);
  float glow=clamp(1.-dot(q,q),0.,1.);
  totalEmissiveRadiance*=glow*glow;
`;
const gateWash = `
  vec2 plan=abs(campusStone.xz-vec2(-373.291,1246.02));
  vec3 face=abs(campusFace);
  float h=clamp(campusStone.y+2.64,0.,14.);
  float pierDist=min(abs(plan.x-10.52),abs(plan.x-20.21));
  float upward=1./(1.+pierDist*pierDist/(.68+.17*h)+.044*h*h);
  float signZone=1.-smoothstep(3.8,5.3,plan.x);
  float fascia=smoothstep(6.6,8.7,h)*(.3-.13*signZone);
  float spot=(.073+upward*1.44+fascia)*(.23+.93*face.z+.34*face.x);
  float bays=1.-smoothstep(2.5,5.,plan.y);
  totalEmissiveRadiance *= mix(.16,spot,bays);
`;
export function finishMasonry(
  material: MeshStandardMaterial,
  localRoof = false,
) {
  const name = material.name.replace(/\.\d+$/, '');
  if (Object.hasOwn(surfaceGlaze, name)) {
    const arts = name === 'biIvoryTile' || name === 'biRoseTile';
    material.onBeforeCompile = (shader) => {
      if (arts) {
        // Campus GLB positions are in metres, with south along +Z.
        shader.vertexShader =
          'varying float artsWall;\n' +
          shader.vertexShader.replace(
            '#include <begin_vertex>',
            '#include <begin_vertex>\nartsWall = 1.-step(64., distance(position.xz, vec2(382.,126.)));',
          );
        shader.fragmentShader =
          'varying float artsWall;\n' + shader.fragmentShader;
      }
      shader.uniforms.campusGlaze = { value: surfaceGlaze[name] };
      shader.fragmentShader =
        'uniform vec4 campusGlaze;\n' +
        shader.fragmentShader.replace(
          '#include <map_fragment>',
          `#include <map_fragment>\ndiffuseColor.rgb=mix(diffuseColor.rgb,campusGlaze.rgb,campusGlaze.a${arts ? ' * artsWall' : ''});`,
        );
    };
    material.customProgramCacheKey = () =>
      arts ? 'arts-glaze-1' : 'campus-glaze-1';
    return;
  }
  const roof = name === 'paleRoof' || name === 'teaching23Roof';
  if (name === 'teaching23Roof') material.color.setRGB(...teachingRoof);
  const laboratory = name === 'laboratory_shell';
  const gate =
    name === 'gateStone' || name === 'gateTrim' || name === 'gateRecess';
  const tile =
    !material.map && Object.hasOwn(tileSizes, name)
      ? tileSizes[name]
      : undefined;
  const stuccoWall = !material.map && stucco.has(name);
  const garden = name === 'campusRoofGarden';
  if (!roof && !gate && !tile && !stuccoWall && !garden) return;
  const finish = roof
    ? membrane
    : gate
      ? courses
      : garden
        ? sedum
        : plaster + (tile ? tiles : '');
  const varying = roof
    ? 'varying vec2 campusRoofUv;'
    : 'varying vec3 campusStone;';
  material.onBeforeCompile = (shader) => {
    if (tile) {
      shader.uniforms.tileSize = { value: tile };
      shader.uniforms.tileContrast = {
        value: name === 'laboratory_shell' ? 0.055 : 0.14,
      };
      shader.uniforms.tileBond = {
        value: name === 'mathCentreClay' || name === 'Office brick' ? 1 : 0,
      };
    }
    shader.vertexShader =
      varying +
      ' varying vec3 campusFace;\n' +
      (localRoof ? 'attribute vec2 roofPoint;\n' : '') +
      shader.vertexShader.replace(
        '#include <project_vertex>',
        `#include <project_vertex>
      vec4 siteCoord=vec4(transformed,1.);
      #ifdef USE_BATCHING
        siteCoord=batchingMatrix*siteCoord;
      #endif
      siteCoord=modelMatrix*siteCoord;
      campusFace=inverseTransformDirection(normalize(transformedNormal),viewMatrix);
      ${roof ? (localRoof ? 'campusRoofUv=roofPoint;' : 'campusRoofUv=siteCoord.xz;') : 'campusStone=siteCoord.xyz;'}`,
      );
    shader.fragmentShader =
      varying +
      ' varying vec3 campusFace;\n' +
      (tile
        ? 'uniform vec2 tileSize; uniform float tileContrast; uniform float tileBond;\n'
        : '') +
      grain +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        '#include <color_fragment>\n{' + finish + '}\n',
      );
    if (gate || laboratory)
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\n{' +
          (laboratory ? hallWash : gateWash) +
          '}\n',
      );
  };
  material.customProgramCacheKey = () =>
    (laboratory ? 'campus-lab-shell-1-' : 'campus-masonry-v3-') +
    (roof
      ? localRoof
        ? 'fitted'
        : 'plane'
      : gate
        ? 'cut'
        : garden
          ? 'sedum'
          : tile
            ? 'tile'
            : 'stucco');
}
