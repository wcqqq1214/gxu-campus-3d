export interface StreamAsset {
  id?: string;
  url: string;
  bytes: number;
  /** Upper bound for the decoded mesh attribute and index buffers, when known. */
  geometryBytes?: number;
  sha256?: string;
  featureIds?: string[];
  /** Local east/north bounds; height is handled by the scene's frustum. */
  bounds?: [number, number, number, number];
}

export function distanceToBounds(b: readonly number[], x: number, y: number) {
  return Math.hypot(
    Math.max(b[0] - x, 0, x - b[2]),
    Math.max(b[1] - y, 0, y - b[3]),
  );
}

export function nearbyChunks<T extends { bounds?: readonly number[] }>(
  assets: readonly T[],
  x: number,
  y: number,
  radius = 320,
) {
  return assets
    .map((asset) => {
      const b = asset.bounds;
      const distance = b ? distanceToBounds(b, x, y) : Infinity;
      const centerDistance = b
        ? Math.hypot((b[0] + b[2]) / 2 - x, (b[1] + b[3]) / 2 - y)
        : Infinity;
      return { asset, distance, centerDistance };
    })
    .filter((a) => a.distance < radius)
    .sort(
      (a, b) => a.distance - b.distance || a.centerDistance - b.centerDistance,
    );
}

/** Reserve the subject before distributing the remaining decoded-byte budget. */
export function planDetails(options: {
  foreground?: [string, StreamAsset];
  nearbyLandmark?: [string, StreamAsset];
  foregroundReady: boolean;
  selectedBuildingId?: string | null;
  targetBlock?: StreamAsset;
  targetSport?: StreamAsset;
  roads: StreamAsset[];
  buildings: StreamAsset[];
  sports?: StreamAsset[];
  costs: ReadonlyMap<string, number>;
  cap: number;
}) {
  const { foreground, foregroundReady, roads, buildings, costs, cap } = options;
  const assets: [string, StreamAsset][] = [];
  let allocation = 0;
  if (foreground) {
    assets.push(foreground);
    allocation =
      costs.get(foreground[0]) ??
      foreground[1].geometryBytes ??
      foreground[1].bytes * 24;
  }
  const append = (candidates: StreamAsset[], limit: number, factor: number) => {
    let count = 0;
    for (const item of candidates) {
      if (!item.id || count >= limit) continue;
      const cost =
        costs.get(item.id) ?? item.geometryBytes ?? item.bytes * factor;
      if (allocation + cost > cap) continue;
      allocation += cost;
      assets.push([item.id, item]);
      count++;
    }
    return count;
  };
  // An explicitly selected building has priority over the local subject.
  const selectedId = options.selectedBuildingId;
  const block =
    selectedId && !foreground
      ? buildings.find((item) => item.featureIds?.includes(selectedId))
      : options.targetBlock;
  const reserved = block ? append([block], 1, 32) : 0;
  const court = options.targetSport;
  const reservedSports = court ? append([court], 1, 32) : 0;
  // Explicit selections have first claim. An automatic landmark must fit.
  if (options.nearbyLandmark) {
    const [key, item] = options.nearbyLandmark;
    const cost = costs.get(key) ?? item.geometryBytes ?? item.bytes * 24;
    if (allocation + cost <= cap) {
      allocation += cost;
      assets.push([key, item]);
    }
  }
  const blockLimit = foreground && !foregroundReady ? 1 : 3;
  append(roads.slice(0, 3), 3, 28);
  append(
    reserved ? buildings.filter((item) => item !== block) : buildings,
    blockLimit - reserved,
    32,
  );
  append(
    (options.sports ?? []).filter((item) => item !== court),
    2 - reservedSports,
    32,
  );
  return { assets, allocation };
}

const abortError = () => new DOMException('Request cancelled', 'AbortError');
export class HttpError extends Error {
  status: number;
  constructor(status: number) {
    super(`HTTP ${status}`);
    this.status = status;
  }
}
/** Retry only transient failures, at most three attempts. Disposal interrupts backoff too. */
export async function withRetry<T>(
  operation: () => Promise<T>,
  signal: AbortSignal,
  delays = [600, 1800],
): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    signal.throwIfAborted();
    try {
      return await operation();
    } catch (error) {
      if (signal.aborted) throw abortError();
      const permanent =
        error instanceof HttpError &&
        error.status < 500 &&
        ![408, 429].includes(error.status);
      if (permanent || attempt >= delays.length) throw error;
      await new Promise<void>((resolve, reject) => {
        const cancel = () => {
          clearTimeout(timer);
          reject(abortError());
        };
        const timer = setTimeout(() => {
          signal.removeEventListener('abort', cancel);
          resolve();
        }, delays[attempt]);
        signal.addEventListener('abort', cancel, { once: true });
      });
    }
  }
}

/** Apply the same cancellation/retry policy to JSON metadata, including its body. */
export async function fetchJson<T>(
  url: string,
  signal: AbortSignal,
  options: { timeoutMs?: number; delays?: number[] } = {},
): Promise<T> {
  return withRetry(
    async () => {
      const request = new AbortController();
      const abort = () => request.abort();
      signal.addEventListener('abort', abort, { once: true });
      const timer = setTimeout(abort, options.timeoutMs ?? 15000);
      try {
        const response = await fetch(url, {
          signal: request.signal,
          cache: /[?&]v=[a-f0-9]{64}(?:&|$)/.test(url) ? 'default' : 'no-cache',
        });
        if (!response.ok) throw new HttpError(response.status);
        return (await response.json()) as T;
      } finally {
        clearTimeout(timer);
        signal.removeEventListener('abort', abort);
      }
    },
    signal,
    options.delays,
  );
}

export async function fetchModel(
  url: string,
  bytes: number,
  signal: AbortSignal,
  progress: (fraction: number) => void,
) {
  return withRetry(async () => {
    const timeout = new AbortController();
    const abort = () => timeout.abort();
    signal.addEventListener('abort', abort, { once: true });
    const timer = setTimeout(abort, 45000);
    try {
      progress(0);
      const response = await fetch(url, { signal: timeout.signal });
      if (!response.ok) throw new HttpError(response.status);
      if (!response.body) return await response.arrayBuffer();
      const reader = response.body.getReader();
      const rawLen = Number(response.headers?.get('content-length'));
      const expected = Number.isFinite(rawLen) && rawLen > 0 ? rawLen : 0;
      let preallocated = expected > 0 ? new Uint8Array(expected) : null;
      const chunks: Uint8Array[] = [];
      let received = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (preallocated) {
          if (received + value.byteLength <= preallocated.byteLength) {
            preallocated.set(value, received);
          } else {
            chunks.push(preallocated.subarray(0, received), value);
            preallocated = null;
          }
        } else {
          chunks.push(value);
        }
        received += value.byteLength;
        progress(Math.min(0.98, received / Math.max(1, bytes)));
      }
      if (preallocated) {
        return received === preallocated.byteLength
          ? preallocated.buffer
          : preallocated.slice(0, received).buffer;
      }
      const buffer = new Uint8Array(received);
      let offset = 0;
      for (const chunk of chunks) {
        buffer.set(chunk, offset);
        offset += chunk.byteLength;
      }
      return buffer.buffer;
    } finally {
      clearTimeout(timer);
      signal.removeEventListener('abort', abort);
    }
  }, signal);
}

interface Task<T> {
  key: string;
  priority: number;
  controller: AbortController;
  work: (signal: AbortSignal) => Promise<T>;
  resolve: (value: T) => void;
  reject: (error: unknown) => void;
  started: boolean;
}
/** Pending foreground models jump ahead of background chunks; cancelled work releases its slot. */
export class ResourceQueue<T> {
  tasks = new Map<string, Task<T>>();
  private active = 0;
  private concurrency: number;
  constructor(concurrency = 2) {
    this.concurrency = concurrency;
  }
  enqueue(
    key: string,
    priority: number,
    work: (signal: AbortSignal) => Promise<T>,
  ) {
    if (this.tasks.has(key)) throw new Error('Duplicate queue key');
    return new Promise<T>((resolve, reject) => {
      this.tasks.set(key, {
        key,
        priority,
        work,
        resolve,
        reject,
        started: false,
        controller: new AbortController(),
      });
      this.pump();
    });
  }
  cancel(key: string) {
    const task = this.tasks.get(key);
    if (!task) return;
    task.controller.abort();
    if (!task.started) {
      this.tasks.delete(key);
      task.reject(abortError());
    }
  }
  dispose() {
    for (const key of this.tasks.keys()) this.cancel(key);
  }
  private pump() {
    while (this.active < this.concurrency) {
      const next = [...this.tasks.values()]
        .filter((t) => !t.started)
        .sort((a, b) => a.priority - b.priority)[0];
      if (!next) return;
      this.active++;
      next.started = true;
      void next
        .work(next.controller.signal)
        .then(next.resolve, next.reject)
        .finally(() => {
          this.active--;
          this.tasks.delete(next.key);
          this.pump();
        });
    }
  }
}
