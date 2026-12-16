import {
  BufferAttribute,
  DataTexture,
  FrontSide,
  LinearFilter,
  LinearMipmapLinearFilter,
  RedFormat,
  RepeatWrapping,
  type BufferGeometry,
  type TypedArrayConstructor,
  type MeshStandardMaterial,
  type Texture,
} from 'three';

// Shared by the renderer, the day/night batching pass and the Cycles importer.
// Several locally authored facades predate the *Glass naming convention.
export const additionalWindows = new Set([
  'GXUWestGreyWindow',
  'dormWindow',
  'west22WindowGlassBase',
  'west22StoreGlassBase',
  'west22LowerGlassBase',
  'w23-store-glass-base',
  'w23-lower-glass-base',
  'beiWindow',
  'biWindow',
  'boWindow',
  'wuzhiWindow',
  'physicsWindow',
  'foodSmoke',
  'libraryNorthGlazing',
  'libraryNorthPane',
  'libraryRibbon',
  'sixthGlazing',
  'sportsCollegeGlazing',
  'westGymSouthCurtain',
]);
export const nonWindows = new Set([
  'agriFoyerGlass',
  'lampGlass',
  'courtGlass',
  'courtGuardGlass',
  'studentRailGlass',
  'entryGuardGlass',
  'platformGlass',
  'shadeGlass',
  'huiSkyGlass',
  'huiDoorGlass',
]);

// Scalar irradiance around the elliptical drum. Align with the 64 vertical
// bays and five horizontal divisions in academic_hall.py. The lights are an
// interpretation of the dusk photo, not a timetable of occupied rooms.
let cachedFoyerLight:
  | { width: number; height: number; pixels: Uint8Array }
  | undefined;

export function foyerLight() {
  if (cachedFoyerLight) return cachedFoyerLight;
  const width = 512,
    height = 384;
  const pixels = new Uint8Array(width * height);
  const gaussian = (t: number) => Math.exp(-t * t);
  const coveArr = new Float32Array(width);
  const bankArr = new Float32Array(width);
  for (let x = 0; x < width; x++) {
    const bay = ((x + 0.5) / width) * 64 - 32;
    coveArr[x] = gaussian((bay / 4 - Math.round(bay / 4)) / 0.078);
    bankArr[x] = 0.71 + 0.19 * Math.cos(bay * 0.92) + 0.1 * Math.sin(bay * 2.33);
  }
  for (let y = 0; y < height; y++) {
    const z = ((y + 0.5) / height) * 32;
    const level = (z - 6.19) / 4.856;
    const fraction = level - Math.floor(level);
    const soft = gaussian((fraction - 0.77) / 0.22);
    const reveal = gaussian((fraction - 0.905) / 0.037);
    const foyer = gaussian((z - 7.8) / 3.4);
    const ledge = level > 0 ? soft * 0.058 + reveal * 0.53 : 0;
    const foyerTerm = 0.155 * foyer;
    const coveScale = 0.053 + 0.36 * foyer;
    const rowOff = y * width;
    for (let x = 0; x < width; x++) {
      const value =
        0.012 + bankArr[x] * (ledge + foyerTerm + coveArr[x] * coveScale);
      pixels[rowOff + x] = Math.round(255 * (value < 1 ? value : 1));
    }
  }
  return (cachedFoyerLight = { width, height, pixels });
}

// The library and the student centre have single panes over recessed rooms.
// Keep the view through them, with a stronger sky reflection towards the sides.
export function libraryDoors(material: MeshStandardMaterial, sky: Texture) {
  material.transparent = true;
  material.depthWrite = false;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.porchSky = { value: sky };
    shader.fragmentShader =
      'uniform sampler2D porchSky;\n' +
      shader.fragmentShader.replace(
        '#include <lights_fragment_end>',
        `#include <lights_fragment_end>
        vec3 eye=normalize(vViewPosition);
        vec3 ray=inverseTransformDirection(reflect(-eye,normal),viewMatrix);
        float grazing=pow(1.-clamp(dot(eye,normal),0.,1.),3.);
        vec3 veil=texture2D(porchSky,equirectUv(ray)).rgb;
        reflectedLight.indirectSpecular+=veil*(.088+.255*grazing);
        diffuseColor.a=clamp(diffuseColor.a+.32*grazing,.31,.79);`,
      );
  };
  material.customProgramCacheKey = () => 'library-clear-doors-1';
  material.needsUpdate = true;
}

// The near and far shells share a recessed gallery and actual mullions.
// Only the outside face blends over the opaque frame, once per pixel.
export function atriumFinish(material: MeshStandardMaterial, sky: Texture) {
  material.transparent = true;
  material.side = FrontSide;
  material.depthWrite = false;
  const { pixels, width, height } = foyerLight();
  const glow = new DataTexture(pixels, width, height, RedFormat);
  glow.magFilter = LinearFilter;
  glow.minFilter = LinearMipmapLinearFilter;
  glow.wrapS = RepeatWrapping;
  glow.generateMipmaps = true;
  glow.needsUpdate = true;
  material.addEventListener('dispose', () => glow.dispose());
  material.onBeforeCompile = (shader) => {
    shader.uniforms.atriumSky = { value: sky };
    shader.uniforms.foyerGlow = { value: glow };
    shader.fragmentShader =
      'uniform sampler2D atriumSky, foyerGlow;\n' +
      shader.fragmentShader.replace(
        '#include <lights_fragment_end>',
        `#include <lights_fragment_end>
      vec3 gaze = normalize(vViewPosition);
      vec3 ray = inverseTransformDirection(reflect(-gaze, normal), viewMatrix);
      vec3 cloud = texture2D(atriumSky, equirectUv(ray)).rgb;
      float fresnel = pow(1. - clamp(dot(normal, gaze),0.,1.), 3.);
      vec3 site = cameraPosition - (vec4(vViewPosition,0.) * viewMatrix).xyz;
      float azimuth = atan((site.x-159.70631)/25.54,(site.z+540.0389)/18.96);
      vec2 uvHall = vec2(.5+azimuth*RECIPROCAL_PI2, site.y/32.);
      float lightMask = texture2D(foyerGlow,uvHall).r;
      totalEmissiveRadiance *= lightMask;
      // Vary the tint slightly per manufactured bay. The low unbacked
      // skirt remains closed. Distant LODs converge to an opaque shell.
      float bay = floor(azimuth * 64. * RECIPROCAL_PI2);
      float dye = sin(13.913*bay + floor((site.y-6.19)/4.856)*3.81);
      float clearView = smoothstep(6.10,6.3,site.y)
                       * (1.-smoothstep(112.,230.,length(vViewPosition)));
      float transmittance = mix(.435,.19,smoothstep(12.,26.,site.y))-.041*dye;
      diffuseColor.a *= 1.-clearView*transmittance*(1.-.81*fresnel);
      float high = smoothstep(5.,31.,site.y);
      float cool = .61+.39*smoothstep(-.16,.22,ray.y);
      reflectedLight.indirectSpecular += cloud * vec3(.65,.86,1.) * (.21 + .195*fresnel + .058*high) * cool;
      reflectedLight.indirectDiffuse *= .84 + .12*high + .038*dye;`,
      );
  };
  material.customProgramCacheKey = () => 'atrium-gallery-v3';
  material.needsUpdate = true;
}
export function isWindow(name: string) {
  const key = name.replace(/\.\d+$/, '');
  return (
    (/glass$/i.test(key) && !nonWindows.has(key)) || additionalWindows.has(key)
  );
}

/** Six lights below a row of transoms form one workshop window. */
export function workshopBay(x: number, y: number, z: number) {
  if (
    z < 1043.635 ||
    z > 1043.78 ||
    x < -257.15 ||
    x > -215.46 ||
    y < 2.64 ||
    y > 7.53
  )
    return -1;
  const index = Math.floor((x + 257.3274) / (42.04 / 9));
  return y > 5.11 ? index + 9 : index;
}

// The civil tower already has a twelve-by-fourteen physical mullion grid.
// Its returns above the corner and the paired doors below share the lobby,
// without the frames or fabric blinds used in teaching rooms.
export function civilGlazing(x: number, y: number, z: number) {
  if (x < -492 || x > -476.43 || z < 833.86 || z > 838.49) return;
  if (
    y > 8.78 &&
    y < 33.49 &&
    (Math.abs(z - 838.28) < 0.072 || Math.abs(x + 476.67) < 0.077)
  )
    return 0.054;
  if (
    y > 1.252 &&
    y < 3.88 &&
    Math.abs(z - 838.287) < 0.098 &&
    (Math.abs(x + 486.82) < 1.66 || Math.abs(x + 479.18) < 1.66)
  )
    return 0.207;
}

// Each foyer already has modelled mullions and a common light well.
// Positions are in campus metres in both levels of detail.
export function isFoyerGlazing(x: number, y: number, z: number) {
  // Project the oblique Arts frontage onto the three doorways.
  if (x > 354 && x < 358 && z > 126 && z < 137 && y > 3.21 && y < 5.9) {
    const dx = x - 355.91149,
      dz = z - 131.12173;
    if (
      Math.abs(0.973465 * dx - 0.228837 * dz + 0.08) < 0.11 &&
      Math.abs(0.228837 * dx + 0.973465 * dz) < 4.67
    )
      return true;
  }
  return (
    (Math.abs(x + 380.5105) < 6.7 &&
      Math.abs(z - 665.03355) < 0.06 &&
      y > 2.61 &&
      y < 5.35) ||
    (Math.abs(x + 182.848) < 0.16 &&
      Math.abs(y - 14.77) < 0.08 &&
      Math.abs(z - 510.725) < 8.98) ||
    (Math.abs(x + 268.35) < 4.48 &&
      Math.abs(y - 3.5232) < 0.1 &&
      Math.abs(z - 1025.23) < 0.097) ||
    (Math.abs(x - 159.70631) < 2.54 &&
      Math.abs(y - 1.705) < 0.096 &&
      Math.abs(z + 523.984) < 0.08) ||
    (Math.abs(x + 572.15) < 0.107 &&
      Math.abs(y - 1.63) < 0.054 &&
      Math.abs(z - 1105.0) < 3.731) ||
    ((Math.abs(y - 4.45) < 0.065 || Math.abs(y - 5.78) < 0.062) &&
      ((Math.abs(x + 61.171) < 2.19 && Math.abs(z - 804.366) < 0.075) ||
        (Math.abs(x + 100.565) < 2.19 && Math.abs(z - 805.317) < 0.075))) ||
    (z > 824.64 &&
      z < 824.9 &&
      ((Math.abs(x + 361.4) < 3.17 && Math.abs(y - 3.48) < 0.075) ||
        (Math.abs(x + 314.35) < 3.17 && Math.abs(y - 3.19) < 0.075)))
  );
}

/**
 * A GLB can weld neighbouring windows along their common edge. A corner
 * which is the sill of one pane can also be the head of another. Preserve
 * shared indices within a pane and split only conflicting attribute seams.
 * Runs once on static geometry, before lighting, batching and GPU upload.
 */
function paneVertices(geometry: BufferGeometry, corners: Uint16Array) {
  const index = geometry.index;
  if (!index) return corners;
  const count = geometry.getAttribute('position').count;
  const first = new Int32Array(count).fill(-1);
  // Compare the four 16-bit values as two words, including the blind seed.
  const words = new Uint32Array(corners.buffer);
  const extra: number[] = [];
  const split = new Map<string, number>();
  let revised: Uint32Array | undefined;
  for (let i = 0; i < index.count; i++) {
    const v = index.getX(i),
      prev = first[v];
    if (prev < 0) {
      first[v] = i;
      continue;
    }
    const a = words[2 * i],
      b = words[2 * i + 1];
    if (a === words[2 * prev] && b === words[2 * prev + 1]) continue;
    const key = v + '/' + a + '/' + b;
    let slot = split.get(key);
    if (slot === undefined) {
      slot = count + extra.length;
      extra.push(i);
      split.set(key, slot);
    }
    revised ??= new Uint32Array(index.array);
    revised[i] = slot;
  }
  const total = count + extra.length;
  const data = new Uint16Array(total * 4);
  const output = new Uint32Array(data.buffer);
  for (let i = 0; i < total; i++) {
    const src = i < count ? first[i] : extra[i - count];
    if (src < 0) continue;
    output[2 * i] = words[2 * src];
    output[2 * i + 1] = words[2 * src + 1];
  }
  if (revised) {
    for (const [name, attribute] of Object.entries(geometry.attributes)) {
      const src =
        'isInterleavedBufferAttribute' in attribute
          ? attribute.clone()
          : attribute;
      const Type = src.array.constructor as TypedArrayConstructor;
      const copy = new BufferAttribute(
        new Type(total * src.itemSize),
        src.itemSize,
        src.normalized,
      );
      copy.name = src.name;
      copy.gpuType = src.gpuType;
      copy.setUsage(src.usage);
      copy.array.set(src.array);
      for (let i = 0; i < extra.length; i++)
        copy.copyAt(count + i, src, index.getX(extra[i]));
      geometry.setAttribute(name, copy);
    }
    geometry.setIndex(
      new BufferAttribute(
        total >= 65536 ? revised : new Uint16Array(revised),
        1,
      ),
    );
  }
  return data;
}

/**
 * The campus glazing consists mostly of vertical rectangular faces. Recover
 * each pane's local coordinates from its two right triangles. A world grid
 * would cut diagonally across the glass on the rotated east campus blocks.
 * Other forms (railings, skylights, curved and raked panes) keep their GLB finish.
 */
export function measureWindows(geometry: BufferGeometry) {
  const p = geometry.getAttribute('position');
  const index = geometry.index;
  const corners = [0, 0, 0];
  const n = index?.count ?? p.count;
  const data = new Uint16Array(n * 4);
  for (let i = 0; i < n; i += 3) {
    const a = (corners[0] = index ? index.getX(i) : i);
    const b = (corners[1] = index ? index.getX(i + 1) : i + 1);
    const c = (corners[2] = index ? index.getX(i + 2) : i + 2);
    const bottom = Math.min(p.getY(a), p.getY(b), p.getY(c));
    const top = Math.max(p.getY(a), p.getY(b), p.getY(c));
    const height = top - bottom;
    if (height < 0.68 || height > 7.5) continue;
    const left = Math.min(p.getX(a), p.getX(b), p.getX(c));
    const right = Math.max(p.getX(a), p.getX(b), p.getX(c));
    const far = Math.min(p.getZ(a), p.getZ(b), p.getZ(c));
    const near = Math.max(p.getZ(a), p.getZ(b), p.getZ(c));
    const width = Math.hypot(right - left, near - far);
    if (width < 0.38 || width > 43) continue;
    const horizontal = right - left > near - far;
    const edge0 = horizontal ? left : far,
      edge1 = horizontal ? right : near;
    let rectangular = true;
    for (const v of corners) {
      const x = horizontal ? p.getX(v) : p.getZ(v);
      const y = p.getY(v);
      if (
        Math.min(x - edge0, edge1 - x) > 0.04 ||
        Math.min(y - bottom, top - y) > 0.04
      ) {
        rectangular = false;
        break;
      }
    }
    if (!rectangular) continue;
    if (
      civilGlazing((left + right) / 2, (bottom + top) / 2, (near + far) / 2) !==
      undefined
    )
      continue;
    // Retain the physical bars on the rebated industrial windows.
    if (
      workshopBay(
        (right + left) * 0.5,
        (top + bottom) * 0.5,
        (far + near) * 0.5,
      ) >= 0
    )
      continue;
    if (
      ((Math.abs(height - 2.19) < 0.035 && Math.abs(width - 2.7) < 0.035) ||
        (Math.abs(height - 2.734) < 0.035 && Math.abs(width - 2.114) < 0.035) ||
        (Math.abs(height - 1.511) < 0.035 && Math.abs(width - 1.94) < 0.035) ||
        (Math.abs(height - 2.15) < 0.035 && Math.abs(width - 1.6) < 0.035) ||
        (Math.abs(height - 4.88) < 0.035 && Math.abs(width - 2.305) < 0.035) ||
        (Math.abs(height - 2.44) < 0.035 && Math.abs(width - 2.07) < 0.035) ||
        (Math.abs(height - 2.502) < 0.035 && Math.abs(width - 4.067) < 0.035) ||
        (Math.abs(height - 2.4) < 0.035 && Math.abs(width - 1.38) < 0.035) ||
        (Math.abs(height - 2.2) < 0.035 && Math.abs(width - 1.1125) < 0.035) ||
        (Math.abs(height - 2.55) < 0.035 && Math.abs(width - 1.06) < 0.035)) &&
      isFoyerGlazing((right + left) / 2, (bottom + top) / 2, (near + far) / 2)
    )
      continue;
    const seed =
      (Math.imul(Math.round((right + left) * 5), 73856093) ^
        Math.imul(Math.round((far + near) * 5), 19349663) ^
        Math.imul(Math.round(bottom * 10), 83492791)) >>>
      0;
    for (let j = 0; j < 3; j++) {
      const v = corners[j],
        at = (i + j) * 4;
      data[at] = Number(
        (horizontal ? p.getX(v) : p.getZ(v)) > (edge0 + edge1) / 2,
      );
      data[at + 1] = Number(p.getY(v) > (bottom + top) / 2);
      data[at + 2] = Math.round(width * 100);
      // A centimetre in the high bits, a 6-bit blind/room seed in the low bits.
      data[at + 3] = Math.round(height * 100) * 64 + ((seed >>> 8) & 63);
    }
  }
  return new BufferAttribute(paneVertices(geometry, data), 4);
}

export const windowVertex = `
  vPane = vec4(campusPane.xy, campusPane.z*.01,floor(campusPane.w/64.)*.01);
  vBlind = mod(campusPane.w,64.)/64.;
`;

// Aluminium returns, shaded heads, partly drawn fabric and muted lower reflections.
// Use metre widths and analytically filter subpixel bars when orbiting.
export const windowFragment = `
  float roomLight=1.;
  vec2 uv=vPane.xy;
  vec2 extent=vPane.zw;
  vec2 pp=uv*extent;
  vec2 aa=clamp(fwidth(pp)*.58,vec2(.003),vec2(.4));
  vec2 edge=min(uv,1.-uv)*extent;
  float visiblePane=step(.34,extent.x)*step(.6,extent.y);
  float localDetail=1.-smoothstep(145.,410.,length(vViewPosition));
  float cells=max(1.,floor(extent.x/1.12+.45));
  float column=min(cells-1.,floor(uv.x*cells));
  float uCell=uv.x*cells-column;
  float gap=min(uCell,1.-uCell)*extent.x/cells;
  float cellSeed=fract(vBlind+floor(column/2.)*.618034);
  float side=1.-smoothstep(.046-aa.x,.046+aa.x,edge.x);
  float cap=1.-smoothstep(.055-aa.y,.055+aa.y,edge.y);
  float mullion=1.-smoothstep(.024-aa.x,.024+aa.x,gap);
  float crossbar=(1.-smoothstep(.023-aa.y,.023+aa.y,abs(pp.y-extent.y*.745)))*step(1.49,extent.y);
  float frame=max(max(side,cap),max(mullion,crossbar))*localDetail;
  float recess=(.69+.31*smoothstep(0.,.19,extent.y-pp.y))*(.78+.22*smoothstep(0.,.18,edge.x));
  float cover=.15+fract(cellSeed*19.271)*.65;
  float blind=step(.75,cellSeed)*smoothstep(1.-cover-aa.y,1.-cover+aa.y,uv.y)*localDetail;
  float pleats=.93+.07*sin(pp.y*92.)*(1.-smoothstep(.012,.04,aa.y));
  float silhouette=smoothstep(.12,.95,uv.y);
  vec3 reflection=mix(vec3(.52,.56,.615),vec3(.79,.836,.896),silhouette);
  reflection*=.75+.43*fract(cellSeed*9.73);
  vec3 glassTint=diffuseColor.rgb * reflection * mix(1.,recess,localDetail);
  glassTint=mix(glassTint,vec3(.365,.339,.286)*pleats*recess,blind*.72);
  vec3 metalFrame=mix(vec3(.025,.032,.044),vec3(.13,.145,.16),.44+.3*uv.y);
  diffuseColor.rgb = mix(diffuseColor.rgb,mix(glassTint,metalFrame,frame),visiblePane);
  roomLight=mix(.83,(.54+.26*uv.y)*(.69+.29*fract(cellSeed*8.17))*(1.-.56*blind)*(1.-.98*frame),visiblePane);
`;
