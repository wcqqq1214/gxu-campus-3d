import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildingFootprints, type MapBuilding } from './building-footprints.ts';
import { isTap } from './math.ts';
import { navigationFootprints } from './navigation.ts';
import type { Building, Landmark, LayerKey } from './types';

/** Building geometry shared by pick targets and selection outlines. */
export function footprintGeometry(b: MapBuilding) {
  const parts = buildingFootprints(b).map(({ polygons, height, roofOnly }) => {
    const groupShapes = polygons.map((poly) => {
      const s = new THREE.Shape(
        poly[0].map((v) => new THREE.Vector2(v[0], v[1])),
      );
      for (const ring of poly.slice(1))
        s.holes.push(
          new THREE.Path(ring.map((v) => new THREE.Vector2(v[0], v[1]))),
        );
      return s;
    });
    if (roofOnly) {
      // The projection gives us a roof surface. Only the architectural shell supplies walls.
      const roof = new THREE.ShapeGeometry(groupShapes);
      const surface = roof.toNonIndexed().translate(0, 0, height);
      roof.dispose();
      return surface;
    }
    return new THREE.ExtrudeGeometry(groupShapes, {
      depth: height,
      bevelEnabled: false,
      steps: 1,
    });
  });
  if (parts.length === 1) return parts[0].rotateX(-Math.PI / 2);
  const geometry = mergeGeometries(parts)!;
  for (const part of parts) part.dispose();
  return geometry.rotateX(-Math.PI / 2);
}

export function footprintMesh(b: MapBuilding & Pick<Building, 'elevation'>) {
  const mesh = new THREE.Mesh(
    footprintGeometry(b),
    new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }),
  );
  mesh.position.y = b.elevation;
  mesh.updateMatrixWorld();
  return mesh;
}

/**
 * Mouse hover and tap selection on the canvas. Only curated places participate;
 * hidden layers are not pickable.
 */
export function createScenePicking({
  canvas,
  camera,
  buildings,
  landmarks,
  layers,
  moving,
  onHover,
  onPick,
}: {
  canvas: HTMLCanvasElement;
  camera: THREE.Camera;
  buildings: Building[];
  landmarks: Landmark[];
  layers: Record<LayerKey, boolean>;
  /** Hover picking pauses during camera flights. */
  moving: () => boolean;
  onHover: (id: string | null) => void;
  onPick: (id: string) => void;
}) {
  const proxies: THREE.Mesh[] = [];
  let proxiesReady = false;
  function ensurePickProxies() {
    if (proxiesReady) return;
    for (const b of navigationFootprints(buildings, landmarks)) {
      const mesh = footprintMesh(b);
      mesh.geometry.computeBoundingBox();
      mesh.geometry.computeBoundingSphere();
      mesh.matrixAutoUpdate = false;
      mesh.matrixWorldAutoUpdate = false;
      mesh.userData = { id: b.landmark, layer: b.layer };
      proxies.push(mesh);
    }
    proxiesReady = true;
  }
  function pickTargets() {
    ensurePickProxies();
    return proxies.filter((p) => layers[p.userData.layer as LayerKey]);
  }
  let canvasRect = canvas.getBoundingClientRect();
  const refreshRect = () => {
    canvasRect = canvas.getBoundingClientRect();
  };
  const rectObserver = new ResizeObserver(refreshRect);
  rectObserver.observe(canvas);
  window.addEventListener('resize', refreshRect, { passive: true });
  window.addEventListener('scroll', refreshRect, { passive: true });
  let disposed = false;
  let idleHandle: number | undefined;
  let idleKind: 'idle' | 'timeout' | undefined;
  const idleWin = window as Window & {
    requestIdleCallback?: (
      cb: () => void,
      opts?: { timeout: number },
    ) => number;
    cancelIdleCallback?: (handle: number) => void;
  };
  if (idleWin.requestIdleCallback) {
    idleKind = 'idle';
    idleHandle = idleWin.requestIdleCallback(
      () => {
        if (!disposed) ensurePickProxies();
      },
      { timeout: 1500 },
    );
  } else {
    idleKind = 'timeout';
    idleHandle = window.setTimeout(() => {
      if (!disposed) ensurePickProxies();
    }, 1200);
  }
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  function pick(clientX: number, clientY: number) {
    const rect =
      canvasRect.width > 0 && canvasRect.height > 0
        ? canvasRect
        : (canvasRect = canvas.getBoundingClientRect());
    if (rect.width === 0 || rect.height === 0) return undefined;
    pointer.set(
      ((clientX - rect.left) / rect.width) * 2 - 1,
      (-(clientY - rect.top) / rect.height) * 2 + 1,
    );
    raycaster.setFromCamera(pointer, camera);
    return raycaster.intersectObjects(pickTargets(), false)[0]?.object
      .userData as { id: string } | undefined;
  }
  let hoverFrame = 0;
  let hoverPoint: { x: number; y: number } | null = null;
  function clearHover() {
    canvas.style.cursor = '';
    onHover(null);
  }
  function updatePointerHover() {
    hoverFrame = 0;
    if (!hoverPoint || moving() || downPointers > 0) return;
    const hit = pick(hoverPoint.x, hoverPoint.y);
    onHover(hit?.id ?? null);
    canvas.style.cursor = hit ? 'pointer' : '';
  }
  let down = { x: 0, y: 0, time: 0 };
  let maxTravel = 0;
  let downPointers = 0;
  function onDown(e: PointerEvent) {
    downPointers++;
    down = { x: e.clientX, y: e.clientY, time: performance.now() };
    maxTravel = downPointers > 1 ? 999 : 0;
  }
  function onMove(e: PointerEvent) {
    maxTravel = Math.max(
      maxTravel,
      Math.hypot(e.clientX - down.x, e.clientY - down.y),
    );
    if (e.pointerType !== 'mouse' || e.buttons) {
      clearHover();
      return;
    }
    hoverPoint = { x: e.clientX, y: e.clientY };
    if (!hoverFrame) hoverFrame = requestAnimationFrame(updatePointerHover);
  }
  function onLeave() {
    hoverPoint = null;
    clearHover();
  }
  function onUp(e: PointerEvent) {
    if (e.button !== 0) {
      downPointers = Math.max(0, downPointers - 1);
      return;
    }
    downPointers = Math.max(0, downPointers - 1);
    if (
      !isTap(
        down,
        { x: e.clientX, y: e.clientY, time: performance.now() },
        maxTravel,
      )
    )
      return;
    const hit = pick(e.clientX, e.clientY);
    clearHover();
    if (hit) onPick(hit.id);
  }
  function onCancel() {
    downPointers = 0;
    maxTravel = 999;
  }
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onCancel);
  canvas.addEventListener('pointerleave', onLeave);
  return {
    clearHover,
    dispose() {
      disposed = true;
      if (idleHandle !== undefined) {
        if (idleKind === 'idle') idleWin.cancelIdleCallback?.(idleHandle);
        else window.clearTimeout(idleHandle);
      }
      rectObserver.disconnect();
      window.removeEventListener('resize', refreshRect);
      window.removeEventListener('scroll', refreshRect);
      canvas.removeEventListener('pointerdown', onDown);
      canvas.removeEventListener('pointermove', onMove);
      canvas.removeEventListener('pointerup', onUp);
      canvas.removeEventListener('pointercancel', onCancel);
      canvas.removeEventListener('pointerleave', onLeave);
      cancelAnimationFrame(hoverFrame);
      for (const p of proxies) {
        p.geometry.dispose();
        (p.material as THREE.Material).dispose();
      }
    },
  };
}

/**
 * Wheel gestures over map overlays zoom the map, except inside scrollable
 * menus and dialogs. Returns the listener's cleanup.
 */
export function forwardOverlayWheel(
  overlay: HTMLElement,
  canvas: HTMLCanvasElement,
) {
  function onWheel(event: WheelEvent) {
    if (event.target === canvas || event.defaultPrevented) return;
    if (!(event.target instanceof Element)) return;
    // Scrollable menus keep their wheel gestures; other overlays zoom the map.
    for (let el: Element | null = event.target; el; el = el.parentElement) {
      const style = getComputedStyle(el);
      if (
        (/(auto|scroll)/.test(style.overflowY) &&
          el.scrollHeight > el.clientHeight) ||
        (/(auto|scroll)/.test(style.overflowX) &&
          el.scrollWidth > el.clientWidth) ||
        el.matches('[role="dialog"], dialog')
      )
        return;
      if (el === overlay) break;
    }
    // Retain wheel units, cursor position and pinch modifiers for OrbitControls.
    if (!canvas.dispatchEvent(new WheelEvent('wheel', event)))
      event.preventDefault();
  }
  overlay.addEventListener('wheel', onWheel, { passive: false });
  return () => overlay.removeEventListener('wheel', onWheel);
}
