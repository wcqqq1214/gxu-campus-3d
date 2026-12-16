import type { MeshStandardMaterial } from 'three';
import { finishPaving } from './paving-finish.ts';

export const lampReceivers = new Set([
  'grass',
  'green',
  'road',
  'asphalt',
  'lawnConcrete',
  'path',
  'roadWhite',
  'roadYellow',
  'tactile',
  'kerbTactile',
  'libraryPavingJoint',
  'libraryPavingKerb',
  'libraryPavingIron',
  'libraryPavingConcrete',
  'libraryForecourtPaving',
  'yucaiSidewalkAggregate',
  'westWalkRedBond',
  'pavingRed',
  'gatePavingStone',
  'auditoriumBase',
  'campusPavement',
  'labCourtGranite',
  'timePlazaGranite',
  'laboratory_granite',
  'libraryLanding',
  'libraryApproach',
  'rongjiangConcrete',
  'rongjiangFlags',
  'rongjiangApron',
  'libraryBocuiBrick',
  'libraryBroomFinish',
  'librarySideSlabs',
  'libraryTread',
  'gymTread',
  'gymPavers',
  'libraryAshlar',
  'libraryColumn',
  'libraryLimestone',
  'yucai-plaza-rose-granite',
  'campusMetalwork',
  'entryGrassPaver',
  'yulinGrassGrid',
  'materialsGrassPaver',
  'campusVehicle',
  'computerLobbyPorcelain',
  'drainStone',
  'stone',
  'huixueBronze',
  'huiGranite',
  'huiColumn',
  'huiRiser',
  'sixthGranite',
  'sixthTilepale',
  'sixthTileblue',
  'curb',
]);

const styled = new WeakSet<MeshStandardMaterial>();

/**
 * Apply after the campus mask and before night styling. The preview viewer
 * can call this directly on each GLTF material without a boundary mask.
 */
export function applyRoadSurface(material: MeshStandardMaterial) {
  if (styled.has(material)) return;
  if (finishPaving(material)) {
    styled.add(material);
    return;
  }
  const asphalt = material.name === 'asphalt';
  if ((!asphalt && material.name !== 'road') || !material.map) return;

  // Both 128px maps originally repeat every four metres. Project in metres
  // across LODs: the campus-wide Draco UVs are too coarse for aggregate.
  const compile = material.onBeforeCompile.bind(material);
  const key = `${material.customProgramCacheKey()}+campus-${material.name}-v1`;
  material.onBeforeCompile = (shader, renderer) => {
    compile(shader, renderer);
    shader.vertexShader = shader.vertexShader.replace(
      '#include <worldpos_vertex>',
      `#include <worldpos_vertex>
      vMapUv = (modelMatrix * vec4(transformed, 1.0)).xz;`,
    );
    // Reuse the map's trilinear mip chain at three unrelated orientations.
    // Centre the variation on the measured linear green-channel means.
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <map_fragment>',
      `vec2 roadPoint = vMapUv;
      float grit = texture2D(map, mat2(0.92, 0.47, -0.47, 0.92) * roadPoint).g;
      float wear = texture2D(map, mat2(0.043, -0.058, 0.058, 0.043) * roadPoint).g;
      float mottling = texture2D(map, mat2(0.011, 0.003, -0.003, 0.011) * roadPoint).g;
      vec3 variation = vec3(grit, wear, mottling) / ${asphalt ? '0.119' : '0.336'} - 1.0;
      vec3 pavement = ${asphalt ? 'vec3(0.095, 0.100, 0.105)' : 'vec3(0.390, 0.365, 0.320)'};
      float contrast = dot(variation, ${asphalt ? 'vec3(1.08, 0.32, 0.28)' : 'vec3(0.48, 0.28, 0.43)'});
      diffuseColor.rgb *= pavement * (1.0 + contrast);`,
    );
  };
  styled.add(material);
  material.customProgramCacheKey = () => key;
  material.needsUpdate = true;
}
