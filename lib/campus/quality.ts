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
// A close view can show fine foliage and cast shadows without requesting a
// wider ring of buildings. Use the normal moving budget for neighbouring blocks.
const closeRanges = {
  ...detailRanges[1],
  treePrefetch: detailRanges[0].treePrefetch,
  treeSector: 480,
};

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
    this.good = fps >= 48 ? this.good + 1 : 0;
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
  still = false,
  close = false,
) {
  // A static shot only needs to redraw when its local models arrive. Give it
  // the full geometry and shadows, without paying for real-time post effects.
  const photo = still && quality === 'auto' && !saveData;
  const nearby =
    close &&
    !still &&
    quality === 'auto' &&
    !compact &&
    !saveData &&
    adaptive === 1;
  const level: QualityLevel =
    quality === 'fine' || photo || nearby
      ? 0
      : quality === 'smooth' || (quality === 'auto' && (compact || saveData))
        ? 2
        : adaptive;
  const ranges = nearby
    ? closeRanges
    : level === 2
      ? null
      : detailRanges[level];
  return {
    level,
    detailRanges: ranges,
    landmarkRange: ranges ?? smoothLandmarkRange,
    pixelRatio: photo && compact ? 1.4 : [1.75, 1.4, 1.25][level],
    resolutionScale: level === 2 ? 0.9 : 1,
    shadows: level === 0,
    postprocessing: quality === 'fine',
    idleReflections: quality === 'auto' && !saveData,
    nearTrees: level === 0,
    treeDensity: [1, 0.75, 0.55][level],
    detailBudgetMiB: Math.min(
      compact ? 32 : 64,
      [64, 48, 24][nearby ? 1 : level],
    ),
    maxFps: quality === 'auto' && saveData ? 30 : level === 2 ? 60 : null,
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
 * layouts in motion and data saver keep automatic quality at the smooth tier.
 */
export class QualityControl {
  quality: Quality = 'auto';
  private adaptive = new AdaptiveQuality();
  private still = false;
  private close = false;
  private restingSince: number | null = null;

  private resetCloseup() {
    this.restingSince = null;
    this.close = false;
  }

  /** Wait for a stable close view. Keep the cached foliage and sun map across
   * small adjustments. Flights, orbits, zooming out and a slow GPU release them. */
  updateCloseup(
    now: number,
    distance: number,
    moving: boolean,
    travelling: boolean,
  ) {
    if (
      this.still ||
      travelling ||
      this.quality !== 'auto' ||
      this.adaptive.level !== 1 ||
      distance > (this.close ? 560 : 380) ||
      compactViewport() ||
      saveData() ||
      document.hidden
    ) {
      const changed = this.close;
      this.resetCloseup();
      return changed;
    }
    if (this.close) return false;
    if (moving) this.restingSince = null;
    else {
      this.restingSince ??= now;
      if (now - this.restingSince >= 850) {
        this.close = true;
        return true;
      }
    }
    return false;
  }

  setStill(on: boolean) {
    if (this.still === on) return false;
    this.still = on;
    this.resetCloseup();
    return this.quality === 'auto' && !saveData();
  }

  get automaticLevel() {
    return this.adaptive.level;
  }

  /** Returns whether the choice changed; a new choice restarts automatic tuning. */
  select(quality: Quality) {
    const changed = quality !== this.quality;
    if (changed) {
      this.adaptive.reset();
      this.resetCloseup();
    }
    this.quality = quality;
    return changed;
  }

  profile() {
    return qualityProfile(
      this.quality,
      compactViewport(),
      saveData(),
      this.adaptive.level,
      this.still,
      this.close,
    );
  }

  /** Feeds a frame-rate sample; returns whether the automatic level changed. */
  sample(fps: number, frames: number, continuous: boolean) {
    if (
      this.quality !== 'auto' ||
      this.still ||
      compactViewport() ||
      saveData() ||
      document.hidden
    )
      return false;
    const changed = this.adaptive.sample(fps, frames, continuous);
    if (changed) this.resetCloseup();
    return changed;
  }
}
