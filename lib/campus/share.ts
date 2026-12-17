import type { LandmarkView, Preset } from './types';
import { viewpoints } from './viewpoints.ts';
export interface CameraSnapshot {
  selected: string | null;
  viewpoint?: string;
  view: LandmarkView | null;
  /** The selected building is still the pivot after manual zoom or rotation. */
  subjectPivot?: boolean;
  preset: Preset;
  position: [number, number, number];
  target: [number, number, number];
  /** Half-span in meters at the target, used to adapt a shared view to another screen. */
  span: number;
}
const views = ['oblique', 'front', 'back', 'top', 'entrance', 'rear-entrance'];
const presets = ['morning', 'day', 'evening', 'night'];
export function encodeShare(snapshot: CameraSnapshot) {
  const params = new URLSearchParams();
  if (snapshot.selected) params.set('place', snapshot.selected);
  else if (snapshot.viewpoint) params.set('shot', snapshot.viewpoint);
  if (snapshot.view) params.set('view', snapshot.view);
  if (snapshot.selected && snapshot.subjectPivot !== undefined)
    params.set('pivot', snapshot.subjectPivot ? 'place' : 'free');
  params.set('light', snapshot.preset);
  params.set(
    'camera',
    [...snapshot.position, ...snapshot.target]
      .map((v) => v.toFixed(2))
      .join(','),
  );
  params.set('span', snapshot.span.toFixed(2));
  return '#' + params.toString();
}
export function decodeShare(
  hash: string,
  ids: string[],
): Partial<CameraSnapshot> | null {
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  const selected = params.get('place');
  const light = params.get('light'),
    view = params.get('view');
  const result: Partial<CameraSnapshot> = {};
  if (selected && ids.includes(selected)) result.selected = selected;
  if (presets.includes(light ?? '')) result.preset = light as Preset;
  if (views.includes(view ?? '')) result.view = view as LandmarkView;
  const numbers = params.get('camera')?.split(',').map(Number);
  const span = Number(params.get('span'));
  if (
    numbers?.length === 6 &&
    numbers.every(Number.isFinite) &&
    Math.abs(numbers[1]) < 25000 &&
    Math.abs(numbers[4]) < 6000 &&
    numbers[1] > numbers[4] &&
    // Coordinates are rounded to centimetres when sharing a 2 m close-up.
    Math.hypot(...numbers.slice(0, 3).map((v, i) => v - numbers[i + 3])) >=
      1.98 &&
    span > 0 &&
    span <= 10000
  ) {
    const pivot = params.get('pivot');
    if (result.selected && (pivot === 'place' || pivot === 'free'))
      result.subjectPivot = pivot === 'place';
    result.view ??= null;
    result.position = numbers.slice(0, 3) as CameraSnapshot['position'];
    result.target = numbers.slice(3) as CameraSnapshot['target'];
    result.span = span;
  }
  const shot = params.get('shot');
  if (shot && !result.selected) {
    const view = viewpoints.find((v) => v.id === shot);
    if (view) {
      result.viewpoint = view.id;
      result.position ??= view.position;
      result.target ??= view.target;
      result.preset ??= view.preset;
    }
  }
  return result.selected || result.position || result.preset ? result : null;
}
/** Older links only recorded whether the selected place used a named view. */
export function restoreSubjectPivot(snapshot: Partial<CameraSnapshot>) {
  return Boolean(snapshot.selected && (snapshot.subjectPivot ?? snapshot.view));
}

export function cameraBearing(snapshot: CameraSnapshot | null) {
  if (!snapshot) return 0;
  return (
    (Math.atan2(
      snapshot.position[0] - snapshot.target[0],
      snapshot.position[2] - snapshot.target[2],
    ) *
      180) /
    Math.PI
  );
}
