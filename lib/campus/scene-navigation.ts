import { Vector3, type PerspectiveCamera } from 'three';
import type { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import {
  dollyAlongView,
  groundDistance,
  keyboardPan,
  liftAboveGround,
  safeTravel,
  MIN_ORBIT_DISTANCE,
} from './map-navigation.ts';

import type { NavigationGround } from './navigation-ground';

const directions = new Map<string, [number, number]>([
  ['w', [0, 1]],
  ['arrowup', [0, 1]],
  ['s', [0, -1]],
  ['arrowdown', [0, -1]],
  ['a', [-1, 0]],
  ['arrowleft', [-1, 0]],
  ['d', [1, 0]],
  ['arrowright', [1, 0]],
]);

export function bindMapNavigation(
  canvas: HTMLCanvasElement,
  camera: PerspectiveCamera,
  controls: OrbitControls,
  terrain: NavigationGround,
  subjectDistance: (direction: Vector3, far: number) => number | undefined,
  interact: () => void,
  overview: () => void,
  signal: AbortSignal,
) {
  const position = camera.position,
    target = controls.target;
  const keys = new Set<string>();
  let lastKeyTime = 0;
  let subject = false;
  const previousEye = new Vector3();
  let previousRadius = 0;
  let dragging = false;
  let panOrigin: Vector3 | null = null;

  function recordDragPose() {
    (panOrigin ??= new Vector3()).copy(target);
    previousEye.copy(position);
    previousRadius = position.distanceTo(target);
  }

  // OrbitControls keeps drag inertia after pointerup. Discard it at the current
  // pose when switching inputs so a pan or dolly starts on its requested axis.
  function stopDragInertia() {
    if (!panOrigin) return;
    panOrigin = null;
    const eye = position.clone(),
      pivot = target.clone();
    controls.enableDamping = false;
    controls.update();
    position.copy(eye);
    target.copy(pivot);
    controls.update();
    controls.enableDamping = true;
  }

  function zoom(scale: number) {
    interact();
    stopDragInertia();
    liftAboveGround(position, terrain, target);
    subject = dollyAlongView(position, target, scale, terrain, subject);
    controls.update();
    if (dragging) recordDragPose();
  }

  function moveKeys(time: number) {
    if (!keys.size) return;
    const dt = Math.min(0.1, Math.max(0, time - lastKeyTime) / 1000);
    lastKeyTime = Math.max(time, lastKeyTime);
    let right = 0,
      ahead = 0;
    for (const key of keys) {
      const [x, z] = directions.get(key)!;
      right += x;
      ahead += z;
    }
    if ((!right && !ahead) || !dt) return;
    stopDragInertia();
    subject = false;
    liftAboveGround(position, terrain, target);
    keyboardPan(position, target, right, ahead, dt, terrain);
    if (dragging) recordDragPose();
  }

  canvas.addEventListener(
    'keydown',
    (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
      const key = e.key.toLowerCase();
      if (directions.has(key)) {
        e.preventDefault();
        if (keys.has(key)) return;
        interact();
        const now = performance.now();
        if (keys.size) moveKeys(now);
        else lastKeyTime = now - 1000 / 60;
        keys.add(key);
        moveKeys(now);
      } else if (['+', '=', '-', 'home'].includes(key)) {
        e.preventDefault();
        if (key === 'home') {
          interact();
          overview();
        } else zoom(key === '-' ? 1 / 0.75 : 0.75);
      }
    },
    { signal },
  );
  canvas.addEventListener(
    'keyup',
    (e) => {
      const key = e.key.toLowerCase();
      if (!keys.has(key)) return;
      moveKeys(performance.now());
      keys.delete(key);
    },
    { signal },
  );
  const stopKeys = () => keys.clear();
  canvas.addEventListener('blur', stopKeys, { signal });
  window.addEventListener('blur', stopKeys, { signal });
  document.addEventListener('visibilitychange', stopKeys, { signal });

  // Consume the native or overlay-forwarded wheel before OrbitControls applies a second dolly.
  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();
      const unit =
        e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? canvas.clientHeight : 1;
      const delta = e.deltaY * unit * (e.ctrlKey ? 10 : 1);
      if (delta) zoom(Math.exp(Math.max(-2, Math.min(2, delta * 0.00052))));
    },
    { capture: true, passive: false, signal },
  );

  canvas.addEventListener(
    'pointerdown',
    (e) => {
      canvas.focus({ preventScroll: true });
      if (e.isPrimary) stopDragInertia();
      // A pan must start at the existing radius. Re-anchor only for a free orbit.
      if (
        subject ||
        !e.isPrimary ||
        e.button !== 0 ||
        e.ctrlKey ||
        e.shiftKey ||
        e.metaKey
      )
        return;
      const forward = target.clone().sub(position).normalize();
      const ground = groundDistance(position, forward, terrain);
      const hit = subjectDistance(forward, ground);
      target
        .copy(position)
        .addScaledVector(
          forward,
          Math.max(MIN_ORBIT_DISTANCE, Math.min(hit ?? ground, ground)),
        );
    },
    { capture: true, signal },
  );
  controls.addEventListener('start', () => {
    interact();
    dragging = true;
    recordDragPose();
  });
  controls.addEventListener('end', () => {
    dragging = false;
  });
  controls.addEventListener('change', () => {
    if (!panOrigin) return;
    const dx = target.x - panOrigin.x,
      dz = target.z - panOrigin.z;
    if (Math.abs(dx) + Math.abs(dz) > 1e-9) {
      subject = false;
      const grade =
        terrain.heightAt(position.x, position.z) -
        terrain.heightAt(position.x - dx, position.z - dz);
      position.y += grade;
      target.y += grade;
    }
    // Native middle-drag and two-finger pinch also dolly, sometimes during a pan.
    if (Math.abs(position.distanceTo(target) - previousRadius) > 1e-6) {
      const start = previousEye.clone().add(target.clone().sub(panOrigin));
      const travel = position.clone().sub(start);
      const length = travel.length();
      if (length > 0)
        position
          .copy(start)
          .addScaledVector(
            travel.normalize(),
            safeTravel(start, travel, length, terrain),
          );
    }
    liftAboveGround(position, terrain, target);
    recordDragPose();
  });
  return {
    get subjectPivot() {
      return subject;
    },
    zoom,
    moveKeys,
    reset(keepSubject: boolean) {
      stopDragInertia();
      subject = keepSubject;
      stopKeys();
    },
  };
}
