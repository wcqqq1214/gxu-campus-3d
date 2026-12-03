import type { Quality } from './types';
type QualityLevel = 0 | 1 | 2;

// Metres. View distances gate the camera-to-target zoom; radii limit the
// neighbourhood around that target. Trees switch by eye-to-sector distance.
const detailRanges = [
  {
    regionView: 1800,
    landmarkRadius: 180,
    buildingRadius: 480,
    roadRadius: 360,
    sportsView: 750,
    sportsRadius: 240,
    treePrefetch: 1500,
    treeSector: 850,
  },
  {
    regionView: 1450,
    landmarkRadius: 140,
    buildingRadius: 400,
    roadRadius: 300,
    sportsView: 580,
    sportsRadius: 190,
    treePrefetch: 0,
    treeSector: 0,
  },
] as const;
// Smooth keeps a manually selected model while a short pan still looks at it.
// Other local landmarks and background chunks remain on their base meshes.
const smoothLandmarkRange = { regionView: 950, landmarkRadius: 80 };

/** Only active, visible samples count; recovery is deliberately slower than degradation. */
export class AdaptiveQuality {
  level: QualityLevel = 1;
  private low = 0;
  private good = 0;
  private cooldown = 0;
  reset() {
    this.level = 1;
    this.low = 0;
    this.good = 0;
    this.cooldown = 0;
  }
  sample(fps: number, frames: number, continuous = false): boolean {
    this.cooldown = Math.max(0, this.cooldown - 1);
    if (frames < (continuous ? 1 : 6) || !Number.isFinite(fps) || fps <= 0) {
      this.low = 0;
      this.good = 0;
      return false;
    }
    this.low = fps < 32 ? this.low + 1 : 0;
    // The smooth tier intentionally caps rendering at about 30 fps.
    this.good = fps >= (this.level === 2 ? 28 : 48) ? this.good + 1 : 0;
    if (this.low >= 2 && this.level < 2) {
      this.level = (this.level + 1) as QualityLevel;
    } else if (this.good >= 10 && !this.cooldown && this.level > 0) {
      this.level = (this.level - 1) as QualityLevel;
    } else return false;
    this.low = 0;
    this.good = 0;
    this.cooldown = 20;
    return true;
  }
}

export function qualityProfile(
  quality: Quality,
  compact: boolean,
  saveData: boolean,
  adaptive: QualityLevel,
) {
  const level: QualityLevel =
    quality === 'fine'
      ? 0
      : quality === 'smooth' || (quality === 'auto' && (compact || saveData))
        ? 2
        : adaptive;
  return {
    level,
    detailRanges: level === 2 ? null : detailRanges[level],
    landmarkRange: level === 2 ? smoothLandmarkRange : detailRanges[level],
    pixelRatio: [1.75, 1.4, 1.25][level],
    resolutionScale: level === 2 ? 0.9 : 1,
    shadows: level === 0,
    postprocessing: quality === 'fine',
    nearTrees: level === 0,
    treeDensity: [1, 0.75, 0.55][level],
    detailBudgetMiB: Math.min(compact ? 32 : 64, [64, 48, 24][level]),
  };
}

const saveData = () =>
  Boolean(
    (navigator as Navigator & { connection?: { saveData?: boolean } })
      .connection?.saveData,
  );
const compactViewport = () => window.innerWidth < 760;

/**
 * The selected quality and the automatic level beneath it. Phone-sized
 * layouts and data saver keep automatic quality at the smooth tier.
 */
export class QualityControl {
  quality: Quality = 'auto';
  private adaptive = new AdaptiveQuality();

  get automaticLevel() {
    return this.adaptive.level;
  }

  /** Returns whether the choice changed; a new choice restarts automatic tuning. */
  select(quality: Quality) {
    const changed = quality !== this.quality;
    if (changed) this.adaptive.reset();
    this.quality = quality;
    return changed;
  }

  profile() {
    return qualityProfile(
      this.quality,
      compactViewport(),
      saveData(),
      this.adaptive.level,
    );
  }

  /** Feeds a frame-rate sample; returns whether the automatic level changed. */
  sample(fps: number, frames: number, continuous: boolean) {
    if (
      this.quality !== 'auto' ||
      compactViewport() ||
      saveData() ||
      document.hidden
    )
      return false;
    return this.adaptive.sample(fps, frames, continuous);
  }
}
