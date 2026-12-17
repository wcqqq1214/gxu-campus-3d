import { Vector3, type PerspectiveCamera } from 'three';
import type { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import {
  dollyMeters,
  groundDistance,
  keyboardPan,
  liftAboveGround,
  safeTravel,
  sightDistance,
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

// Dolly speed scales with the sight distance, the way ground panning scales with
// eye height. One press travels STEP_MS of that speed, 25% closer or 33%
// farther, eased; holding the control then keeps moving at the same rate.
const ZOOM_RATE = 1.6;
const MIN_ZOOM_SPEED = 4;
const STEP_MS = 180;
// Yaw turns the view about the current pivot: one eased step, then 60°/s held.
const YAW_STEP = Math.PI / 12;
const YAW_RATE = Math.PI / 3;
// OrbitControls can move up to 1 mm between change events (squared EPS = 1e-6).
const ORBIT_CHANGE_DISTANCE = 0.001;
const UP = new Vector3(0, 1, 0);

/** 按住推进：按下先走一步缓动，按住转连续，松开只停连续。 */
type Hold = {
  dir: number;
  step: { total: number; done: number; start: number } | null;
  last: number;
};

export function bindMapNavigation(
  canvas: HTMLCanvasElement,
  camera: PerspectiveCamera,
  controls: OrbitControls,
  terrain: NavigationGround,
  subjectDistance: (direction: Vector3, far: number) => number | undefined,
  interact: () => void,
  overview: () => void,
  reduced: () => boolean,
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
  const zoomHold: Hold = { dir: 0, step: null, last: 0 };
  const yawHold: Hold = { dir: 0, step: null, last: 0 };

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

  function advance(meters: number) {
    if (!meters) return;
    liftAboveGround(position, terrain, target);
    subject = dollyMeters(position, target, meters, terrain, subject);
    if (dragging) recordDragPose();
  }

  /** A dolly that lands at once: wheel gestures. */
  function dolly(meters: number) {
    interact();
    stopDragInertia();
    advance(meters);
    controls.update();
  }

  /** Yaws about the current pivot; a positive angle turns the view left. */
  function turn(angle: number) {
    if (!angle) return;
    const offset = position.clone().sub(target).applyAxisAngle(UP, angle);
    position.copy(target).add(offset);
    liftAboveGround(position, terrain, target);
    if (dragging) recordDragPose();
  }

  // 一步未走完时再次按下，剩余量与新一步累加并重启缓动；减少动态效果时直接到位。
  function press(hold: Hold, direction: number, time: number, amount: number) {
    hold.dir = direction;
    hold.last = time - 1000 / 60;
    const pending = hold.step ? hold.step.total * (1 - hold.step.done) : 0;
    const total = pending + direction * amount;
    if (reduced()) {
      hold.step = null;
      return total;
    }
    hold.step = { total, done: 0, start: time };
    return 0;
  }

  function drive(
    hold: Hold,
    time: number,
    speed: () => number,
    apply: (amount: number) => void,
  ) {
    if (hold.step) {
      const f = Math.max(0, Math.min(1, (time - hold.step.start) / STEP_MS));
      const eased = 1 - (1 - f) ** 3;
      apply(hold.step.total * (eased - hold.step.done));
      hold.step.done = eased;
      hold.last = time;
      if (f === 1) hold.step = null;
    } else if (hold.dir) {
      const dt = Math.min(0.1, Math.max(0, time - hold.last) / 1000);
      hold.last = time;
      apply(hold.dir * speed() * dt);
    }
  }

  const zoomSpeed = () =>
    Math.max(
      MIN_ZOOM_SPEED,
      sightDistance(position, target, terrain) * ZOOM_RATE,
    );

  function zoomPress(direction: 1 | -1, time = performance.now()) {
    interact();
    stopDragInertia();
    const distance = sightDistance(position, target, terrain);
    const scale = Math.exp((ZOOM_RATE * STEP_MS) / 1000);
    const jump = press(
      zoomHold,
      direction,
      time,
      distance * (direction > 0 ? 1 - 1 / scale : scale - 1),
    );
    if (!jump) return;
    advance(jump);
    controls.update();
  }

  function zoomRelease() {
    zoomHold.dir = 0;
  }

  function yawPress(direction: 1 | -1, time = performance.now()) {
    interact();
    stopDragInertia();
    const jump = press(yawHold, direction, time, YAW_STEP);
    if (!jump) return;
    turn(jump);
    controls.update();
  }

  function step(time: number) {
    moveKeys(time);
    drive(zoomHold, time, zoomSpeed, advance);
    drive(yawHold, time, () => YAW_RATE, turn);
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
    subject = false;
    liftAboveGround(position, terrain, target);
    keyboardPan(position, target, right, ahead, dt, terrain);
    // OrbitControls still applies the drag after pointerup. Rebase its
    // terrain check so this translation is not counted as a second pan.
    if (panOrigin) recordDragPose();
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
        else {
          // Clear stale motion once when switching from an earlier gesture.
          // A held key must never consume a live drag's pending rotation.
          if (!dragging) stopDragInertia();
          // The cursor may pass over a moving label before the drag starts.
          // Let the map receive pointerdown until the last direction is up.
          canvas.dataset.panning = '';
          lastKeyTime = now - 1000 / 60;
        }
        keys.add(key);
        moveKeys(now);
      } else if (['+', '=', '-', 'home'].includes(key)) {
        e.preventDefault();
        if (key === 'home') {
          interact();
          overview();
        } else if (!e.repeat) zoomPress(key === '-' ? -1 : 1);
      } else if (key === 'q' || key === 'e') {
        e.preventDefault();
        if (!e.repeat) yawPress(key === 'q' ? 1 : -1);
      }
    },
    { signal },
  );
  canvas.addEventListener(
    'keyup',
    (e) => {
      const key = e.key.toLowerCase();
      if (keys.has(key)) {
        moveKeys(performance.now());
        keys.delete(key);
        if (!keys.size) delete canvas.dataset.panning;
      } else if (key === 'q' || key === 'e') yawHold.dir = 0;
      else if (key === '+' || key === '=' || key === '-') zoomRelease();
    },
    { signal },
  );
  const releaseInputs = () => {
    if (keys.size) delete canvas.dataset.panning;
    keys.clear();
    zoomHold.dir = 0;
    yawHold.dir = 0;
  };
  canvas.addEventListener('blur', releaseInputs, { signal });
  window.addEventListener('blur', releaseInputs, { signal });
  document.addEventListener('visibilitychange', releaseInputs, { signal });

  // Consume the native or overlay-forwarded wheel before OrbitControls applies a second dolly.
  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();
      const unit =
        e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? canvas.clientHeight : 1;
      const delta = e.deltaY * unit * (e.ctrlKey ? 10 : 1);
      if (delta)
        dolly(
          sightDistance(position, target, terrain) *
            (1 - Math.exp(Math.max(-2, Math.min(2, delta * 0.00052)))),
        );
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
        terrain.heightAt(position.x, position.z, previousEye.y) -
        terrain.heightAt(position.x - dx, position.z - dz, previousEye.y);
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
    } else if (position.y > previousEye.y && target.equals(panOrigin)) {
      const travel = position.clone().sub(previousEye);
      travel.y += ORBIT_CHANGE_DISTANCE;
      const length = travel.length();
      const hit = terrain.ceilingDistance(
        previousEye,
        travel.normalize(),
        length,
      );
      if (hit <= length) {
        // Flush pending pitch at the contact angle without advancing yaw or shrinking the orbit.
        const y =
          previousEye.y + Math.max(0, hit * travel.y - ORBIT_CHANGE_DISTANCE);
        const { minPolarAngle, minAzimuthAngle, maxAzimuthAngle } = controls;
        controls.minPolarAngle = Math.acos((y - target.y) / previousRadius);
        controls.minAzimuthAngle = controls.maxAzimuthAngle =
          controls.getAzimuthalAngle();
        stopDragInertia();
        Object.assign(controls, {
          minPolarAngle,
          minAzimuthAngle,
          maxAzimuthAngle,
        });
      }
    }
    liftAboveGround(position, terrain, target, previousEye.y);
    recordDragPose();
  });
  return {
    get subjectPivot() {
      return subject;
    },
    zoomPress,
    zoomRelease,
    step,
    reset(keepSubject: boolean) {
      stopDragInertia();
      subject = keepSubject;
      zoomHold.step = null;
      yawHold.step = null;
      releaseInputs();
    },
  };
}
