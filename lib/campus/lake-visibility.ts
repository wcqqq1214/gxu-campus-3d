import {
  Vector3,
  Matrix4,
  type WebGLRenderTarget,
  LessEqualDepth,
  Mesh,
  DoubleSide,
  MeshStandardMaterial,
  InstancedMesh,
  BatchedMesh,
  SkinnedMesh,
  BufferAttribute,
  type BufferGeometry,
  type PerspectiveCamera,
  type Object3D,
  type Frustum,
  type Triangle,
  type Box3,
} from 'three';

interface Panel {
  x: number;
  z: number;
  u: number;
  v: number;
  width: number;
  bottom: number;
  top: number;
}
const panels = new WeakMap<BufferGeometry, Panel[]>();
const identity = new Matrix4();

// Recover only rectangular pairs of actual opaque triangles with a shared
// diagonal. An outline or a box would close gateways and gaps between wings.
function wallPanels(geometry: BufferGeometry) {
  const cached = panels.get(geometry);
  if (cached) return cached;
  const out: Panel[] = [];
  panels.set(geometry, out);
  const indexBuffer = geometry.index,
    positions = geometry.getAttribute('position');
  if (!positions || !indexBuffer) return out;
  const idxArr = indexBuffer.array;
  const idxCount = indexBuffer.count;
  const posArr =
    positions instanceof BufferAttribute && positions.itemSize === 3
      ? positions.array
      : null;
  const vertCount = positions.count;
  // Record which end of the diagonal belongs to the horizontal
  // edge. The complementary triangle has that edge at the other end.
  const pending = new Map<number, number>();
  for (let i = 0; i < idxCount; i += 3) {
    const a = idxArr[i],
      b = idxArr[i + 1],
      c = idxArr[i + 2];
    const ya = posArr ? posArr[a * 3 + 1] : positions.getY(a);
    const yb = posArr ? posArr[b * 3 + 1] : positions.getY(b);
    const yc = posArr ? posArr[c * 3 + 1] : positions.getY(c);
    if (ya === yb) pair(a, b, c, ya, yc);
    else if (yb === yc) pair(b, c, a, yb, ya);
    else if (yc === ya) pair(c, a, b, yc, yb);
  }
  function pair(a: number, b: number, c: number, y: number, h: number) {
    if (Math.abs(y - h) < 2.5) return;
    const x = posArr ? posArr[c * 3] : positions.getX(c),
      z = posArr ? posArr[c * 3 + 2] : positions.getZ(c);
    const ax0 = posArr ? posArr[a * 3] : positions.getX(a),
      az0 = posArr ? posArr[a * 3 + 2] : positions.getZ(a);
    if (ax0 === x && az0 === z) a = b;
    else {
      const bx0 = posArr ? posArr[b * 3] : positions.getX(b),
        bz0 = posArr ? posArr[b * 3 + 2] : positions.getZ(b);
      if (bx0 !== x || bz0 !== z) return;
    }
    const dx = (posArr ? posArr[a * 3] : positions.getX(a)) - x,
      dz = (posArr ? posArr[a * 3 + 2] : positions.getZ(a)) - z;
    if (dx * dx + dz * dz < 36) return;
    const key = (a < c ? a : c) * vertCount + (a > c ? a : c);
    if (pending.get(key) !== c) {
      pending.set(key, a);
      return;
    }
    const width = Math.sqrt(dx * dx + dz * dz);
    out.push({
      x,
      z,
      u: dx / width,
      v: dz / width,
      width,
      bottom: Math.min(y, h),
      top: Math.max(y, h),
    });
  }
  return out;
}

// Once the opaque detail has been partitioned, triangles from the same
// wall can be in different tiles and no longer share a diagonal index.
// Cache the unsplit panels, not the much larger original geometry.
const staticWalls = new WeakMap<
  BatchedMesh,
  { count: number; panels: Panel[] }
>();
export function registerWallTiles(
  batch: BatchedMesh,
  original: BufferGeometry,
) {
  const panels = wallPanels(original);
  if (panels.length)
    staticWalls.set(batch, { count: batch.instanceCount, panels });
}
const tileMatrix = new Matrix4();
function activePanels(mesh: Mesh) {
  if (!(mesh instanceof BatchedMesh)) return wallPanels(mesh.geometry);
  const info = staticWalls.get(mesh);
  if (!info || info.count !== mesh.instanceCount) return [];
  // A streaming or transformed instance can leave a gap. Only the
  // complete set of stationary tiles can stand in for the original.
  for (let i = 0; i < info.count; i++) {
    if (
      !mesh.getVisibleAt(i) ||
      !mesh.getMatrixAt(i, tileMatrix).equals(identity)
    )
      return [];
  }
  return info.panels;
}

const border = 0.025;
// If every corner of a convex water polygon projects inside the same
// opaque panel, all rays through its interior also meet that panel first.
function behind(panel: Panel, eye: Vector3, points: Vector3[]) {
  const { x, z, u, v, bottom, top, width } = panel;
  const ex = eye.x - x,
    ez = eye.z - z;
  const along = ex * u + ez * v,
    d = ex * v - ez * u;
  for (const p of points) {
    const ax = p.x - eye.x,
      az = p.z - eye.z;
    const t = d / (az * u - ax * v);
    if (!(t > 0 && t < 0.999)) return false;
    const h = eye.y + (p.y - eye.y) * t;
    if (h < bottom + border || h > top - border) return false;
    const s = along + t * (ax * u + az * v);
    if (s < border || s > width - border) return false;
  }
  return true;
}

function visiblePanels(
  root: Object3D | undefined,
  camera: PerspectiveCamera,
  frustum: Frustum,
) {
  // Exclude panels crossing the camera's near clipping plane.
  const near = frustum.planes[5];
  const candidates: Panel[] = [];
  root?.traverseVisible((o) => {
    if (
      !(o instanceof Mesh) ||
      o instanceof InstancedMesh ||
      o instanceof SkinnedMesh ||
      !o.layers.test(camera.layers) ||
      !o.matrixWorld.equals(identity)
    )
      return;
    const m = o.material,
      g = o.geometry as BufferGeometry;
    if (
      !(m instanceof MeshStandardMaterial) ||
      !m.visible ||
      m.transparent ||
      m.opacity !== 1 ||
      m.side !== DoubleSide ||
      m.alphaTest ||
      m.alphaMap ||
      m.name === 'treeCanopy' ||
      m.depthFunc !== LessEqualDepth ||
      m.polygonOffset ||
      m.alphaHash ||
      m.wireframe ||
      !m.depthTest ||
      !m.depthWrite ||
      m.displacementMap ||
      m.clippingPlanes?.length ||
      m.stencilWrite ||
      g.drawRange.start ||
      g.drawRange.count !== Infinity ||
      Object.keys(g.morphAttributes).length
    )
      return;
    for (const p of activePanels(o)) {
      const { x, z, u, v, width, bottom, top } = p;
      const y = near.normal.y >= 0 ? bottom : top;
      const d =
        near.normal.x * x +
        near.normal.y * y +
        near.normal.z * z +
        near.constant;
      if (
        d > border &&
        d + width * (u * near.normal.x + v * near.normal.z) > border
      )
        candidates.push(p);
    }
  });
  return candidates;
}

export interface WaterCell {
  box: Box3;
  faces: { box: Box3; triangle: Triangle }[];
}

// Keep every water fragment that could sample the mirror, even on
// sloping shoreline triangles that cannot define the reflection plane.
export function fitLakeReflection(
  target: WebGLRenderTarget,
  mirror: PerspectiveCamera,
  root: Object3D | undefined,
  camera: PerspectiveCamera,
  frustum: Frustum,
  water: WaterCell[] | { box: Box3; triangle: Triangle }[],
  level: number,
) {
  const candidates = visiblePanels(root, camera, frustum);
  const { width: w, height: h } = target;
  let minX = w,
    minY = h,
    maxX = 0,
    maxY = 0;
  const ndc = new Vector3();
  // Convex clipping adds at most two intersections per plane. Reuse
  // the two lists and intersection vertices for every face this frame.
  let points: Vector3[] = [],
    clipped: Vector3[] = [];
  const intersections: Vector3[] = [];
  function testFace({
    box,
    triangle: { a, b, c },
  }: {
    box: Box3;
    triangle: Triangle;
  }) {
    if (
      box.max.y < level - 0.13 ||
      box.min.y > level + 0.13 ||
      !frustum.intersectsBox(box)
    )
      return;
    let used = 0;
    points.length = 0;
    points.push(a, b, c);
    for (const plane of frustum.planes) {
      clipped.length = 0;
      let p = points[points.length - 1],
        d = plane.distanceToPoint(p) + 0.003;
      for (const q of points) {
        const e = plane.distanceToPoint(q) + 0.003;
        if (d * e < 0) {
          const hit = (intersections[used++] ??= new Vector3());
          clipped.push(hit.copy(p).lerp(q, d / (d - e)));
        }
        if (e >= 0) clipped.push(q);
        p = q;
        d = e;
      }
      const old = points;
      points = clipped;
      clipped = old;
      if (!points.length) break;
    }
    if (
      !points.length ||
      candidates.some((panel) => behind(panel, camera.position, points))
    )
      return;
    for (const q of points) {
      ndc.copy(q).project(camera);
      const x = w * (0.5 + 0.5 * ndc.x),
        y = h * (0.5 - 0.5 * ndc.y);
      minX = Math.min(minX, x);
      maxX = Math.max(maxX, x);
      minY = Math.min(minY, y);
      maxY = Math.max(maxY, y);
    }
  }
  for (let i = 0; i < water.length; i++) {
    const entry = water[i];
    if ('faces' in entry) {
      const box = entry.box;
      if (
        box.max.y < level - 0.13 ||
        box.min.y > level + 0.13 ||
        !frustum.intersectsBox(box)
      )
        continue;
      const faces = entry.faces;
      for (let j = 0; j < faces.length; j++) testFace(faces[j]);
    } else {
      testFace(entry);
    }
  }
  if (minX > maxX || minY > maxY) return false;
  // The strongest possible distortion in lake.ts is .127 * (.10,.26).
  // Include the outer texel for linear filtering on both sides.
  const x0 = Math.max(0, Math.floor(minX - 0.013 * w) - 2),
    y0 = Math.max(0, Math.floor(minY - 0.034 * h) - 2);
  const x1 = Math.min(w, Math.ceil(maxX + 0.013 * w) + 2),
    y1 = Math.min(h, Math.ceil(maxY + 0.034 * h) + 2);
  target.viewport.set(x0, y0, x1 - x0, y1 - y0);
  target.scissor.copy(target.viewport);
  target.scissorTest = true;
  // Change clip space and viewport together: any retained point lands
  // on precisely its original texel and keeps its oblique depth.
  const crop = new Matrix4()
    .makeScale(w / (x1 - x0), h / (y1 - y0), 1)
    .setPosition((w - x0 - x1) / (x1 - x0), (h - y0 - y1) / (y1 - y0), 0);
  mirror.projectionMatrix.premultiply(crop);
  mirror.projectionMatrixInverse.copy(mirror.projectionMatrix).invert();
  return true;
}
