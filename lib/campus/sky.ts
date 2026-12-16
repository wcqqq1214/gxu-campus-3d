import {
  CanvasTexture,
  EquirectangularReflectionMapping,
  Fog,
  MathUtils,
  SRGBColorSpace,
} from 'three';
import { cloudField, paintClouds } from './clouds.ts';
import type { Preset } from './types';

export const SKIES = {
  morning: {
    zenith: '#86aed5',
    horizon: '#e5e7e3',
    lower: '#99a5a0',
    far: 7000,
  },
  day: { zenith: '#548bd0', horizon: '#c6ddf1', lower: '#a8ad97', far: 7800 },
  evening: {
    zenith: '#846c81',
    horizon: '#ed9965',
    lower: '#9d8e7c',
    far: 6500,
  },
  night: { zenith: '#101d32', horizon: '#344558', lower: '#1b2833', far: 5800 },
};

/** Keep the local haze band legible when fitting the campus into a narrow viewport. */
export function fogRange(
  preset: Preset,
  viewDistance: number,
  eyeHeight = Infinity,
) {
  // Desktop overview is about 3.7 km away; narrow screens need 9–11 km.
  // Compensate only the extra viewing distance, retaining the haze band's width.
  const offset = Math.max(0, viewDistance - 4000);
  // At street level the far bank and distant blocks need aerial perspective.
  // Pull the haze back continuously for both high views and long orbit radii.
  const local =
    (1 - MathUtils.smoothstep(eyeHeight, 110, 650)) *
    (1 - MathUtils.smoothstep(viewDistance, 380, 1450));
  const range = preset === 'day' ? 2950 : preset === 'night' ? 2400 : 1950;
  return {
    near: MathUtils.lerp(
      (preset === 'night' ? 2500 : 2700) + offset,
      85,
      local,
    ),
    far: MathUtils.lerp(SKIES[preset].far + offset, range, local),
  };
}

/** A small, local equirectangular sky; reused for background and reflections. */
export function createSky() {
  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = 512;
  const clouds = cloudField(canvas.width, canvas.height / 2);
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  const texture = new CanvasTexture(canvas);
  texture.mapping = EquirectangularReflectionMapping;
  texture.colorSpace = SRGBColorSpace;
  function setPreset(preset: Preset) {
    const sky = SKIES[preset];
    const gradient = context.createLinearGradient(0, 0, 0, canvas.height);
    gradient.addColorStop(0, sky.zenith);
    // Keep a blue upper sky visible in the low-angle views used by the map;
    // concentrate the warm haze within roughly 20 degrees of the horizon.
    gradient.addColorStop(preset === 'day' ? 0.415 : 0.38, sky.zenith);
    gradient.addColorStop(0.49, sky.horizon);
    gradient.addColorStop(0.51, sky.horizon);
    gradient.addColorStop(1, sky.lower);
    context.fillStyle = gradient;
    context.fillRect(0, 0, canvas.width, canvas.height);
    paintClouds(context, clouds, preset);
    // Three caches equirectangular cubemaps/PMREM by texture identity.
    // Dispose that cache before uploading a changed canvas (no network request).
    texture.dispose();
    texture.needsUpdate = true;
    const range = fogRange(preset, 0);
    return new Fog(sky.horizon, range.near, range.far);
  }
  const fog = setPreset('day');
  return { texture, fog, setPreset, dispose: () => texture.dispose() };
}
