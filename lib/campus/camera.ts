import {
  Box3,
  Sphere,
  Vector3,
  type Object3D,
  type PerspectiveCamera,
} from 'three';
import type { Building, Landmark, LandmarkView, ViewportFrame } from './types';

function photoZoom(frame: ViewportFrame, height: number) {
  return Math.min(1, frame.height / height, frame.width / (1.5 * height));
}

/** Preserve the central 3:2 area of a saved 16:9 shot without moving the eye.
 * The rest of the map retains its usual field of view and off-centre projection. */
export function composeProjection(
  camera: PerspectiveCamera,
  frame: ViewportFrame,
  width: number,
  height: number,
  fixedEye: boolean,
) {
  camera.zoom = fixedEye ? photoZoom(frame, height) : 1;
  camera.setViewOffset(
    width,
    height,
    width / 2 - (frame.left + frame.width / 2),
    height / 2 - (frame.top + frame.height / 2),
    width,
    height,
  );
}

/** Adapt a shared view to the usable part of the map. Moving the eye
 * backwards to fit a narrow screen can cross a building on the opposite
 * side of a street. Keep the saved perspective and change the lens only. */
export function frameSharedCamera(
  camera: PerspectiveCamera,
  frame: ViewportFrame,
  height: number,
  target: Vector3,
  eye: Vector3,
  span: number,
  minDistance: number,
  maxDistance: number,
) {
  const offset = eye.clone().sub(target).clampLength(minDistance, maxDistance);
  camera.position.copy(target).add(offset);
  const usable = Math.min(frame.width, frame.height) / Math.max(1, height);
  const tangent = Math.tan((camera.fov * Math.PI) / 360);
  // Bound hand-edited spans to 1.5 times the nominal half-span or a 4x crop.
  const zoom = (offset.length() * usable * tangent) / span;
  camera.zoom = usable > 0 ? Math.max(usable / 1.5, Math.min(4, zoom)) : 1;
  camera.updateProjectionMatrix();
}

/** Opt-in measurement mode: retain a shared pose when starting an orbit. */
export function benchmarkOrbitEnabled(search: string) {
  const params = new URLSearchParams(search);
  return params.has('debug') && params.get('benchmark') === 'fixed-orbit';
}

/** WGS84 bearings: north is -Z, east is +X in the web scene. */
export function landmarkDirection(
  place: Landmark,
  view: LandmarkView,
  architecture?: Building['architecture'],
) {
  const bearing = architecture
    ? (place.id === 'huicui' ? 0 : Math.PI) - architecture.angle
    : ((place.frontBearing ?? 180) * Math.PI) / 180;
  if (view === 'top') return new Vector3(0, 1, 0.025).normalize();
  if (view === 'oblique')
    return new Vector3(...(place.cameraOffset ?? [-0.5, 0.66, 1])).normalize();
  if (['east-gate', 'new-east-gate'].includes(place.id) && view === 'entrance')
    return new Vector3(Math.sin(bearing), 0.12, -Math.cos(bearing)).normalize();
  const reverse = view === 'back' || view === 'rear-entrance' ? -1 : 1;
  return new Vector3(
    Math.sin(bearing) * reverse,
    view === 'entrance' || view === 'rear-entrance'
      ? place.placeKind === 'bridge'
        ? 0.09
        : 0.48
      : 0.32,
    -Math.cos(bearing) * reverse,
  ).normalize();
}

/** Fit all eight corners into the unobscured portion of a perspective viewport. */
export function fitBox(
  box: Box3,
  direction: Vector3,
  frame: ViewportFrame,
  viewport: { width: number; height: number },
  fov = 41,
) {
  return fitPoints(boxCorners(box), direction, frame, viewport, fov);
}

function boxCorners(box: Box3) {
  return [box.min.x, box.max.x].flatMap((x) =>
    [box.min.y, box.max.y].flatMap((y) =>
      [box.min.z, box.max.z].map((z) => new Vector3(x, y, z)),
    ),
  );
}

/** Preserve the irregular campus outline and every roof, without fitting empty corners. */
export function campusOverviewPoints(
  rings: number[][][],
  buildings: Building[],
  landmarks: Landmark[],
) {
  return [
    ...rings.flat().map(([x, y, elevation]) => new Vector3(x, elevation, -y)),
    ...buildings.flatMap((b) =>
      boxCorners(
        new Box3(
          new Vector3(b.bounds[0], b.elevation, -b.bounds[3]),
          new Vector3(b.bounds[2], b.elevation + b.height + 10, -b.bounds[1]),
        ),
      ),
    ),
    ...landmarks.flatMap((l) => boxCorners(landmarkBox(l))),
  ];
}

export function fitPoints(
  points: Vector3[],
  direction: Vector3,
  frame: ViewportFrame,
  viewport: { width: number; height: number },
  fov = 41,
) {
  const target = new Box3().setFromPoints(points).getCenter(new Vector3());
  const back = direction.clone().normalize();
  const right = new Vector3()
    .crossVectors(new Vector3(0, 1, 0), back)
    .normalize();
  const up = new Vector3().crossVectors(back, right).normalize();
  const tanY = Math.tan((fov * Math.PI) / 360);
  const usableX =
    ((tanY * (viewport.width / viewport.height) * frame.width) /
      viewport.width) *
    0.86;
  const usableY = ((tanY * frame.height) / viewport.height) * 0.86;
  let distance = 18;
  for (const point of points) {
    const relative = point.clone().sub(target);
    distance = Math.max(
      distance,
      relative.dot(back) + Math.abs(relative.dot(right)) / usableX,
      relative.dot(back) + Math.abs(relative.dot(up)) / usableY,
    );
  }
  return { target, position: target.clone().addScaledVector(back, distance) };
}

export function landmarkBox(place: Landmark) {
  const site = place.siteBoundsOffset?.map((v, i) => v + place.center[i % 2]);
  const [x0, y0, x1, y1] = site
    ? [
        Math.min(site[0], place.bounds[0]),
        Math.min(site[1], place.bounds[1]),
        Math.max(site[2], place.bounds[2]),
        Math.max(site[3], place.bounds[3]),
      ]
    : place.bounds;
  return new Box3(
    new Vector3(x0 - 3, place.elevation - 0.5, -y1 - 3),
    new Vector3(x1 + 3, place.elevation + place.height + 3, -y0 + 3),
  );
}

/** Follow the curved ramp so a narrow viewport cannot put the eye behind its wall. */
export function bridgeEntrancePose(
  place: Landmark,
  pose: { target: Vector3; position: Vector3 },
) {
  if (place.placeKind !== 'bridge' || !place.approachPath) return pose;
  const intended = pose.position.clone();
  if (intended.distanceTo(pose.target) < 30)
    intended
      .copy(pose.target)
      .addScaledVector(pose.position.clone().sub(pose.target).normalize(), 30);
  let nearest = Infinity;
  const position = intended.clone();
  const path = place.approachPath;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1],
      b = path[i];
    const dx = b[0] - a[0],
      dy = b[1] - a[1];
    const lengthSq = dx * dx + dy * dy;
    if (!lengthSq) continue;
    const t = Math.max(
      0,
      Math.min(
        1,
        ((intended.x - a[0]) * dx + (-intended.z - a[1]) * dy) / lengthSq,
      ),
    );
    const x = a[0] + dx * t,
      y = a[1] + dy * t;
    const distance = Math.hypot(intended.x - x, intended.z + y);
    if (distance >= nearest) continue;
    nearest = distance;
    position.set(x, Math.max(intended.y, a[2] + (b[2] - a[2]) * t + 2.2), -y);
  }
  // Keep the pose within OrbitControls' 85.5 degree polar limit.
  position.y = Math.max(
    position.y,
    pose.target.y +
      0.08 * Math.hypot(position.x - pose.target.x, position.z - pose.target.z),
  );
  return { target: pose.target, position };
}

/** Entrance crops use the modeled front axis; the full-building views retain the entire box. */
export function entranceBox(
  place: Landmark,
  box: Box3,
  rear: boolean,
  architecture?: Building['architecture'],
) {
  if (place.id === 'east-gate' && !rear) {
    // Frame the three street-facing openings together, including the upper cornice.
    const [west, south, east, north] = place.bounds;
    return new Box3(
      new Vector3(west, place.elevation, -north),
      new Vector3(east, place.elevation + place.height + 0.3, -south),
    );
  }
  if (place.id === 'new-east-gate' && !rear) {
    // Keep both short enclosure edges, the tower and pedestrian canopy together.
    // The generic entrance crop moves out into the road and fits too much sky.
    return new Box3().setFromCenterAndSize(
      new Vector3(
        place.center[0] + 0.55,
        place.elevation + 5.3,
        -place.center[1] - 2.25,
      ),
      new Vector3(21.3, 11.4, 13),
    );
  }
  if (place.id === 'east-campus-north-gate') {
    // The long road apron belongs in the full view, not the architectural close-up.
    return new Box3().setFromCenterAndSize(
      new Vector3(place.center[0], place.elevation + 1.75, -place.center[1]),
      new Vector3(8.4, 4.2, 3.4),
    );
  }
  if (place.id === 'huicui' && architecture && !rear) {
    const { origin, angle } = architecture;
    const localY = 34;
    return new Box3().setFromCenterAndSize(
      new Vector3(
        origin[0] - Math.sin(angle) * localY,
        place.elevation + 3,
        -(origin[1] + Math.cos(angle) * localY),
      ),
      new Vector3(22, 8, 10),
    );
  }
  if (place.id === 'teaching-six' && architecture) {
    const { origin, angle } = architecture;
    const y = rear ? 30 : -30;
    return new Box3().setFromCenterAndSize(
      new Vector3(
        origin[0] - Math.sin(angle) * y,
        place.elevation + 3,
        -(origin[1] + Math.cos(angle) * y),
      ),
      new Vector3(34, 9, 13),
    );
  }
  if (place.id === 'teaching-ten' && architecture) {
    const { origin, angle } = architecture;
    const localY = -19.4;
    return new Box3().setFromCenterAndSize(
      new Vector3(
        origin[0] - Math.sin(angle) * localY,
        place.elevation + 3.5,
        -(origin[1] + Math.cos(angle) * localY),
      ),
      new Vector3(18, 8, 13),
    );
  }
  if (place.placeKind === 'sculpture') {
    // Include the measured height above the island, with margin around all three feet.
    const base = place.islandElevation ?? place.elevation;
    return new Box3().setFromCenterAndSize(
      new Vector3(place.center[0], base + place.height * 0.5, -place.center[1]),
      new Vector3(11.2, place.height + 1.1, 9.4),
    );
  }
  if (place.placeKind === 'bridge') {
    const forward = landmarkDirection(place, 'front').setY(0).normalize();
    // Crop the opening rather than an 18 m cube. A deep cube pushes a portrait
    // camera beyond the curved ramp, where the retaining wall obscures the view.
    return new Box3().setFromCenterAndSize(
      new Vector3(place.center[0], place.elevation + 2.7, -place.center[1]),
      new Vector3(
        Math.abs(forward.z) * 8 + Math.abs(forward.x) * 2,
        5,
        Math.abs(forward.x) * 8 + Math.abs(forward.z) * 2,
      ),
    );
  }
  const forward = landmarkDirection(
    place,
    rear ? 'back' : 'front',
    architecture,
  )
    .setY(0)
    .normalize();
  const center = box.getCenter(new Vector3());
  const size = box.getSize(new Vector3());
  const reach = Math.min(
    Math.abs(forward.x) > 0.001 ? size.x / 2 / Math.abs(forward.x) : Infinity,
    Math.abs(forward.z) > 0.001 ? size.z / 2 / Math.abs(forward.z) : Infinity,
  );
  center.addScaledVector(forward, reach * 0.9);
  center.y = place.elevation + Math.min(6, place.height * 0.3);
  // Library doors are offset from the catalogue centroid; use its modeled local origin.
  if (place.id === 'library' && architecture) {
    const { angle, origin } = architecture;
    const localY = rear ? 34 : -42;
    center.set(
      origin[0] - Math.sin(angle) * localY,
      place.elevation + 4.3,
      -(origin[1] + Math.cos(angle) * localY),
    );
  }
  const width =
    place.id === 'library'
      ? rear
        ? 23
        : 34
      : Math.max(16, Math.min(38, Math.max(size.x, size.z) * 0.45));
  return new Box3().setFromCenterAndSize(
    center,
    new Vector3(width, Math.min(16, place.height + 3), width * 0.35),
  );
}

type Pose = { target: Vector3; position: Vector3 };
type Viewport = { width: number; height: number };
export type MapView = 'top' | 'north';

// Door (east, height, -north), eye on the clear approach, and maximum
// travel as a multiple of that offset. Above each limit an intervening
// wing or surveyed tree occludes the doorway. Aprons, paths and shelters
// can extend well beyond the facade in either level of detail.
type Approach = [number, number, number, number, number, number, number];
const approaches: Partial<Record<string, Approach>> = {
  'south-gate': [-373.29, 1.65, 1246, -373.29, 6.85, 1308, 2.7],
  'west-gate': [-815, 2.65, 233.8, -844.6, 5.15, 232.6, 2.4],
  'donggao-gate': [597.6, 2.7, -756, 606.7, 4.2, -754.5, 2.65],
  'north-campus-north-gate': [25.8, -1.35, -1150, 21, 1.75, -1125, 1.96],
  'north-public-gate': [-215.3, 5.2, 190, -214.1, 7.35, 169.25, 1.09],
  'south-side-gate': [-577.35, 1.63, 1138, -577.4, 4.2, 1161, 1.95],
  auditorium: [-380.51, 6.9, 666.6, -380.51, 12.2, 704, 2.25],
  huixue: [-178, 10.5, 510.7, -126, 17.5, 493, 1.93],
  computer: [-220.55, 6.1, 749.27, -221.75, 8.8, 725, 2.8],
  'teaching-two': [-104.7, 5.1, 769.6, -104.7, 7.65, 785.75, 1.04],
  'teaching-ten': [169.8, 7.12, 203.9, 167.3, 10.75, 226.3, 1.65],
  'student-center': [281.2, 6.35, -22.6, 280.5, 8.5, -3, 1.85],
  'international-residence': [443.3, 4.24, 364.5, 457.6, 7.4, 386, 1.65],
  'veterinary-hospital': [-874.5, 0.44, -735, -889.8, 2.6, -739.25, 2.85],
};

function approachPose(id: string, frame: ViewportFrame, viewport: Viewport) {
  const approach = approaches[id];
  if (!approach) return null;
  const [x, y, z, east, height, south, max] = approach;
  const scale = Math.max(
    1,
    Math.min(max, viewport.height / Math.min(frame.width, frame.height)),
  );
  // The west door of Teaching 2 stays in view when the phone's sheet
  // leaves space for only one of the two entrances in the recessed hall.
  const dx =
    id === 'teaching-two' && frame.width < 0.75 * viewport.height ? -3.8 : 0;
  const target = new Vector3(x + dx, y, z);
  const position = new Vector3(east + dx, height, south)
    .sub(target)
    .multiplyScalar(scale)
    .add(target);
  // A narrow view recedes beyond the roadside crowns. Follow the upper
  // sight line, retaining the pedestrian angle closer to the building.
  if (id === 'computer') position.y += Math.max(0, scale - 1.27) * 12;
  if (id === 'veterinary-hospital')
    position.y += Math.max(0, scale - 1.25) * 4.3;
  return { target, position };
}

/** Padded box of an ordinary building, from its footprint and height. */
function buildingBox(b: Building) {
  const [x0, y0, x1, y1] = b.modelBounds ?? b.bounds;
  return new Box3(
    new Vector3(x0 - 4, b.elevation - 0.5, -y1 - 4),
    new Vector3(x1 + 4, b.elevation + b.height + 4, -y0 + 4),
  );
}

type Blocked = (eye: Vector3, point: Vector3, host: Building) => boolean;

// Intersect five vertical map cuts with the actual street-facing wall. Using
// the bounding rectangle here misses recessed wings and stepped facades.
function facadeSamples(b: Building, side: number) {
  const [west, , east] = b.bounds;
  const samples: Vector3[] = [];
  for (let i = 1; i <= 5; i++) {
    const x = west + ((east - west) * i) / 6;
    let nearest = -Infinity;
    for (const [ring] of b.polygons) {
      let a = ring[ring.length - 1];
      for (const p of ring) {
        if (a[0] > x !== p[0] > x) {
          const north = a[1] + ((x - a[0]) * (p[1] - a[1])) / (p[0] - a[0]);
          nearest = Math.max(nearest, -side * north);
        }
        a = p;
      }
    }
    if (Number.isFinite(nearest))
      samples.push(
        new Vector3(x, b.elevation + 0.18 * b.height, side * nearest),
      );
  }
  return samples;
}

function facadePose(
  b: Building,
  side: number,
  frame: ViewportFrame,
  viewport: Viewport,
  fov: number | undefined,
  blocked?: Blocked,
) {
  const box = buildingBox(b);
  const samples = blocked ? facadeSamples(b, side) : [];
  let best: ReturnType<typeof fitBox> | undefined;
  let fewest = Infinity;
  // Prefer a low view along the named axis. A small lateral offset can
  // clear a tall neighbour without forcing a near-vertical view.
  for (let pitch = 28; pitch <= 68; pitch += 5) {
    const rise = Math.tan((pitch * Math.PI) / 180);
    for (const offset of [0, -0.6, 0.6]) {
      const pose = fitBox(
        box,
        new Vector3(offset, rise, side),
        frame,
        viewport,
        fov,
      );
      const hidden = samples.filter((p) =>
        blocked?.(pose.position, p, b),
      ).length;
      if (!hidden) return pose;
      if (hidden < fewest) {
        best = pose;
        fewest = hidden;
      }
    }
  }
  // A physical link between buildings can cover part of a wall at every angle.
  return best!;
}

/** Featured buildings also have geographic south and north views. */
export function buildingPose(
  b: Building,
  view: LandmarkView,
  frame: ViewportFrame,
  viewport: Viewport,
  fov?: number,
  blocked?: Blocked,
) {
  const direction = new Vector3(-0.5, 0.66, 1);
  if (view === 'top') direction.set(0, 1, 0.025);
  else if (view === 'front' || view === 'back')
    return facadePose(
      b,
      view === 'front' ? 1 : -1,
      frame,
      viewport,
      fov,
      blocked,
    );
  else if (b.id === 'way/948683815') direction.set(-1, 0.72, 0.16);
  // Bihuyuan has a south dining entrance and an east specialty dining entrance.
  else if (b.id === 'way/759609659') direction.x = 1;
  // The 48 m Materials building blocks the southwest approach. The Civil
  // Engineering entrance and the lower wings face the southeast plaza.
  else if (b.id === 'relation/12875606') direction.set(1, 0.76, 0.65);
  // Show Teaching 16 in front of the parallel wing across the court.
  else if (b.id === 'north-campus/teaching-north-middle')
    direction.set(0.52, 0.79, -1);
  // 301.4° bisects the hospital's west outpatient entrance and north lobby.
  else if (b.id === 'way/759170267' && view === 'oblique')
    direction.set(-0.854, 0.59, -0.521);
  return fitBox(buildingBox(b), direction.normalize(), frame, viewport, fov);
}

/**
 * Frames a landmark from a named view. The loaded model, when present, gives
 * the bounds; full oblique views also keep the label above small gates.
 */
export function landmarkPose(
  place: Landmark,
  view: LandmarkView,
  {
    model,
    anchor,
    architecture,
  }: {
    model?: Object3D;
    anchor: Vector3;
    architecture?: Building['architecture'];
  },
  frame: ViewportFrame,
  viewport: Viewport,
  fov?: number,
): Pose {
  if (view === 'entrance') {
    const approach = approachPose(place.id, frame, viewport);
    if (approach) return approach;
  }
  let box = model ? new Box3().setFromObject(model) : landmarkBox(place);
  if (view === 'oblique')
    box.expandByPoint(anchor.clone().add(new Vector3(0, 5, 0)));
  if (view === 'entrance' || view === 'rear-entrance')
    box = entranceBox(place, box, view === 'rear-entrance', architecture);
  const framing = fitBox(
    box,
    landmarkDirection(place, view, architecture),
    frame,
    viewport,
    fov,
  );
  return view === 'entrance' ? bridgeEntrancePose(place, framing) : framing;
}

/** A sphere fits through a complete rotation, including the wider sides. */
export function orbitPose(
  place: Landmark | Building,
  model: Object3D | undefined,
  frame: ViewportFrame,
  viewport: Viewport,
) {
  const box =
    'polygons' in place
      ? buildingBox(place)
      : model
        ? new Box3().setFromObject(model)
        : landmarkBox(place);
  const sphere = box.getBoundingSphere(new Sphere());
  return fitBox(
    new Box3().setFromCenterAndSize(
      sphere.center,
      new Vector3().setScalar(sphere.radius * 2),
    ),
    'polygons' in place
      ? new Vector3(-0.5, 0.66, 1).normalize()
      : landmarkDirection(place, 'oblique'),
    frame,
    viewport,
  );
}

/** The whole campus; the measured boundary replaces the fixed box once loaded. */
export function overviewPose(
  points: Vector3[] | null,
  frame: ViewportFrame,
  viewport: Viewport,
) {
  const direction = new Vector3(0.55, 1.1, 1);
  return points
    ? fitPoints(points, direction, frame, viewport)
    : fitBox(
        new Box3(new Vector3(-920, -10, -1260), new Vector3(1000, 65, 1300)),
        direction,
        frame,
        viewport,
      );
}

/** Changes the viewing angle around the current target. */
export function viewPose(
  view: MapView,
  target: Vector3,
  position: Vector3,
): Pose {
  const t = target.clone();
  const offset = position.clone().sub(t);
  if (view === 'top')
    return {
      target: t,
      position: t.clone().add(new Vector3(0, offset.length(), 0.01)),
    };
  return {
    target: t,
    position: t
      .clone()
      .add(new Vector3(0, offset.y, Math.hypot(offset.x, offset.z))),
  };
}
