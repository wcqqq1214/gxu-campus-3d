import type { DirectionalLight, Vector3 } from 'three';
import { LIGHTING } from './lighting.ts';
import type { Preset } from './types';

/** Cache only an unchanged light volume; camera rotation is not an invalidation. */
export class ShadowFrustum {
  private previous: number[] | null = null;
  private preset = '';

  changed(x: number, y: number, z: number, size: number, preset: string) {
    const next = [x, y, z, size];
    if (
      this.previous &&
      this.preset === preset &&
      next.every((v, i) => Math.abs(v - this.previous![i]) < 1e-6)
    )
      return false;
    this.previous = next;
    this.preset = preset;
    return true;
  }

  /**
   * Fits the sun's shadow camera around the orbit target, sized by viewing
   * distance. Returns whether the shadow map needs a redraw.
   */
  fit(
    sun: DirectionalLight,
    target: Vector3,
    distance: number,
    preset: Preset,
  ) {
    const size = Math.min(1700, Math.max(76, distance * 0.8));
    const t = target;
    if (!this.changed(t.x, t.y, t.z, size, preset)) return false;
    // Depth bias is a fraction of the light camera's range. A fixed 0.00012
    // detached contacts by 60 cm at ground level even with a 7 cm texel.
    // Use world-space texel footprints, allowing extra depth for low light.
    const texel = (size * 2) / sun.shadow.mapSize.x;
    const low = preset === 'evening';
    const near = 1,
      far = 5000;
    const depth = Math.min(low ? 1.25 : 0.6, texel * (low ? 1.29 : 0.395));
    sun.shadow.normalBias = Math.min(
      low ? 1.2 : 0.8,
      texel * (low ? 1.89 : 1.37),
    );
    sun.shadow.bias = -depth / (far - near);
    sun.target.position.copy(t);
    const dir = LIGHTING[preset].direction;
    sun.position.set(t.x + dir[0], t.y + dir[1], t.z + dir[2]);
    Object.assign(sun.shadow.camera, {
      left: -size,
      right: size,
      top: size,
      bottom: -size,
      near,
      far,
    });
    sun.shadow.camera.updateProjectionMatrix();
    return true;
  }
}
