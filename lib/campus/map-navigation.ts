import { Vector3 } from 'three';
import type { NavigationGround } from './navigation-ground';

export const MIN_EYE_HEIGHT = 2;
export const MIN_ORBIT_DISTANCE = 2;
export const MAX_ORBIT_DISTANCE = 18000;

// The optical axis still passes through the orbit target when the UI offsets the viewport.
export function groundDistance(
  eye: Vector3,
  forward: Vector3,
  terrain: NavigationGround,
) {
  return Math.max(
    MIN_ORBIT_DISTANCE,
    Math.min(
      MAX_ORBIT_DISTANCE,
      terrain.hitDistance(eye, forward, MAX_ORBIT_DISTANCE),
    ),
  );
}

/** Sweep the eye's clearance plane to the first terrain face, including ridges between endpoints. */
export function safeTravel(
  eye: Vector3,
  direction: Vector3,
  length: number,
  terrain: NavigationGround,
) {
  if (length <= 0) return 0;
  const foot = eye.clone();
  foot.y -= MIN_EYE_HEIGHT;
  const hit = terrain.obstructionDistance(
    foot,
    direction,
    length,
    MIN_EYE_HEIGHT,
  );
  return Math.min(length, Math.max(0, hit - 0.0001));
}

export function liftAboveGround(
  position: Vector3,
  terrain: NavigationGround,
  target?: Vector3,
  previousY = position.y,
) {
  if (
    terrain.maxElevation !== undefined &&
    position.y >= terrain.maxElevation + MIN_EYE_HEIGHT
  )
    return;
  const ground = terrain.heightAt(
    position.x,
    position.z,
    Math.max(previousY, position.y),
  );
  const lift = Math.max(0, ground + MIN_EYE_HEIGHT - position.y);
  position.y += lift;
  if (target) target.y += lift;
}

/** Sight distance to the terrain; the reference for dolly steps and speeds. */
export function sightDistance(
  position: Vector3,
  target: Vector3,
  terrain: NavigationGround,
) {
  return groundDistance(
    position,
    target.clone().sub(position).normalize(),
    terrain,
  );
}

/**
 * Moves the eye `meters` along the view axis, negative backing away, and stops
 * at the first terrain obstruction. The target stays on the ground point under
 * the view centre unless the selected subject remains within the orbit limits.
 */
export function dollyMeters(
  position: Vector3,
  target: Vector3,
  meters: number,
  terrain: NavigationGround,
  keepSubject: boolean,
) {
  const forward = target.clone().sub(position).normalize();
  const ground = groundDistance(position, forward, terrain);
  const oldRadius = position.distanceTo(target);
  // Neither direction may carry the eye past the farthest orbit distance.
  const requested = Math.max(ground - MAX_ORBIT_DISTANCE, meters);
  const sign = Math.sign(requested);
  const step =
    sign *
    safeTravel(
      position,
      forward.clone().multiplyScalar(sign),
      Math.abs(requested),
      terrain,
    );
  position.addScaledVector(forward, step);
  if (
    keepSubject &&
    oldRadius - step >= MIN_ORBIT_DISTANCE &&
    oldRadius - step <= MAX_ORBIT_DISTANCE
  )
    return true;
  target
    .copy(position)
    .addScaledVector(forward, Math.max(MIN_ORBIT_DISTANCE, ground - step));
  return false;
}

export function keyboardPan(
  position: Vector3,
  target: Vector3,
  right: number,
  ahead: number,
  seconds: number,
  terrain: NavigationGround,
) {
  const forward = target.clone().sub(position).setY(0).normalize();
  const direction = new Vector3(-forward.z, 0, forward.x)
    .multiplyScalar(right)
    .addScaledVector(forward, ahead)
    .normalize();
  const ground = terrain.heightAt(position.x, position.z, position.y);
  const speed = Math.max(4, (position.y - ground) * 0.85);
  direction.multiplyScalar(speed * seconds);
  direction.y =
    terrain.heightAt(
      position.x + direction.x,
      position.z + direction.z,
      position.y,
    ) - ground;
  position.add(direction);
  target.add(direction);
}
