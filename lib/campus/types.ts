import type { MessageKey } from './i18n';
import type { CameraSnapshot } from './share';
export type LayerKey =
  | 'buildings'
  | 'vegetation'
  | 'roads'
  | 'boundary'
  | 'water'
  | 'sports'
  | 'labels';
export type SelectionOrigin = 'manual' | 'tour' | 'restore';
export type Quality = 'auto' | 'fine' | 'smooth';
export type Preset = 'morning' | 'day' | 'evening' | 'night';
export type LandmarkView =
  | 'oblique'
  | 'front'
  | 'back'
  | 'top'
  | 'entrance'
  | 'rear-entrance';
export interface ViewportFrame {
  left: number;
  top: number;
  width: number;
  height: number;
}
export type Category =
  | 'academic'
  | 'living'
  | 'culture'
  | 'service'
  | 'infrastructure'
  | 'landmark';
/** Fields published to the page; see scripts/runtime-data.mjs. */
export interface Building {
  architecture?: {
    origin: [number, number];
    angle: number;
    bounds?: number[];
    parts?: { height: number; polygons: number[][][][] }[];
  };
  id: string;
  name: string;
  category: Category;
  center: [number, number];
  height: number;
  elevation: number;
  levels: number | null;
  insideCampus: boolean;
  landmark: string | null;
  polygons: number[][][][];
  bounds: number[];
  /** Full model footprint when the mapped building covers only part of the structure. */
  modelBounds?: number[];
}
export interface Landmark {
  modelingBasis: 'photo' | 'type' | 'inferred';
  placeKind?: 'gate' | 'bridge' | 'sculpture' | 'garden';
  /** Datum of a raised sculpture island above the terrain. */
  islandElevation?: number;
  pickPolygon?: number[][];
  approachPath?: number[][];
  additionalReferences?: string[];
  id: string;
  osmId?: string;
  name: string;
  category: Category;
  center: [number, number];
  height: number;
  elevation: number;
  bounds: number[];
  description: string;
  /** Estimated site extent [west, south, east, north], relative to center. */
  siteBoundsOffset?: [number, number, number, number];
  detail: string;
  sourceUrl: string;
  reference: string;
  distance: number;
  cameraOffset?: [number, number, number];
  frontBearing?: number;
  zone: string;
  osmEditedAt?: string;
}
export interface Overview {
  infrastructureSnapshotAt?: string;
  publicRoadMeters?: number;
  bridges?: number;
  snapshotAt: string;
  buildings: number;
  campusBuildings: number;
  landmarks: number;
  trees: number;
  estimatedHeights: number;
  layers: Record<string, number>;
}
export interface Metrics {
  postprocessing?: 'ready' | 'failed' | 'loading' | 'off';
  lakeReflection?: number;
  benchmark?: {
    orbiting: boolean;
    elapsedMs: number;
    sampleIndex: number;
    camera: {
      position: [number, number, number];
      target: [number, number, number];
      span: number;
    };
    viewport: number[];
    frame: ViewportFrame;
  };
  readyMs: number;
  captureReady: boolean;
  heapMiB: number | null;
  shadowUpdates?: number;
  fps: number;
  triangles: number;
  drawCalls: number;
  geometries: number;
  textures: number;
  pixelRatio: number;
  quality: string;
  automaticQualityLevel: number;
  shadows: boolean;
  nearTrees: boolean;
  detailBudgetMiB: number;
  loadedBytes: number;
  loadedDetails: string[];
  queuedDetails: number;
  residentDetailBytes: number;
  detailGeometryMiB: number;
}
export interface SceneController {
  setLocale: (locale: import('./i18n').Locale) => void;
  setHovered: (id: string | null) => void;
  focus: (id: string, origin?: SelectionOrigin) => void;
  landmarkView: (view: LandmarkView) => void;
  setOrbit: (on: boolean) => void;
  setViewport: (frame: ViewportFrame, reframe?: boolean) => void;
  setLayer: (key: LayerKey, on: boolean) => void;
  setPreset: (p: Preset) => void;
  setQuality: (q: Quality) => void;
  view: (v: 'overview' | 'top' | 'north') => void;
  /** 单击走一步，按住沿视线连续推进；松开即停。 */
  zoomStart: (direction: 1 | -1) => void;
  zoomStop: () => void;
  exportImage: (photo?: boolean) => Promise<void>;
  retry: () => void;
  dispose: () => void;
  getSnapshot: () => CameraSnapshot;
  restoreSnapshot: (snapshot: Partial<CameraSnapshot>) => void;
  frameViewpoint: (pose: Pick<CameraSnapshot, 'position' | 'target'>) => void;
  endViewpoint: () => void;
}
export const DEFAULT_LAYERS: Record<LayerKey, boolean> = {
  buildings: true,
  vegetation: true,
  roads: true,
  boundary: true,
  water: true,
  sports: true,
  labels: true,
};
export const CATEGORY_NAMES: Record<Category, MessageKey> = {
  academic: '教学',
  living: '生活',
  culture: '文体',
  service: '校园服务',
  infrastructure: '路桥',
  landmark: '校门',
};
