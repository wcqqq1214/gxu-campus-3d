import {
  DepthFormat,
  DepthTexture,
  HalfFloatType,
  NearestFilter,
  UnsignedIntType,
  Vector2,
  WebGLRenderTarget,
  type PerspectiveCamera,
  type Scene,
  type WebGLRenderer,
} from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { SAOPass } from 'three/addons/postprocessing/SAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const NORMAL_UNPACK_SNIPPET =
  'return unpackRGBToNormal( texture2D( tNormal, screenPosition ).xyz );';
const RECONSTRUCTED_NORMAL_SNIPPET = `vec3 n = cross( dFdx( viewPosition ), dFdy( viewPosition ) );
  float len = length( n );
  return len > 1e-6 ? n / len : vec3( 0.0, 0.0, 1.0 );`;

/** Loaded only for the explicit fine tier. No targets or passes in auto/smooth. */
export function createPostprocessing(
  renderer: WebGLRenderer,
  scene: Scene,
  camera: PerspectiveCamera,
) {
  const depthTexture = new DepthTexture(1, 1);
  depthTexture.format = DepthFormat;
  depthTexture.type = UnsignedIntType;
  depthTexture.minFilter = NearestFilter;
  depthTexture.magFilter = NearestFilter;
  const target = new WebGLRenderTarget(1, 1, {
    type: HalfFloatType,
    samples: 4,
    depthTexture,
  });
  const composer = new EffectComposer(renderer, target);
  const beauty = new RenderPass(scene, camera);
  const ao = new SAOPass(scene, camera);
  if (!ao.saoMaterial.fragmentShader.includes(NORMAL_UNPACK_SNIPPET))
    throw new Error('Unexpected SAOPass shader layout');
  ao.saoMaterial.fragmentShader = ao.saoMaterial.fragmentShader.replace(
    NORMAL_UNPACK_SNIPPET,
    RECONSTRUCTED_NORMAL_SNIPPET,
  );
  ao.saoMaterial.needsUpdate = true;
  (ao as unknown as { _renderOverride: () => void })._renderOverride = () => {};
  ao.normalRenderTarget.setSize = () => {};
  ao.normalRenderTarget.dispose();
  Object.assign(ao.params, {
    // Keep contact shading within the depth of a column bay. Wall recesses,
    // treads and the junction under a tree grate need different visible depths.
    saoIntensity: 0.245,
    saoBias: 0.23,
    saoScale: camera.far / 2.4,
    saoKernelRadius: 19,
    saoMinResolution: 0.0000014,
    saoBlurRadius: 4,
    saoBlurStdDev: 2,
    saoBlurDepthCutoff: 0.00008,
  });
  const bloom = new UnrealBloomPass(new Vector2(1, 1), 0.14, 0.25, 1.35);
  // Isolated non-finite HDR pixels must not spread across every bloom mip.
  // Keep valid samples unchanged, including values above the display range.
  bloom.materialHighPassFilter.fragmentShader =
    bloom.materialHighPassFilter.fragmentShader.replace(
      'vec4 texel = texture2D( tDiffuse, vUv );',
      `vec4 texel = texture2D( tDiffuse, vUv );
      if (any(isnan(texel)) || any(isinf(texel))) {
        gl_FragColor = vec4(defaultColor, defaultOpacity);
        return;
      }`,
    );
  bloom.enabled = false;
  const output = new OutputPass();
  composer.addPass(beauty);
  composer.addPass(ao);
  composer.addPass(bloom);
  composer.addPass(output);
  function resize() {
    const size = renderer.getSize(new Vector2());
    const ratio = renderer.getPixelRatio();
    composer.setPixelRatio(ratio);
    composer.setSize(size.x, size.y);
    bloom.setSize(
      Math.max(1, Math.floor((size.x * ratio) / 2)),
      Math.max(1, Math.floor((size.y * ratio) / 2)),
    );
    // Composer sizes every pass; override only AO, keeping beauty/output sharp.
    ao.setSize(
      Math.max(1, Math.floor((size.x * ratio) / 2)),
      Math.max(1, Math.floor((size.y * ratio) / 2)),
    );
  }
  resize();
  return {
    resize,
    setNight(on: boolean) {
      bloom.enabled = on;
    },
    render() {
      // Near plane and view offsets change with camera composition.
      ao.saoMaterial.uniforms.cameraInverseProjectionMatrix.value.copy(
        camera.projectionMatrixInverse,
      );
      const shadowUpdate = renderer.shadowMap.autoUpdate;
      beauty.render(
        renderer,
        composer.writeBuffer,
        composer.readBuffer,
        0,
        false,
      );
      const depth = composer.readBuffer.depthTexture;
      ao.saoMaterial.uniforms.tDepth.value = depth;
      ao.vBlurMaterial.uniforms.tDepth.value = depth;
      ao.hBlurMaterial.uniforms.tDepth.value = depth;
      // RenderPass above updates shadows once; SAO reuses beauty's resolved depth.
      renderer.setRenderTarget(null);
      renderer.shadowMap.autoUpdate = false;
      beauty.enabled = false;
      try {
        composer.render();
      } finally {
        beauty.enabled = true;
        renderer.shadowMap.autoUpdate = shadowUpdate;
      }
    },
    dispose() {
      beauty.dispose();
      ao.dispose();
      bloom.dispose();
      output.dispose();
      depthTexture.dispose();
      composer.renderTarget1.depthTexture?.dispose();
      composer.renderTarget2.depthTexture?.dispose();
      composer.dispose();
    },
  };
}
