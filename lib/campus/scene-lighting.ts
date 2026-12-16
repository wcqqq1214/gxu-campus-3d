import * as THREE from 'three';
import { LIGHTING } from './lighting.ts';
import { ShadowFrustum } from './shadow-frustum.ts';
import type { Preset } from './types';

/** The exposure and cached shadow atlas are shared by every time preset. */
export function campusRenderer() {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: false,
    powerPreference: 'high-performance',
    preserveDrawingBuffer: false,
  });
  renderer.debug.checkShaderErrors = import.meta.env.DEV;
  renderer.info.autoReset = false;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  return renderer;
}

/** Keep the key light, bounce and shadow camera in the same lighting rig. */
export function createSceneLighting(
  scene: THREE.Scene,
  renderer: THREE.WebGLRenderer,
) {
  const base = LIGHTING.day;
  const sun = new THREE.DirectionalLight(base.sun, base.power);
  const ambient = new THREE.HemisphereLight(
    base.skyLight,
    base.bounce,
    base.hemisphere,
  );
  const fill = new THREE.DirectionalLight(base.fill, base.fillPower);
  const volume = new ShadowFrustum();
  sun.position.set(...base.direction);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00008;
  sun.shadow.normalBias = 0.18;
  fill.position.set(1000, 600, -700);
  scene.add(ambient, sun, sun.target, fill);
  return {
    // Only the frame refreshing the cached depth map needs off-screen trees.
    casterFrustum() {
      if (!renderer.shadowMap.enabled || !renderer.shadowMap.needsUpdate)
        return;
      sun.updateMatrixWorld();
      sun.target.updateMatrixWorld();
      sun.shadow.updateMatrices(sun);
      return sun.shadow.getFrustum();
    },
    setShadows(enabled: boolean) {
      renderer.shadowMap.enabled = enabled;
      sun.castShadow = enabled;
      if (!enabled) {
        sun.shadow.dispose();
        sun.shadow.map = null;
        sun.shadow.mapPass = null;
      }
    },
    setPreset(preset: Preset) {
      // Only fit() moves the sun. Reapplying a preset must preserve the
      // target-relative position even when the cached frustum is reused.
      const light = LIGHTING[preset];
      sun.color.set(light.sun);
      sun.intensity = light.power;
      ambient.color.set(light.skyLight);
      ambient.groundColor.set(light.bounce);
      ambient.intensity = light.hemisphere;
      fill.color.set(light.fill);
      fill.intensity = light.fillPower;
      scene.environmentIntensity = light.environment;
      renderer.toneMappingExposure = light.exposure;
    },
    fit(target: THREE.Vector3, distance: number, preset: Preset) {
      if (volume.fit(sun, target, distance, preset))
        renderer.shadowMap.needsUpdate = true;
    },
  };
}
