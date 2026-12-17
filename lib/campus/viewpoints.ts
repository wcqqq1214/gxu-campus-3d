import views from '../../data/campus-views.json' with { type: 'json' };
import type { CameraSnapshot } from './share';

export type Viewpoint = Pick<
  CameraSnapshot,
  'position' | 'target' | 'preset'
> & {
  id: string;
  title: string;
};

// Keep the eye and target from Blender even when the panel changes the visible
// aspect ratio. Backing up to fit the same span can put the eye behind a wall.
export const viewpoints: Viewpoint[] = Object.entries(views).map(
  ([id, [title, coordinates, preset]]) => {
    if (
      typeof title !== 'string' ||
      !Array.isArray(coordinates) ||
      coordinates.length !== 6 ||
      !coordinates.every(Number.isFinite) ||
      (preset !== 'day' &&
        preset !== 'night' &&
        preset !== 'morning' &&
        preset !== 'evening')
    )
      throw new Error('Invalid campus view ' + id);
    const [x, y, z, tx, ty, tz] = coordinates;
    return { id, title, preset, position: [x, y, z], target: [tx, ty, tz] };
  },
);

export function adjacentViewpoint(current: string | null, step: 1 | -1) {
  const i = viewpoints.findIndex((v) => v.id === current);
  const start = i < 0 && step === -1 ? 0 : i;
  return viewpoints[(start + step + viewpoints.length) % viewpoints.length];
}

// Presets that share a camera, such as Chongwen Road by day and night, use
// one 2×2 sheet. The preview renderer reads the same order as the picker.
export const lightingSlots = ['morning', 'day', 'evening', 'night'] as const;
const byPose = new Map<string, string>();
const previews = new Map<string, string>();
for (const { id, position, target } of viewpoints) {
  const pose = [...position, ...target].join(',');
  const key = byPose.get(pose) ?? id;
  byPose.set(pose, key);
  previews.set(id, key);
}

export function previewKey(id: string | null) {
  return (id && previews.get(id)) || 'lab';
}
