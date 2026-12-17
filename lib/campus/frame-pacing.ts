// Allow sub-millisecond requestAnimationFrame timestamp jitter near a deadline.
const TOLERANCE = 1;

/** Limit scene updates without discarding the remainder of each refresh tick. */
export class FramePacer {
  private next: number | null = null;
  private interval = 0;

  shouldUpdate(time: number, maxFps: number | null): boolean {
    if (!maxFps || maxFps <= 0) {
      this.next = null;
      this.interval = 0;
      return true;
    }
    const interval = 1000 / maxFps;
    if (
      this.next === null ||
      this.interval !== interval ||
      time - this.next > interval
    ) {
      // Start fresh after an idle/hidden-tab gap or cap change; never replay missed frames.
      this.interval = interval;
      this.next = time + interval;
      return true;
    }
    if (time + TOLERANCE < this.next) return false;
    this.next += interval;
    return true;
  }
}

const SAMPLE_MS = 1500;

/**
 * Average frame rate over active rendering. Frames after an idle gap of a
 * second or more count only while the camera is moving, so a static map does
 * not report a low rate.
 */
export class FrameStats {
  fps = 0;
  private sampleStart: number;
  private lastRendered = 0;
  private activeMs = 0;
  private activeFrames = 0;

  constructor(now: number) {
    this.sampleStart = now;
  }

  rendered(time: number, moving: boolean) {
    if (this.lastRendered && (time - this.lastRendered < 1000 || moving)) {
      this.activeMs += time - this.lastRendered;
      this.activeFrames++;
    }
    this.lastRendered = time;
  }

  /** Keep this sample's active frames, excluding the gap until motion resumes. */
  pause() {
    this.lastRendered = 0;
  }

  due(time: number) {
    return time - this.sampleStart > SAMPLE_MS;
  }

  /** Closes the current sample and returns the number of active frames in it. */
  sample(time: number) {
    const frames = this.activeFrames;
    if (frames > 0 && this.activeMs > 0)
      this.fps = (1000 * frames) / this.activeMs;
    this.activeMs = 0;
    this.activeFrames = 0;
    this.sampleStart = time;
    return frames;
  }

  /** Starts a fresh sample, discarding frames before `time`. */
  restart(time: number) {
    this.sampleStart = time;
    this.lastRendered = 0;
    this.activeMs = 0;
    this.activeFrames = 0;
  }
}
