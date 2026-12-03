import roofs from './map-roofs.json' with { type: 'json' };
import type { Building } from './types';

type Footprint = Pick<Building, 'polygons' | 'height'> & { roofOnly?: boolean };
export type MapBuilding = Footprint &
  Partial<Pick<Building, 'id' | 'landmark' | 'architecture'>>;
const roofSections: Record<string, Footprint[]> = roofs;

/** World-space building sections and projecting roofs for the minimap, picking and selection. */
export function buildingFootprints(b: MapBuilding): Footprint[] {
  const sections = b.id ? roofSections[b.id] : undefined;
  const arch = b.architecture;
  if (b.landmark !== 'library') return sections ?? [b];
  if (!arch?.parts?.length || !('courtyard' in arch)) return [b];

  const [east, north] = arch.origin;
  const c = Math.cos(arch.angle),
    s = Math.sin(arch.angle);
  const parts = arch.parts.map(({ height, polygons }) => ({
    height,
    polygons: polygons.map((poly) =>
      poly.map((ring) =>
        ring.map(([x, y]) => [east + c * x - s * y, north + s * x + c * y]),
      ),
    ),
  }));
  // Roof projections outside the architectural shell include the reading galleries.
  return [
    ...parts,
    ...(sections ?? []).map((roof) => ({ ...roof, roofOnly: true })),
  ];
}
