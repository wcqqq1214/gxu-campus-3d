import { fitLakeReflection, type WaterCell } from './lake-visibility.ts';
import * as THREE from 'three';
import { jinghuLotus } from './lotus.ts';
import { shoreMask } from './shore.ts';

// OrbitControls has no roll. Reflect the eye and pitch, including the off-axis
// projection used to keep a selected landmark beside the open places panel.
export function mirrorView(
  camera: THREE.PerspectiveCamera,
  mirror: THREE.PerspectiveCamera,
  level: number,
) {
  mirror.copy(camera, false);
  mirror.position.y = 2 * level - camera.position.y;
  mirror.quaternion.x *= -1;
  mirror.quaternion.z *= -1;
  mirror.updateMatrixWorld();
  const p = mirror.projectionMatrix.elements;
  p[9] *= -1;
  // Oblique near plane: terrain below the lake must never occlude the shore.
  const plane = new THREE.Plane(
    new THREE.Vector3(0, 1, 0),
    -level,
  ).applyMatrix4(mirror.matrixWorldInverse);
  const clip = new THREE.Vector4(...plane.normal.toArray(), plane.constant);
  const far = new THREE.Vector4(
    (Math.sign(clip.x) + p[8]) / p[0],
    (Math.sign(clip.y) + p[9]) / p[5],
    -1,
    (1 + p[10]) / p[14],
  );
  clip.multiplyScalar(2 / clip.dot(far));
  p[2] = clip.x;
  p[6] = clip.y;
  p[10] = clip.z + 1;
  p[14] = clip.w;
  mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert();
}

export function createLake(noise: THREE.Texture, detailRoot?: THREE.Object3D) {
  const jinghu = new THREE.Vector3(-435, 1.52, 700);
  let planting: ReturnType<typeof jinghuLotus> | undefined;
  const mirror = new THREE.PerspectiveCamera();
  const target = new THREE.WebGLRenderTarget(512, 288, {
    type: THREE.HalfFloatType,
  });
  const level = { value: 0 };
  const strength = { value: 0 };
  const drift = { value: 0 };
  let checkAt: number | null = 0;
  let settled = false;
  let margin: ReturnType<typeof shoreMask> | undefined;
  const lakes: { triangle: THREE.Triangle; box: THREE.Box3 }[] = [];
  const water: typeof lakes = [];
  const lakeCells: WaterCell[] = [];
  const waterCells: WaterCell[] = [];
  const materials = new Set<THREE.MeshStandardMaterial>();
  const point = new THREE.Vector3();
  const frustum = new THREE.Frustum();
  const projection = new THREE.Matrix4();
  function style(material: THREE.MeshStandardMaterial) {
    if (materials.has(material)) return;
    materials.add(material);
    material.roughness = 0.23;
    material.metalness = 0.12;
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, {
        lakeNoise: { value: noise },
        lakeReflection: { value: target.texture },
        lakeLevel: level,
        lakeStrength: strength,
        lakeDrift: drift,
        lakeShore: { value: margin?.texture ?? null },
        shoreBounds: { value: margin?.extent ?? new THREE.Vector4(0, 0, 1, 1) },
      });
      shader.vertexShader =
        'varying vec3 lakePosition;\nvarying vec4 lakeClip;\n' +
        shader.vertexShader.replace(
          '#include <project_vertex>',
          `#include <project_vertex>
        lakePosition = (modelMatrix * vec4(transformed,1.)).xyz;
        lakeClip = gl_Position;`,
        );
      shader.fragmentShader =
        `varying vec3 lakePosition;
        varying vec4 lakeClip;
        uniform sampler2D lakeNoise, lakeReflection, lakeShore;
        uniform vec4 shoreBounds;
        uniform float lakeLevel, lakeStrength, lakeDrift;
        ` +
        shader.fragmentShader
          .replace(
            '#include <normal_fragment_maps>',
            `#include <normal_fragment_maps>
        vec2 lakeUV = lakePosition.xz;
        vec2 swell = texture2D(lakeNoise,lakeUV*vec2(.003,.009)+lakeDrift*vec2(-1.,2.)).gb - .5;
        vec2 ripple = texture2D(lakeNoise,lakeUV*vec2(.012,.045)+swell*.005+lakeDrift*vec2(-3.,-4.)).gb - .5;
        vec2 capillary = texture2D(lakeNoise,lakeUV*vec2(.057,.16)+ripple*.003+lakeDrift*vec2(5.,-8.)).bg - .5;
        float bank = texture2D(lakeShore,(lakeUV-shoreBounds.xy)/shoreBounds.zw).r;
        vec2 slope = (swell*.066 + ripple*.14 + capillary*.048)*(1.-.38*bank);
        normal = normalize(normal + mat3(viewMatrix)*vec3(slope.x,0.,slope.y));
        `,
          )
          .replace(
            '#include <opaque_fragment>',
            `
        outgoingLight *= mix(vec3(1.),vec3(1.48,1.12,.72),bank);
        float fresnel = pow(1. - clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.);
        float reflected = lakeStrength*(1.-smoothstep(.04,.12,abs(lakePosition.y-lakeLevel)));
        // Keep wind streaks and a grazing sky tint when the planar pass is
        // outside its range. Modulate the lit water so night stays dark.
        vec3 wind = texture2D(lakeNoise,lakeUV*vec2(.00032,.0011)+swell*.002).rgb;
        float variation = .12*(wind.g-.5) + .08*(wind.b-.5) + .10*(swell.x+ripple.y);
        vec3 sheen = mix(vec3(.87,.94,.94),vec3(2.05,1.16,1.29),fresnel);
        outgoingLight *= mix(sheen*(1.+variation),vec3(1.),reflected);
        if (reflected > 0.) {
          vec2 uvLake = lakeClip.xy / lakeClip.w * vec2(.5,-.5) + .5;
          vec2 distortion = slope * vec2(.10,.26);
          vec3 shore = texture2D(lakeReflection,uvLake+distortion).rgb;
          outgoingLight = mix(outgoingLight,shore*vec3(.44,.57,.69),reflected*(.24+.52*fresnel));
        }
        outgoingLight *= 1. - .52*smoothstep(.54,.97,bank);
        #include <opaque_fragment>`,
          );
    };
    material.customProgramCacheKey = () => 'campus-lake-v2';
    material.needsUpdate = true;
  }
  function bucketFaces(
    faces: { triangle: THREE.Triangle; box: THREE.Box3 }[],
    out: WaterCell[],
  ) {
    out.length = 0;
    const buckets = new Map<string, WaterCell>();
    for (let i = 0; i < faces.length; i++) {
      const f = faces[i];
      const cx = Math.floor((f.box.min.x + f.box.max.x) / 128);
      const cz = Math.floor((f.box.min.z + f.box.max.z) / 128);
      const key = `${cx},${cz}`;
      let cell = buckets.get(key);
      if (!cell) {
        cell = { box: new THREE.Box3(), faces: [] };
        buckets.set(key, cell);
        out.push(cell);
      }
      cell.box.union(f.box);
      cell.faces.push(f);
    }
  }
  function attach(root: THREE.Object3D) {
    root.traverse((o) => {
      if (
        !(o instanceof THREE.Mesh) ||
        !(o.material instanceof THREE.MeshStandardMaterial) ||
        o.material.name !== 'water'
      )
        return;
      style(o.material);
      const geometry = o.geometry as THREE.BufferGeometry;
      const positions = geometry.getAttribute('position');
      const index = geometry.index;
      const vertex = (i: number) =>
        new THREE.Vector3()
          .fromBufferAttribute(positions, index ? index.getX(i) : i)
          .applyMatrix4(o.matrixWorld);
      for (let i = 0; i < (index?.count ?? positions.count); i += 3) {
        const triangle = new THREE.Triangle(
          vertex(i),
          vertex(i + 1),
          vertex(i + 2),
        );
        const box = new THREE.Box3().setFromPoints([
          triangle.a,
          triangle.b,
          triangle.c,
        ]);
        const face = { triangle, box };
        water.push(face);
        if (box.max.y - box.min.y < 0.04) lakes.push(face);
      }
    });
    if (lakes.length) margin = shoreMask(lakes);
    bucketFaces(lakes, lakeCells);
    bucketFaces(water, waterCells);
  }
  // Oblique campus views still show a substantial stretch of shoreline.
  // A distant overview should never pay for another campus render.
  const ceiling = 178;
  const range = 255;
  function nearestLevel(camera: THREE.PerspectiveCamera) {
    if (camera.position.y >= ceiling || !lakes.length) return;
    camera.updateMatrixWorld();
    frustum.setFromProjectionMatrix(
      projection.multiplyMatrices(
        camera.projectionMatrix,
        camera.matrixWorldInverse,
      ),
    );
    // All lakes share one mesh, but each may have a different elevation.
    // Reflect only the nearest visible level and fade out at aerial distances.
    let distance = range;
    for (let c = 0; c < lakeCells.length; c++) {
      const cell = lakeCells[c];
      if (
        camera.position.y <= cell.box.min.y ||
        cell.box.distanceToPoint(camera.position) >= distance ||
        !frustum.intersectsBox(cell.box)
      )
        continue;
      const faces = cell.faces;
      for (let f = 0; f < faces.length; f++) {
        const { box, triangle } = faces[f];
        if (
          camera.position.y <= box.max.y ||
          box.distanceToPoint(camera.position) >= distance ||
          !frustum.intersectsBox(box)
        )
          continue;
        if (
          frustum.planes.some(
            (plane) =>
              plane.distanceToPoint(triangle.a) < 0 &&
              plane.distanceToPoint(triangle.b) < 0 &&
              plane.distanceToPoint(triangle.c) < 0,
          )
        )
          continue;
        triangle.closestPointToPoint(camera.position, point);
        const d = point.distanceTo(camera.position);
        if (d < distance) {
          level.value = point.y;
          distance = d;
        }
      }
    }
    return distance < range ? distance : undefined;
  }
  function prepareMirror(camera: THREE.PerspectiveCamera) {
    const distance = nearestLevel(camera);
    if (distance === undefined) return;
    mirrorView(camera, mirror, level.value);
    if (
      !fitLakeReflection(
        target,
        mirror,
        detailRoot,
        camera,
        frustum,
        waterCells,
        level.value,
      )
    )
      return;
    return distance;
  }
  function render(
    renderer: THREE.WebGLRenderer,
    scene: THREE.Scene,
    camera: THREE.PerspectiveCamera,
    enabled: boolean,
    beforeDraw?: (mirror?: THREE.PerspectiveCamera) => void,
  ) {
    strength.value = 0;
    const distance = enabled ? prepareMirror(camera) : undefined;
    beforeDraw?.(distance === undefined ? undefined : mirror);
    if (distance === undefined) return;
    const previous = renderer.getRenderTarget();
    const visible = [...materials].filter((m) => m.visible);
    for (const m of visible) m.visible = false;
    try {
      renderer.setRenderTarget(target);
      renderer.render(scene, mirror);
      strength.value =
        (1 - THREE.MathUtils.smoothstep(distance, 145, range)) *
        (1 - THREE.MathUtils.smoothstep(camera.position.y, 100, ceiling));
    } finally {
      renderer.setRenderTarget(previous);
      for (const m of visible) m.visible = true;
    }
  }
  return {
    attach,
    render,
    get settled() {
      return settled;
    },
    get strength() {
      return strength.value;
    },
    get pending() {
      return checkAt !== null && checkAt > 0;
    },
    // One redraw per pause, only for nearby visible water. Model arrivals
    // then refresh the reflection through their normal dirty frames.
    updateRest(
      time: number,
      camera: THREE.PerspectiveCamera,
      moving: boolean,
      enabled: boolean,
    ) {
      if (!enabled || moving) {
        const changed = settled;
        checkAt = 0;
        settled = false;
        return changed;
      }
      if (checkAt === 0) checkAt = time + 480;
      if (checkAt === null || time < checkAt) return false;
      checkAt = null;
      settled = nearestLevel(camera) !== undefined;
      return settled;
    },
    // Only advance while the map already has a moving frame. The integer
    // texture offsets wrap continuously, even across long tours.
    advance(elapsedMs: number) {
      drift.value =
        (drift.value + THREE.MathUtils.clamp(elapsedMs, 0, 100) * 0.000001) % 1;
    },
    syncPlanting(scene: THREE.Scene, eye: THREE.Vector3, enabled: boolean) {
      const show =
        enabled && lakes.length > 0 && eye.distanceToSquared(jinghu) < 180 ** 2;
      if (!planting) {
        if (!show) return false;
        planting = jinghuLotus();
        scene.add(planting);
      } else if (planting.visible === show) return false;
      planting.visible = show;
      return true;
    },
    dispose() {
      margin?.texture.dispose();
      target.dispose();
    },
  };
}
