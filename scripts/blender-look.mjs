// Reuse the presentation data instead of maintaining a second set of colour tables.
import {
  studyAtlas,
  mathSconces,
  studyShades,
  entranceProfiles,
  studyMaterials,
} from '../lib/campus/study-rooms.ts';
import { pavingCourses, lawnAxis } from '../lib/campus/paving-finish.ts';
import { readFileSync } from 'node:fs';
import { BufferGeometry, Float32BufferAttribute } from 'three';
import { foliageTile, leafTone, shapeCrown } from '../lib/campus/foliage.ts';
import { buildingTint, WALL_MATERIALS } from '../lib/campus/palette.ts';
import { treeAppearance } from '../lib/campus/vegetation.ts';
import { LIGHTING } from '../lib/campus/lighting.ts';
import { jinghuLotus } from '../lib/campus/lotus.ts';
import {
  additionalWindows,
  nonWindows,
  foyerLight,
} from '../lib/campus/window-finish.ts';
import { fieldPalette } from '../lib/campus/playing-surfaces.ts';
import {
  tileSizes,
  stucco,
  surfaceGlaze,
  teachingRoof,
} from '../lib/campus/architecture-finish.ts';
import { cloudField, compositeClouds } from '../lib/campus/clouds.ts';
import { SKIES } from '../lib/campus/sky.ts';

function panorama(preset, width = 1024, height = 512) {
  const raw = new Uint8ClampedArray(width * height * 4).fill(255);
  const { zenith, horizon, lower } = SKIES[preset];
  const stops = [
    [0, zenith],
    [preset === 'day' ? 0.415 : 0.38, zenith],
    [0.49, horizon],
    [0.51, horizon],
    [1, lower],
  ].map(([t, value]) => [t, Buffer.from(value.slice(1), 'hex')]);
  for (let y = 0; y < height; y++) {
    const v = (y + 0.5) / height,
      i = stops.findIndex(([t]) => t >= v);
    const [prev, a] = stops[i - 1],
      [next, b] = stops[i],
      f = (v - prev) / (next - prev);
    for (let x = 0; x < width; x++) {
      for (let c = 0; c < 3; c++)
        raw[4 * (y * width + x) + c] = a[c] * (1 - f) + b[c] * f;
    }
  }
  compositeClouds(raw, width, height, cloudField(width, height / 2), preset);
  return { width, height, pixels: Buffer.from(raw.buffer).toString('base64') };
}

const read = (name) =>
  JSON.parse(
    readFileSync(new URL('../public/data/' + name + '.json', import.meta.url)),
  );
const buildings = read('buildings').filter((b) => b.insideCampus);
const trees = read('vegetation').map(([x, y]) => [
  x,
  y,
  treeAppearance(x, y).tint,
]);
const lotus = jinghuLotus();
lotus.updateMatrixWorld();
const geometry = lotus.geometry.applyMatrix4(lotus.matrixWorld);
const leaves = foliageTile().image;
const foyer = foyerLight();
const { pixels: daylight, ...day } = studyShades();
const { pixels: studyPixels, ...study } = studyAtlas();
const crowns = JSON.parse(readFileSync(0, 'utf8'));
for (const [name, positions] of Object.entries(crowns)) {
  const crown = new BufferGeometry();
  crown.setAttribute('position', new Float32BufferAttribute(positions, 3));
  crown.setAttribute(
    'color',
    new Float32BufferAttribute(
      positions.map(() => 1),
      3,
    ),
  );
  shapeCrown(crown);
  crowns[name] = [...crown.attributes.position.array];
}
process.stdout.write(
  JSON.stringify({
    crowns,
    lighting: LIGHTING,
    study: {
      ...study,
      day: { ...day, pixels: Buffer.from(daylight).toString('base64') },
      pixels: Buffer.from(studyPixels).toString('base64'),
      materials: [...studyMaterials],
    },
    entranceProfiles,
    mathSconces,
    leafTone,
    foyer: {
      width: foyer.width,
      height: foyer.height,
      pixels: Buffer.from(foyer.pixels).toString('base64'),
    },
    walls: [...WALL_MATERIALS],
    pavingCourses,
    lawnAxis,
    tileSizes,
    surfaceGlaze,
    teachingRoof,
    stucco: [...stucco],
    additionalWindows: [...additionalWindows],
    nonWindows: [...nonWindows],
    fieldPalette,
    leaves: {
      width: leaves.width,
      pixels: Buffer.from(leaves.data).toString('base64'),
    },
    skies: Object.fromEntries(
      Object.keys(LIGHTING).map((key) => [key, panorama(key)]),
    ),
    buildings: Object.fromEntries(
      buildings.map((b) => [b.id, b.landmark ? null : buildingTint(b)]),
    ),
    trees,
    lotus: {
      position: [...geometry.attributes.position.array],
      color: [...geometry.attributes.color.array],
      uv: [...geometry.attributes.uv.array],
      index: [...geometry.index.array],
    },
  }),
);
