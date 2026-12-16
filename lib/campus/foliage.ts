import * as THREE from 'three';

// Used in linear colour space by the viewer and the editable Cycles shaders.
// Mixing toward each leaf's luminance retains the dapple under the crown.
export const leafTone = { neutral: 0.34, gain: 0.972 };

// Pack overlapping leaf silhouettes, dappled light and fine grain in one
// seamless mip chain. All sectors and both tree LODs share the same tile.
export function foliageTile() {
  const size = 256;
  const pixels = new Uint8Array(size * size * 4);
  let seed = 439;
  function random() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  for (let i = 0; i < pixels.length; i += 4) {
    pixels[i + 1] = random() * 256;
    pixels[i + 2] = random() * 256;
    pixels[i + 3] = 255;
  }
  for (let cluster = 0; cluster < 370; cluster++) {
    const cx = random() * size,
      cy = random() * size;
    const phase = random() * Math.PI * 2;
    for (let j = 0; j < 13; j++) {
      const angle = phase + j * 2.4;
      const dx = Math.cos(angle),
        dy = Math.sin(angle);
      const length = 2 + random() * 4;
      const cxLeaf = cx + dx * j,
        cyLeaf = cy + dy * j;
      const light = 65 + random() * 150;
      for (let y = Math.floor(cyLeaf - length); y <= cyLeaf + length; y++) {
        for (let x = Math.floor(cxLeaf - length); x <= cxLeaf + length; x++) {
          const u = ((x - cxLeaf) * dx + (y - cyLeaf) * dy) / length;
          const v = ((y - cyLeaf) * dx - (x - cxLeaf) * dy) / length;
          if (u * u + Math.abs(v) * 2 > 1) continue;
          const offset = ((y & 255) * size + (x & 255)) * 4;
          pixels[offset] = light + (v > 0 ? 28 : 0);
        }
      }
    }
  }
  const texture = new THREE.DataTexture(pixels, size, size);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.generateMipmaps = true;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.needsUpdate = true;
  return texture;
}

const crownVertex = `#include <project_vertex>
    vec4 crownLocal = vec4(transformed,1.);
    #ifdef USE_INSTANCING
      crownLocal = instanceMatrix*crownLocal;
    #endif
    #ifdef USE_BATCHING
      crownLocal = batchingMatrix*crownLocal;
    #endif
    crownPoint=(modelMatrix*crownLocal).xyz;`;

// Shadow maps otherwise see only the closed hull. Anchor the openings to
// world coordinates, independent of the viewer and of shadow-map recentering.
export function canopyDepth(tile: THREE.Texture) {
  const depth = new THREE.MeshDepthMaterial({ vertexColors: true });
  depth.name = 'sun-through-crowns';
  depth.onBeforeCompile = (shader) => {
    shader.uniforms.leaves = { value: tile };
    const pass = 'varying vec3 crownPoint;\nvarying float leafy;\n';
    shader.vertexShader =
      pass +
      shader.vertexShader.replace(
        '#include <project_vertex>',
        crownVertex +
          `
    leafy = float(color.g > color.r * 1.17) * smoothstep(.0012,.0045,abs(projectionMatrix[0][0]));`,
      );
    shader.fragmentShader =
      'uniform sampler2D leaves;\n' +
      pass +
      shader.fragmentShader.replace(
        '#include <alphatest_fragment>',
        `
    #include <alphatest_fragment>
    vec2 s=crownPoint.xz+vec2(.34,-.61)*crownPoint.y;
    vec2 t=crownPoint.zy+vec2(-.3,.77)*crownPoint.x;
    vec2 cluster=texture2D(leaves,s*.0054).gb;
    vec2 twig=texture2D(leaves,t*.016).gb;
    float speck=texture2D(leaves,s*.05).r;
    float shade=cluster.x*.32+cluster.y*.14+twig.x*.27+twig.y*.12+speck*.15;
    if (shade < .557 * leafy) discard;
    `,
      );
  };
  depth.customProgramCacheKey = () => 'crown-depth-1';
  return depth;
}

export function styleCanopy(
  material: THREE.MeshStandardMaterial,
  tile: THREE.Texture,
  fixed = false,
  hedge = false,
) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.leaves = { value: tile };
    shader.vertexShader =
      'varying vec3 crownPoint;\n' +
      shader.vertexShader.replace('#include <project_vertex>', crownVertex);
    shader.fragmentShader =
      'uniform sampler2D leaves;\nvarying vec3 crownPoint;\n' +
      shader.fragmentShader
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
      vec3 weight = abs(inverseTransformDirection(normalize(vNormal),viewMatrix));
      weight *= weight;
      weight *= weight;
      weight /= dot(weight,vec3(1.));
      vec3 crown = crownPoint * ${hedge ? '2.62' : '1.'};
      vec2 crownUV = crown.xy + vec2(.63,-.78)*crown.z;
      float leaf = dot(weight,vec3(texture2D(leaves,crown.zy*.17).r,
          texture2D(leaves,crown.xz*.17).r,texture2D(leaves,crown.xy*.17).r));
      float branch = texture2D(leaves,(crown.zy + vec2(-.5,.42)*crown.x)*.043).r;
      vec2 spray = texture2D(leaves,crownUV*.007).gb;
      float shade = spray.x;
      vec2 detail=texture2D(leaves,vec2(.44*crown.x-.31*crown.z, .48*crown.y+.18*crown.z)).rg;
      float relief = 0.;
      float bark = texture2D(leaves, vec2(crownPoint.x+crownPoint.z*.65,crownPoint.y)*vec2(.16,.012)).b;
      if (${fixed ? 'true' : 'vColor.g > vColor.r * 1.17'}) {
        float edge = 1. - abs(dot(normalize(vNormal),normalize(vViewPosition)));
        float nearby = 1. - smoothstep(48.,158.,length(vViewPosition));
        float mass = .61*leaf + .23*branch + .16*spray.y;
        // Open gaps between tufts at eye level. Fade the threshold below the
        // mip average before a leaf occupies less than one overview pixel.
        float gaps = ${hedge ? '.172 + .35' : '.277 + .36'}*edge + .53*(.5-shade);
        if (mass < .131 + nearby*gaps) discard;
        float catches = nearby * (leaf - .47);
        relief=nearby*(1.2*leaf+.51*detail.r);
        float contour=nearby*(detail.r-.435);
        diffuseColor.rgb *= max(.46,1.+.83*contour);
        vec3 warm = vec3(1.+.25*catches,1.,.89-.17*catches);
        diffuseColor.rgb *= max(.18, .19 + 1.36*mass + (shade-.5)*.86 + catches*.41) * warm;
        float leafY = dot(diffuseColor.rgb, vec3(.2126,.7152,.0722));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(leafY), ${leafTone.neutral}) * ${leafTone.gain};
      } else {
        diffuseColor.rgb *= .67 + .54*bark + .15*shade;
      }
    `,
        )
        .replace(
          '#include <normal_fragment_maps>',
          `
      #include <normal_fragment_maps>
      // Add facets smaller than the source hull, including where several
      // overlapping clusters fill the small gaps in the surface.
      vec3 sproutDx=dFdx(-vViewPosition), sproutDy=dFdy(-vViewPosition);
      vec3 leafU=cross(sproutDy,normal), leafV=cross(normal,sproutDx);
      float leafDet=dot(sproutDx,leafU);
      vec3 ripple=(leafU*dFdx(relief)+leafV*dFdy(relief))*sign(leafDet);
      normal=normalize(normal-${hedge ? '.010' : '.018'}*ripple/max(abs(leafDet),1.e-6));
      `,
        );
  };
  material.customProgramCacheKey = () =>
    hedge ? 'campus-hedge-v3' : fixed ? 'static-leaves-v4' : 'campus-leaves-v4';
}

// The broadleaf templates consist of overlapping ellipsoids. Inset individual
// tufts, retaining the surveyed clearance envelope and coincident seam vertices.
export function shapeCrown(geometry: THREE.BufferGeometry) {
  const positions = geometry.getAttribute('position');
  const tint = geometry.getAttribute('color');
  for (let i = 0; i < positions.count; i++) {
    const x = positions.getX(i),
      y = positions.getY(i),
      z = positions.getZ(i);
    const tuft =
      0.5 +
      0.25 * Math.sin(x * 5.51 + y * 3.81 - z * 2.31) +
      0.25 * Math.sin(x * 2.11 - z * 6.39 - y * 4.12);
    const pinch = 0.072 + 0.262 * tuft * tuft;
    const scale = 1 - pinch;
    positions.setXYZ(i, x * scale, y + (5.12 - y) * pinch, z * scale);
    const light =
      (0.68 + 0.43 * THREE.MathUtils.smoothstep(y, 2.4, 7.4)) *
      (1.17 - 0.36 * tuft);
    tint.setXYZ(
      i,
      tint.getX(i) * light,
      tint.getY(i) * light,
      tint.getZ(i) * light,
    );
  }
  geometry.computeVertexNormals();
}
