import * as THREE from 'three';
import type { ModelManifest } from './boot';
import type { qualityProfile } from './quality';
import { disposeObject, freezeStaticTransforms } from './resources.ts';
import {
  distanceToBounds,
  nearbyChunks,
  planDetails,
  ResourceQueue,
  type StreamAsset,
} from './streaming.ts';
import type { Building, Landmark, LayerKey } from './types';

/** Decoded geometry bytes of a model; shared buffers count once. */
function detailCost(root: THREE.Object3D) {
  const buffers = new Set<ArrayBufferLike>();
  root.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    for (const attribute of Object.values(o.geometry.attributes) as (
      | THREE.BufferAttribute
      | THREE.InterleavedBufferAttribute
    )[]) {
      const a =
        attribute instanceof THREE.InterleavedBufferAttribute
          ? attribute.data.array
          : attribute.array;
      buffers.add(a.buffer);
    }
    if (o.geometry.index) buffers.add(o.geometry.index.array.buffer);
  });
  return [...buffers].reduce((n, buffer) => n + buffer.byteLength, 0);
}

interface DetailView {
  manifest: ModelManifest | null;
  /** The base model is published and the scene is not disposed. */
  ready: boolean;
  selected: string | null;
  selectedBuilding?: Pick<Building, 'modelBounds' | 'bounds'>;
  subjectPivot: boolean;
  profile: ReturnType<typeof qualityProfile>;
  /** Where the camera is going; a flight selects details at its destination. */
  target: THREE.Vector3;
  camera: THREE.Vector3;
}

/**
 * Near-view streaming: the selected landmark, building chunks, roads and
 * sports details around the camera destination, within a decoded-geometry
 * budget. One recently used landmark may stay resident.
 */
export function createDetailStreaming({
  scene,
  root,
  layers,
  landmarks,
  buildings,
  detailLayer,
  view,
  load,
  nearTrees,
  onAttached,
  onReleased,
  onSettled,
  onFailed,
  onReconciled,
}: {
  scene: THREE.Scene;
  /** Parent of attached detail models. */
  root: THREE.Group;
  layers: Record<LayerKey, boolean>;
  landmarks: Landmark[];
  buildings: Building[];
  detailLayer: (key: string) => LayerKey;
  view: () => DetailView;
  load: (
    asset: StreamAsset,
    key: string,
    signal: AbortSignal,
  ) => Promise<{ scene: THREE.Group }>;
  /** Near trees share the queue; returns their loader only while they are wanted. */
  nearTrees: () => ((signal: AbortSignal) => Promise<void>) | undefined;
  onAttached: (key: string) => void;
  onReleased: (key: string) => void;
  /** A queued request finished; the scene schedules a later reconcile. */
  onSettled: () => void;
  onFailed: () => void;
  onReconciled: () => void;
}) {
  const loaded = new Map<string, THREE.Group>();
  const buildingBounds = new Map(
    buildings.map((b) => [b.id, b.modelBounds ?? b.bounds]),
  );
  const failed = new Map<string, StreamAsset>();
  const wanted = new Set<string>();
  const recentlySelected = new Set<string>();
  const geometryCosts = new Map<string, number>();
  const queue = new ResourceQueue<void>(2);
  let disposed = false;
  function release(key: string) {
    const detail = loaded.get(key);
    if (!detail) return;
    root.remove(detail);
    disposeObject(detail, [scene]);
    loaded.delete(key);
    recentlySelected.delete(key);
    onReleased(key);
  }
  function loadDetail(a: StreamAsset, key: string, priority = 2) {
    const queued = queue.tasks.get(key);
    if (queued) queued.priority = priority;
    if (loaded.has(key) || queued || failed.has(key) || disposed) return;
    void queue
      .enqueue(key, priority, async (signal) => {
        const g = await load(a, key, signal);
        if (disposed || signal.aborted || !wanted.has(key)) {
          disposeObject(g.scene);
          return;
        }
        root.add(g.scene);
        freezeStaticTransforms(g.scene);
        loaded.set(key, g.scene);
        geometryCosts.set(key, detailCost(g.scene));
        failed.delete(key);
        onAttached(key);
        reconcile();
      })
      .catch((error) => {
        if (!disposed && error?.name !== 'AbortError') {
          failed.set(key, a);
          onFailed();
        }
      })
      .finally(() => {
        if (!disposed) onSettled();
      });
  }
  function reconcile(focusing = false) {
    if (disposed) return;
    const state = view();
    const { manifest, selected } = state;
    if (!manifest || !state.ready) return;
    const cap = state.profile.detailBudgetMiB * 1048576;
    const ranges = state.profile.detailRanges;
    const currentKey = 'landmark-' + selected;
    const destination = state.target;
    const destinationCamera = state.camera;
    const x = destination.x;
    const y = -destination.z;
    const distance = destinationCamera.distanceTo(destination);
    const near = ranges && (focusing || distance < ranges.regionView);
    let localModel: StreamAsset | undefined;
    let onLandmark = false;
    const landmarkRange = state.profile.landmarkRange;
    if ((ranges || selected) && distance < landmarkRange.regionView) {
      for (const { asset: place, distance } of nearbyChunks(
        landmarks,
        x,
        y,
        landmarkRange.landmarkRadius,
      )) {
        if (!ranges && place.id !== selected) continue;
        if (!layers[detailLayer('landmark-' + place.id)]) continue;
        localModel = manifest.landmarks.find((a) => a.id === place.id);
        if (localModel) {
          onLandmark = distance === 0;
          break;
        }
      }
    }
    const activePivot = focusing || state.subjectPivot;
    const selectionBounds =
      state.selectedBuilding?.modelBounds ?? state.selectedBuilding?.bounds;
    // Allow the same four metres around a selected building as its camera framing.
    const viewingBuilding =
      selectionBounds && distanceToBounds(selectionBounds, x, y) <= 4;
    const candidates =
      near && layers.buildings
        ? nearbyChunks(manifest.zones, x, y, ranges.buildingRadius)
        : [];
    // Keep in-flight building chunks ahead of new background work.
    candidates.sort(
      (a, b) =>
        Number(Boolean(queue.tasks.get(b.asset.id!)?.started)) -
        Number(Boolean(queue.tasks.get(a.asset.id!)?.started)),
    );
    const sports =
      ranges && layers.sports && distance < ranges.sportsView
        ? nearbyChunks(manifest.sports ?? [], x, y, ranges.sportsRadius)
        : [];
    const targetSport = sports[0]?.distance === 0 ? sports[0].asset : undefined;
    // Overlapping chunk envelopes can contain different buildings. Consult
    // only the member bounds of chunks covering the target, before an off-site landmark.
    const targetBlock =
      localModel && !onLandmark && !activePivot && !targetSport
        ? candidates.find(
            ({ distance, asset }) =>
              distance === 0 &&
              asset.featureIds?.some((id) => {
                const bounds = buildingBounds.get(id);
                return bounds && distanceToBounds(bounds, x, y) === 0;
              }),
          )?.asset
        : undefined;
    // A sidebar selection left by a free pan yields to the subject under the target.
    const viewingSelection =
      activePivot ||
      (selected === localModel?.id && !targetBlock && !targetSport);
    const foreground =
      viewingSelection && layers[detailLayer(currentKey)]
        ? manifest.landmarks.find((a) => a.id === selected)
        : undefined;
    const plan = planDetails({
      nearbyLandmark:
        localModel && localModel !== foreground
          ? ['landmark-' + localModel.id, localModel]
          : undefined,
      foreground: foreground ? [currentKey, foreground] : undefined,
      foregroundReady: loaded.has(currentKey),
      selectedBuildingId: viewingSelection || viewingBuilding ? selected : null,
      targetBlock,
      targetSport,
      roads:
        near && layers.roads
          ? nearbyChunks(
              manifest.infrastructure ?? [],
              x,
              y,
              ranges.roadRadius,
            ).map(({ asset }) => asset)
          : [],
      buildings: candidates.map(({ asset }) => asset),
      sports: sports.map(({ asset }) => asset),
      costs: geometryCosts,
      cap,
    });
    const wantedAssets = plan.assets;
    wanted.clear();
    wantedAssets.forEach(([key]) => wanted.add(key));
    if (
      manifest.treesNear &&
      layers.vegetation &&
      ranges &&
      distance < ranges.treePrefetch
    )
      wanted.add('trees-near');
    for (const key of queue.tasks.keys())
      if (!wanted.has(key)) queue.cancel(key);
    for (const key of failed.keys()) if (!wanted.has(key)) failed.delete(key);
    // Only an already resident selection may use leftover budget. Never fetch
    // a warm model or reserve space for a distant sidebar selection.
    if (foreground && loaded.has(currentKey)) {
      recentlySelected.delete(currentKey);
      recentlySelected.add(currentKey);
    }
    const warm =
      ranges &&
      [...recentlySelected]
        .reverse()
        .find(
          (key) =>
            !wanted.has(key) &&
            layers[detailLayer(key)] &&
            plan.allocation + (geometryCosts.get(key) ?? 0) <= cap,
        );
    for (const key of loaded.keys()) {
      if (!wanted.has(key) && key !== warm) release(key);
    }
    for (const [index, [key, a]] of wantedAssets.entries()) {
      loadDetail(a, key, index);
    }
    const loadNearTrees =
      wanted.has('trees-near') && !queue.tasks.has('trees-near') && nearTrees();
    if (loadNearTrees)
      void queue
        .enqueue('trees-near', Infinity, loadNearTrees)
        .catch((error) => {
          if (!disposed && error?.name !== 'AbortError') onFailed();
        });
    onReconciled();
  }
  return {
    loaded: loaded as ReadonlyMap<string, THREE.Group>,
    isWanted: (key: string) => wanted.has(key),
    get queued() {
      return queue.tasks.size;
    },
    reconcile,
    /** Download size of the resident details, from the manifest. */
    residentBytes(manifest: ModelManifest) {
      return [...loaded.keys()].reduce(
        (n, key) =>
          n +
          (manifest.landmarks.find((a) => 'landmark-' + a.id === key)?.bytes ??
            manifest.zones.find((a) => a.id === key)?.bytes ??
            manifest.infrastructure?.find((a) => a.id === key)?.bytes ??
            manifest.sports?.find((a) => a.id === key)?.bytes ??
            0),
        0,
      );
    },
    /** Decoded geometry of the resident details. */
    geometryBytes() {
      return [...loaded.keys()].reduce(
        (n, key) => n + (geometryCosts.get(key) ?? 0),
        0,
      );
    },
    /** A wanted detail failed and has not been retried. */
    hasFailures() {
      return [...failed.keys()].some((key) => wanted.has(key));
    },
    retry() {
      failed.clear();
    },
    /** Night windows add attributes lazily; include them in the budget. */
    remeasure() {
      for (const [key, detail] of loaded)
        geometryCosts.set(key, detailCost(detail));
    },
    dispose() {
      disposed = true;
      queue.dispose();
    },
  };
}
