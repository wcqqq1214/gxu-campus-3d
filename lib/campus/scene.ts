import { loadCampusBoundary } from './boundary-data';
import { translate, type Locale, type Message } from './i18n';
import { streetLayer } from './streetscape';
import { createNightStyle } from './night';
import { courtReflections } from './court-reflections';
import { plazaReflection } from './time-reflection';
import { createPalette } from './palette';
import { createLake } from './lake';
import { createSky, fogRange } from './sky';
import { campusRenderer, createSceneLighting } from './scene-lighting';
import {
  getPlaceSearchIndex,
  isFeaturedBuilding,
  searchableBuildings,
} from './navigation';
import * as THREE from 'three';
import { bindMapNavigation } from './scene-navigation';
import {
  MIN_ORBIT_DISTANCE,
  MAX_ORBIT_DISTANCE,
  liftAboveGround,
} from './map-navigation';
import { orbitSurfaceDistance } from './orbit-surface';
import { createNavigationGround } from './navigation-ground';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createConvexCulling } from './convex-culling';
import { restoreSubjectPivot, type CameraSnapshot } from './share';
import { fetchJson } from './streaming';
import {
  asset,
  type BasePrefetch,
  type ModelManifest as Manifest,
} from './boot';
import {
  benchmarkOrbitEnabled,
  buildingPose,
  campusOverviewPoints,
  composeProjection,
  frameSharedCamera,
  landmarkPose,
  orbitPose,
  overviewPose,
  viewPose,
  type MapView,
} from './camera';
import { createModelLayers } from './scene-layers';
import { QualityControl } from './quality';
import { FramePacer, FrameStats } from './frame-pacing';
import { BenchmarkOrbit } from './benchmark-orbit';
import { disposeObject, freezeStaticTransforms } from './resources';
import { batchBaseCampus, type BaseBatchController } from './campus-batching';
import { createBoundary } from './boundary';
import { createContextStyle } from './context-style';
import { createModelLoader, matchGround, refineBase } from './scene-base';
import { createDetailStreaming } from './scene-details';
import { createSceneEffects } from './scene-effects';
import {
  createModelPipeline,
  foregroundProgress,
  type LoadProgress,
} from './scene-models';
import { createSceneTrees } from './scene-trees';
import { createSceneExport } from './scene-export';
import { createSceneLabels } from './scene-labels';
import { labelOcclusion } from './labels';
import { createScenePicking, forwardOverlayWheel } from './scene-pointer';
import { THIRD_TEACHING } from './teaching-three-outline';
import {
  clearSelection,
  highlightLandmark,
  highlightBuilding,
} from './scene-selection';
import type {
  Building,
  Landmark,
  Quality,
  Preset,
  SceneController,
  Metrics,
  LandmarkView,
  ViewportFrame,
} from './types';
interface Callbacks {
  onStatus: (message: Message, error?: boolean, progress?: number) => void;
  onReady: () => void;
  onHover: (id: string | null) => void;
  onSelect: (
    id: string | null,
    origin?: import('./types').SelectionOrigin,
  ) => void;
  onInteract: () => void;
  /** Optional: building the report is skipped when nobody reads it. */
  onMetrics?: (m: Metrics) => void;
  onOrbit: (on: boolean) => void;
  onCamera: (snapshot: CameraSnapshot) => void;
}
export function createScene(
  host: HTMLElement,
  buildings: Building[],
  landmarks: Landmark[],
  callbacks: Callbacks,
  /** Consumed by the first initialization only; retries fetch again. */
  prefetch?: BasePrefetch,
): SceneController {
  let locale: Locale = 'zh';
  const t = (
    source: import('./i18n').MessageKey,
    values?: Record<string, string | number>,
  ) => translate(locale, source, values);
  const benchmarkOrbit = benchmarkOrbitEnabled(location.search);
  const scene = new THREE.Scene();
  let convexCulling: ReturnType<typeof createConvexCulling> | null = null;
  let convexPreparation: ReturnType<typeof setTimeout> | undefined;
  const contextStyle = createContextStyle(buildings);
  const palette = createPalette(buildings);
  const sky = createSky();
  const plaza = plazaReflection(() => {
    dirty = true;
  });
  const courts = courtReflections(() => {
    dirty = true;
  });
  const nightStyle = createNightStyle(
    sky.texture,
    contextStyle.surroundings,
    plaza,
    courts,
  );
  const dynamic = new THREE.Group();
  scene.add(dynamic);
  const lake = createLake(contextStyle.foliage, dynamic);
  scene.background = sky.texture;
  scene.fog = sky.fog;
  const renderer = campusRenderer();
  let shadowUpdates = 0;
  const canvas = renderer.domElement;
  canvas.setAttribute(
    'aria-label',
    '广西大学三维校园，方向键或 WASD 贴地平移，加减键缩放，Q 和 E 旋转，Home返回全景',
  );
  canvas.tabIndex = 0;
  host.appendChild(canvas);
  const camera = new THREE.PerspectiveCamera(41, 1, 1, 30000);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.09;
  controls.screenSpacePanning = false;
  controls.minDistance = MIN_ORBIT_DISTANCE;
  controls.maxDistance = MAX_ORBIT_DISTANCE;
  controls.maxPolarAngle = Math.PI * 0.475;
  controls.minPolarAngle = 0.02;
  controls.mouseButtons = {
    LEFT: THREE.MOUSE.ROTATE,
    MIDDLE: THREE.MOUSE.DOLLY,
    RIGHT: THREE.MOUSE.PAN,
  };
  const releaseWheel = forwardOverlayWheel(host.parentElement ?? host, canvas);
  const lighting = createSceneLighting(scene, renderer);
  const { layers, detailLayer, orbitRoots, syncModels } =
    createModelLayers(landmarks);
  const boundaryRoot = new THREE.Group();
  let overviewPoints: THREE.Vector3[] | null = null;
  scene.add(boundaryRoot);
  let boundaryReady = false,
    boundaryLoading = false,
    boundaryFailed = false;

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(30000, 30000),
    new THREE.MeshStandardMaterial({ color: '#b8c9a9', roughness: 1 }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -22;
  scene.add(ground);
  scene.environment = sky.texture;
  scene.environmentIntensity = 0.24;
  const loader = createModelLoader();
  let manifest: Manifest | null = null;
  let pendingPrefetch = prefetch;
  let baseRoot: THREE.Group | null = null;
  let baseBatches: BaseBatchController | null = null;
  let baseRefined = false;
  const baseAnchors = new Map<string, THREE.Vector3>();
  let disposed = false;
  let preset: Preset = 'day';
  let selected: string | null = null;
  let hovered: string | null = null;
  let initialReady = false;
  let readyMs = 0;
  let loop = 0;
  let modeSmooth = false;
  const qualityControl = new QualityControl();
  let profile = qualityControl.profile();
  const effects = createSceneEffects({
    renderer,
    scene,
    camera,
    night: () => preset === 'night',
    onReady: () => {
      dirty = true;
    },
  });
  const syncEffects = () => effects.sync(profile.postprocessing, initialReady);
  function renderScene() {
    if (
      lake.syncPlanting(
        scene,
        camera.position,
        layers.water && layers.vegetation,
      )
    )
      renderer.shadowMap.needsUpdate = true;
    const cull = modeSmooth && !renderer.shadowMap.enabled && !lake.settled;
    streets.current?.prepare(camera, profile.level);
    streets.fittings?.prepare(camera, profile.level, details.loaded);
    if (!convexCulling) return drawScene();
    convexCulling.render(camera, cull, drawScene);
  }
  function drawScene() {
    if (scene.fog instanceof THREE.Fog) {
      Object.assign(
        scene.fog,
        fogRange(
          preset,
          camera.position.distanceTo(controls.target),
          camera.position.y,
        ),
      );
    }
    renderer.setRenderTarget(null);
    renderer.info.reset();
    if (renderer.shadowMap.enabled && renderer.shadowMap.needsUpdate)
      shadowUpdates++;
    lake.render(
      renderer,
      scene,
      camera,
      layers.water && (qualityControl.quality === 'fine' || lake.settled),
      (mirror) => trees.prepare(camera, lighting.casterFrustum(), mirror, profile.level),
    );
    if (!effects.render()) renderer.render(scene, camera);
  }
  let lastFrame = 0;
  let benchmarkRun: BenchmarkOrbit | null = null;
  const framePacer = new FramePacer();
  const stats = new FrameStats(performance.now());
  let poseChanged = false;
  let dirty = true;
  let pendingRequest = 0;
  let frame: ViewportFrame = {
    left: 20,
    top: 100,
    width: Math.max(200, host.clientWidth - 100),
    height: Math.max(200, host.clientHeight - 160),
  };
  // UI occlusion can change without changing the current camera composition.
  let cameraFrame = frame;
  let fixedEye = false;
  let framedWidth = host.clientWidth;
  let framedHeight = host.clientHeight;
  let selectedView: LandmarkView = 'oblique';
  let autoFramed = true;
  let orbiting = false;
  let restoredPose: Partial<CameraSnapshot> | null = null;
  let frameReady = false;
  let cameraChanged = true;
  let cameraSampleAt = 0;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let baseLoading = false;
  const lifecycle = new AbortController();
  const streets = streetLayer(scene, contextStyle, lifecycle.signal, () => {
    models.applyLighting(scene);
    applyLayers();
    updateLoadStatus();
  });
  const progresses = new Map<string, LoadProgress>();
  let tween: {
    from: THREE.Vector3;
    to: THREE.Vector3;
    fromTarget: THREE.Vector3;
    toTarget: THREE.Vector3;
    start: number;
  } | null = null;
  const multiDraw = renderer.extensions.has('WEBGL_multi_draw');
  const models = createModelPipeline({
    multiDraw,
    loader,
    palette,
    contextStyle,
    nightStyle,
    landmarks,
    preset: () => preset,
    lifetime: lifecycle.signal,
    onProgress: (key, progress) => {
      if (progress) progresses.set(key, progress);
      else progresses.delete(key);
      updateLoadStatus();
    },
  });
  const trees = createSceneTrees({
    foliage: contextStyle.foliage,
    onDensity: (sectors) => contextStyle.setTrees(sectors),
    scene,
    lifetime: lifecycle.signal,
    nightStyle,
    night: () => preset === 'night',
    load: (a, key, signal) => models.load(a, key, signal),
    onLoaded: () => {
      setQuality(qualityControl.quality);
      applyLayers();
    },
    onSettled: () => {
      pendingRequest = performance.now();
    },
  });
  const details = createDetailStreaming({
    scene,
    root: dynamic,
    layers,
    landmarks,
    buildings,
    detailLayer,
    view: () => ({
      manifest,
      ready: initialReady,
      selected,
      selectedBuilding: selected ? namedBuildings.get(selected) : undefined,
      subjectPivot: navigation.subjectPivot,
      profile,
      // A flight selects details around its destination, not the passing campus area.
      target: tween?.toTarget ?? controls.target,
      camera: tween?.to ?? camera.position,
    }),
    load: (a, key, signal) => models.load(a, key, signal),
    nearTrees: () => trees.nearLoader(manifest),
    onAttached: (key) => {
      if (key.startsWith('landmark-'))
        updateLabelAnchors(key.slice('landmark-'.length));
      if (key === 'landmark-' + selected && autoFramed && !orbiting)
        frameLandmark();
    },
    onReleased: (key) => {
      if (key.startsWith('landmark-'))
        updateLabelAnchors(key.slice('landmark-'.length));
    },
    onSettled: () => {
      pendingRequest = performance.now();
    },
    onFailed: updateLoadStatus,
    onReconciled: () => {
      applyLayers();
      updateLoadStatus();
    },
  });
  const blocked = labelOcclusion(buildings);
  const labels = createSceneLabels({
    host,
    blocked,
    landmarks: getPlaceSearchIndex(buildings, landmarks).stops,
    invalidate: () => {
      dirty = true;
    },
    onHover: setHovered,
    onChoose: (id) => {
      callbacks.onInteract();
      focus(id);
    },
  });
  const labelHidden = (l: Landmark | Building) =>
    !layers[detailLayer('landmark-' + l.id)];
  const orbitOffset = new THREE.Vector3();
  const orbitAxis = new THREE.Vector3(0, 1, 0);
  function setLocale(value: Locale) {
    locale = value;
    canvas.setAttribute(
      'aria-label',
      t(
        '广西大学三维校园，方向键或 WASD 贴地平移，加减键缩放，Q 和 E 旋转，Home返回全景',
      ),
    );
    labels.setLocale(value);
  }
  function updateLabelAnchors(id?: string) {
    if (baseBatches) {
      for (const l of landmarks) {
        if (id && l.id !== id) continue;
        const key = 'landmark-' + l.id;
        const detail = details.loaded.get(key);
        if (detail?.visible) {
          labels.updateAnchors(() => detail, l.id);
        } else {
          const cached = baseAnchors.get(l.id);
          if (cached) labels.setAnchor(l.id, cached);
        }
      }
      return;
    }
    labels.updateAnchors((key) => {
      const detail = details.loaded.get(key);
      return detail?.visible ? detail : baseRoot?.getObjectByName(key);
    }, id);
  }
  function setHovered(id: string | null) {
    if (hovered === id) return;
    hovered = id;
    labels.setHovered(id);
    callbacks.onHover(id);
    dirty = true;
  }
  const namedBuildings = new Map(
    searchableBuildings(buildings, landmarks).map((b) => [b.id, b]),
  );
  const picking = createScenePicking({
    canvas,
    camera,
    buildings,
    landmarks,
    layers,
    moving: () => Boolean(tween),
    onHover: setHovered,
    onPick: (id) => focus(id),
  });
  const terrain = createNavigationGround(ground.position.y);
  const navigation = bindMapNavigation(
    canvas,
    camera,
    controls,
    terrain,
    (direction, far) =>
      orbitSurfaceDistance(
        camera.position,
        direction,
        far,
        orbitRoots(baseRoot, details.loaded),
      ),
    () => {
      restoredPose = null;
      tween = null;
      autoFramed = false;
      if (orbiting) setOrbit(false);
      endViewpoint();
      callbacks.onInteract();
      dirty = true;
    },
    () => view('overview'),
    () => reduced.matches,
    lifecycle.signal,
  );
  const highlight = new THREE.Group();
  scene.add(highlight);
  function updateFlightCamera() {
    liftAboveGround(camera.position, terrain);
    controls.update();
  }
  function moveTo(
    target: THREE.Vector3,
    position: THREE.Vector3,
    subject = Boolean(selected),
  ) {
    navigation.reset(subject);
    dirty = true;
    tween = null;
    if (reduced.matches) {
      controls.target.copy(target);
      camera.position.copy(position);
      updateFlightCamera();
    } else
      tween = {
        from: camera.position.clone(),
        to: position,
        fromTarget: controls.target.clone(),
        toTarget: target,
        start: performance.now(),
      };
  }
  function jumpTo(pose: { target: THREE.Vector3; position: THREE.Vector3 }) {
    navigation.reset(Boolean(selected));
    tween = null;
    controls.target.copy(pose.target);
    camera.position.copy(pose.position);
    updateFlightCamera();
    dirty = true;
  }
  function focus(
    id: string,
    origin: import('./types').SelectionOrigin = 'manual',
  ) {
    const l = landmarks.find((l) => l.id === id);
    if (!l) {
      if (namedBuildings.has(id)) focusBuilding(id, origin);
      return;
    }
    setHovered(null);
    selected = id;
    restoredPose = null;
    selectedView = 'oblique';
    autoFramed = true;
    setOrbit(false);
    composeViewport();
    frameLandmark();
    highlightLandmark(highlight, l);
    callbacks.onSelect(id, origin);
    details.reconcile(true);
  }
  function focusBuilding(
    id: string,
    origin: import('./types').SelectionOrigin = 'manual',
  ) {
    const b = namedBuildings.get(id)!;
    picking.clearHover();
    selected = id;
    restoredPose = null;
    selectedView = 'oblique';
    autoFramed = true;
    setOrbit(false);
    composeViewport();
    frameLandmark();
    highlightBuilding(highlight, b, baseRoot, manifest?.zones ?? []);
    callbacks.onSelect(id, origin);
    details.reconcile(true);
  }
  function frameLandmark(animate = true) {
    const place = landmarks.find((p) => p.id === selected);
    const building = place ? undefined : namedBuildings.get(selected ?? '');
    const viewport = { width: host.clientWidth, height: host.clientHeight };
    const architecture = buildings.find(
      (b) => b.landmark === selected,
    )?.architecture;
    const pose = building
      ? buildingPose(
          building,
          selectedView,
          cameraFrame,
          viewport,
          camera.fov,
          blocked,
        )
      : place
        ? landmarkPose(
            place,
            selectedView,
            {
              model: details.loaded.get('landmark-' + place.id),
              anchor: labels.anchor(place.id),
              architecture,
            },
            cameraFrame,
            viewport,
            camera.fov,
          )
        : null;
    if (!pose) return;
    if (animate) moveTo(pose.target, pose.position);
    else jumpTo(pose);
  }
  function landmarkView(value: LandmarkView) {
    restoredPose = null;
    setOrbit(false);
    selectedView = value;
    composeViewport();
    autoFramed = true;
    frameLandmark();
  }
  function setOrbit(on: boolean) {
    restoredPose = null;
    const place =
      landmarks.find((p) => p.id === selected) ??
      (selected && isFeaturedBuilding(selected)
        ? namedBuildings.get(selected)
        : undefined);
    orbiting = Boolean(on && place && !reduced.matches);
    benchmarkRun = null;
    callbacks.onOrbit(orbiting);
    if (orbiting && place) {
      composeViewport();
      selectedView = 'oblique';
      // Asset bounds change during calibration. A benchmark must retain the
      // explicit shared camera instead of fitting each asset set differently.
      if (benchmarkOrbit) {
        tween = null;
        // Compare the same orbit directions across reloads. Otherwise the
        // page's existing 1.5 s metrics timer gives each run a different phase.
        const startedAt = performance.now();
        benchmarkRun = new BenchmarkOrbit(
          startedAt,
          camera.position.clone().sub(controls.target),
        );
        lastFrame = startedAt;
        stats.restart(startedAt);
        return;
      }
      const fit = orbitPose(
        place,
        details.loaded.get('landmark-' + place.id),
        cameraFrame,
        { width: host.clientWidth, height: host.clientHeight },
      );
      moveTo(fit.target, fit.position);
    }
  }
  function composeViewport(keepEye = false) {
    cameraFrame = frame;
    fixedEye = keepEye;
    composeProjection(
      camera,
      frame,
      host.clientWidth,
      host.clientHeight,
      fixedEye,
    );
    cameraChanged = true;
    dirty = true;
  }
  function setViewport(value: ViewportFrame, reframe = false) {
    frame = value;
    const resized =
      framedWidth !== host.clientWidth || framedHeight !== host.clientHeight;
    dirty = true;
    // Only saved photos refit the lens on a panel toggle. Keep the projection
    // unchanged during normal navigation, orbits and in-flight tweens.
    if (frameReady && !resized && !reframe && !fixedEye) return;
    frameReady = true;
    framedWidth = host.clientWidth;
    framedHeight = host.clientHeight;
    composeViewport(fixedEye);
    if (restoredPose?.position) applyRestoredPose();
    else if (orbiting) setOrbit(true);
    else if (selected && autoFramed) frameLandmark();
    else if (!selected && autoFramed) overview();
    dirty = true;
  }
  function visibleTangent() {
    return (
      (Math.tan((camera.fov * Math.PI) / 360) *
        Math.min(cameraFrame.width, cameraFrame.height)) /
      (camera.zoom * host.clientHeight)
    );
  }
  function getSnapshot(): CameraSnapshot {
    return {
      selected,
      subjectPivot: navigation.subjectPivot,
      view: autoFramed && !orbiting ? selectedView : null,
      preset,
      position: camera.position.toArray() as CameraSnapshot['position'],
      target: controls.target.toArray() as CameraSnapshot['target'],
      span: camera.position.distanceTo(controls.target) * visibleTangent(),
    };
  }
  function applyRestoredPose() {
    if (!restoredPose?.position || !restoredPose.target || !restoredPose.span)
      return;
    const target = new THREE.Vector3(...restoredPose.target);
    tween = null;
    autoFramed = false;
    navigation.reset(restoreSubjectPivot(restoredPose));
    controls.target.copy(target);
    frameSharedCamera(
      camera,
      cameraFrame,
      host.clientHeight,
      target,
      new THREE.Vector3(...restoredPose.position),
      restoredPose.span,
      controls.minDistance,
      controls.maxDistance,
    );
    liftAboveGround(camera.position, terrain, controls.target);
    controls.update();
    dirty = true;
  }
  function clearRestoredPlace() {
    setOrbit(false);
    setHovered(null);
    if (!selected) return;
    selected = null;
    clearSelection(highlight);
    callbacks.onSelect(null, 'restore');
  }
  function restoreSnapshot(snapshot: Partial<CameraSnapshot>) {
    if (snapshot.preset) setPreset(snapshot.preset);
    if (snapshot.viewpoint && snapshot.position && snapshot.target) {
      frameViewpoint({ position: snapshot.position, target: snapshot.target });
      return;
    }
    if (snapshot.selected) {
      focus(snapshot.selected, 'restore');
      if (snapshot.view) landmarkView(snapshot.view);
    } else if (snapshot.position && selected) {
      clearRestoredPlace();
      composeViewport();
    }
    if (!snapshot.position && !snapshot.selected) return;
    restoredPose = snapshot.position ? snapshot : null;
    if (frameReady) applyRestoredPose();
  }
  function frameViewpoint(pose: Pick<CameraSnapshot, 'position' | 'target'>) {
    clearRestoredPlace();
    autoFramed = false;
    composeViewport(true);
    jumpTo({
      position: new THREE.Vector3(...pose.position),
      target: new THREE.Vector3(...pose.target),
    });
    if (qualityControl.setStill(true)) applyQuality();
    details.reconcile(true);
  }
  function endViewpoint() {
    if (qualityControl.setStill(false)) applyQuality();
  }
  function overview(animate = true) {
    const pose = overviewPose(overviewPoints, cameraFrame, {
      width: host.clientWidth,
      height: host.clientHeight,
    });
    if (animate) moveTo(pose.target, pose.position);
    else jumpTo(pose);
  }
  overview(false);
  function syncRoadLights() {
    streets.current?.sync(
      layers.vegetation,
      layers.roads,
      preset === 'night',
      renderer.getPixelRatio(),
    );
  }
  function syncReflections() {
    courts.setActive(
      preset === 'day' &&
        !modeSmooth &&
        layers.vegetation &&
        layers.buildings &&
        layers.roads &&
        layers.water,
      details.loaded,
    );
  }
  function applyLayers() {
    streets.showDetails(layers);
    models.showCarContacts(layers.roads);
    syncModels(baseRoot, details, modeSmooth, updateLabelAnchors);
    baseBatches?.syncVisibility();
    syncRoadLights();
    boundaryRoot.visible = layers.boundary;
    contextStyle.setLayers(layers.buildings, layers.vegetation);
    syncReflections();
    trees.setVisible(layers.vegetation);
    labels.setVisible(layers.labels);
    highlight.visible = layers[detailLayer('landmark-' + selected)];
    // Model attach/release, tree density, quality and layer changes all arrive here.
    renderer.shadowMap.needsUpdate = true;
    dirty = true;
  }
  function updateLoadStatus() {
    if (disposed) return;
    const foreground = foregroundProgress(progresses, selected);
    if (foreground)
      callbacks.onStatus(foreground.message, false, foreground.fraction);
    else if (!initialReady) {
      // A planting plan may still be in flight after the GLBs finish. Do
      // not leave a completed model's byte counter on the loading screen.
      if (baseLoading && manifest) {
        if (!trees.loaded && !trees.failed(false))
          callbacks.onStatus('正在加载树木');
        else if (streets.pending) callbacks.onStatus('正在加载道路绿化');
      }
    } else if (boundaryFailed && layers.boundary)
      callbacks.onStatus('校园边界加载失败，可重试', true);
    else if (trees.failed(details.isWanted('trees-near')))
      callbacks.onStatus('部分树木加载失败，可重试', true);
    else if (details.hasFailures() || streets.failed)
      callbacks.onStatus('部分细节加载失败，可重试', true);
    else callbacks.onStatus('');
  }
  async function loadBoundary() {
    if (boundaryLoading || boundaryReady || disposed) return;
    boundaryLoading = true;
    try {
      const data = await loadCampusBoundary(lifecycle.signal);
      if (disposed) return;
      boundaryRoot.add(createBoundary(data));
      contextStyle.setBoundary(data);
      overviewPoints = campusOverviewPoints(data.rings, buildings, landmarks);
      if (!selected && autoFramed && !restoredPose?.position) overview();
      boundaryReady = true;
      boundaryFailed = false;
      applyLayers();
    } catch {
      if (!disposed) boundaryFailed = true;
    } finally {
      boundaryLoading = false;
      if (!disposed) updateLoadStatus();
    }
  }
  async function initialize() {
    if (baseLoading || initialReady) return;
    baseLoading = true;
    callbacks.onStatus('正在加载校园…');
    // A failed prefetch is not reused: retries go through the normal fetches.
    const boot = pendingPrefetch;
    pendingPrefetch = undefined;
    let gltf: { scene: THREE.Group };
    try {
      manifest = await (boot?.manifest ??
        fetchJson<Manifest>(asset('data/models.json'), lifecycle.signal));
      if (disposed) return;
      // Publish the base and both tree layers together. Their independent
      // retry states keep the map usable if a planting request failed.
      const [base] = await Promise.allSettled([
        models.load(manifest.base, 'base', lifecycle.signal, boot),
        trees.load(manifest),
        streets.loadPlanting(),
      ]);
      if (base.status === 'rejected') throw base.reason;
      gltf = base.value;
    } catch {
      if (!disposed) callbacks.onStatus('校园加载失败，请检查网络后重试', true);
      return;
    } finally {
      baseLoading = false;
    }
    if (disposed) {
      disposeObject(gltf.scene);
      return;
    }
    baseRoot = gltf.scene;
    scene.add(baseRoot);
    freezeStaticTransforms(baseRoot);
    lake.attach(baseRoot);
    // A search or restored selection can precede the first model.
    if (selected === THIRD_TEACHING)
      highlightBuilding(
        highlight,
        namedBuildings.get(selected)!,
        baseRoot,
        manifest?.zones ?? [],
      );
    terrain.attach(baseRoot);
    liftAboveGround(camera.position, terrain, controls.target);
    updateLabelAnchors();
    for (const l of landmarks)
      baseAnchors.set(l.id, labels.anchor(l.id).clone());
    matchGround(ground, baseRoot, {
      nightStyle,
      contextStyle,
      night: preset === 'night',
    });
    initialReady = true;
    syncEffects();
    readyMs = Math.round(performance.now());
    applyLayers();
    callbacks.onReady();
    updateLoadStatus();
    // Publish and paint the base before optional CPU-side colour/normal refinement.
    // No additional model or texture transfer; deferred work keeps startup latency flat.
    requestAnimationFrame(() => {
      if (disposed) return;
      const refine = async () => {
        if (disposed || !baseRoot) return;
        if (!(await refineBase(baseRoot, palette, () => disposed))) return;
        const batches = await batchBaseCampus(baseRoot, {
          spatialRoads: multiDraw,
          nightStyle,
          night: () => preset === 'night',
          isCancelled: () => disposed,
        });
        if (disposed || !baseRoot) return;
        baseBatches = batches;
        for (const batch of batches.meshes) freezeStaticTransforms(batch);
        baseRefined = true;
        applyLayers();
        renderer.shadowMap.needsUpdate = true;
        dirty = true;
      };
      if ('requestIdleCallback' in window)
        window.requestIdleCallback(refine, { timeout: 1500 });
      else setTimeout(refine, 0);
    });
    void loadBoundary();
    streets.loadDetails(manifest.fitments, models.load);
    details.reconcile();
  }
  function setQuality(q: Quality) {
    if (qualityControl.select(q)) effects.resetFailure();
    applyQuality();
  }
  function applyQuality() {
    profile = qualityControl.profile();
    modeSmooth = profile.level === 2;
    renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, profile.pixelRatio) *
        profile.resolutionScale,
    );
    lighting.setShadows(profile.shadows);
    syncEffects();
    trees.configure(profile.treeDensity, profile.nearTrees);
    dirty = true;
    applyLayers();
    details.reconcile();
  }
  function setPreset(p: Preset) {
    preset = p;
    scene.fog = sky.setPreset(p);
    plaza.setPreset(p);
    syncReflections();
    lighting.setPreset(p);
    effects.setNight(p === 'night');
    syncRoadLights();
    labels.setLight(p);
    models.applyLighting(scene);
    if (p === 'night') {
      // Pane attributes are created lazily; include them in the existing LOD budget.
      details.remeasure();
      details.reconcile();
    }
    dirty = true;
  }
  function view(v: 'overview' | MapView) {
    restoredPose = null;
    setOrbit(false);
    if (v === 'overview') {
      setHovered(null);
      composeViewport();
      autoFramed = true;
      selected = null;
      callbacks.onSelect(null);
      clearSelection(highlight);
      overview();
      details.reconcile();
      return;
    }
    autoFramed = false;
    composeViewport();
    const pose = viewPose(v, controls.target, camera.position);
    moveTo(pose.target, pose.position, navigation.subjectPivot);
  }
  controls.addEventListener('change', () => {
    poseChanged = true;
    cameraChanged = true;
    dirty = true;
    pendingRequest = performance.now();
  });
  function resize() {
    const rect = host.getBoundingClientRect();
    labels.resize(rect.width, rect.height);
    const w = host.clientWidth,
      h = host.clientHeight;
    renderer.setSize(w, h);
    // Preserve the current optical centre until the measured viewport arrives.
    // ResizeObserver may also fire without an actual canvas size change.
    const previousView = camera.view;
    camera.setViewOffset(
      w,
      h,
      previousView ? (previousView.offsetX * w) / previousView.fullWidth : 0,
      previousView ? (previousView.offsetY * h) / previousView.fullHeight : 0,
      w,
      h,
    );
    setQuality(qualityControl.quality);
    dirty = true;
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();
  function metrics(): Metrics {
    const mem = (
      performance as Performance & { memory?: { usedJSHeapSize: number } }
    ).memory;
    return {
      readyMs,
      captureReady:
        initialReady &&
        courts.ready() &&
        plaza.ready() &&
        baseRefined &&
        trees.loaded &&
        !streets.pending &&
        !streets.failed &&
        !details.hasFailures() &&
        !trees.failed(details.isWanted('trees-near')) &&
        !pendingRequest &&
        !lake.pending &&
        !details.queued &&
        !tween &&
        effects.status !== 'loading',
      postprocessing: effects.status,
      lakeReflection: lake.strength,
      ...(benchmarkOrbit
        ? {
            benchmark: {
              orbiting,
              elapsedMs: benchmarkRun?.elapsedMs ?? 0,
              sampleIndex: benchmarkRun?.sampleIndex ?? 0,
              camera: getSnapshot(),
              viewport: [host.clientWidth, host.clientHeight],
              frame: { ...cameraFrame },
            },
          }
        : {}),
      heapMiB: mem ? Math.round(mem.usedJSHeapSize / 1048576) : null,
      shadowUpdates,
      fps: Math.round(stats.fps),
      triangles: renderer.info.render.triangles,
      drawCalls: renderer.info.render.calls,
      geometries: renderer.info.memory.geometries,
      textures: renderer.info.memory.textures,
      pixelRatio: renderer.getPixelRatio(),
      quality: ['精细', '均衡', '流畅'][profile.level],
      automaticQualityLevel: qualityControl.automaticLevel,
      shadows: profile.shadows,
      nearTrees: profile.nearTrees,
      detailBudgetMiB: profile.detailBudgetMiB,
      loadedBytes: models.loadedBytes,
      loadedDetails: [...details.loaded.keys()],
      queuedDetails: details.queued,
      residentDetailBytes: manifest ? details.residentBytes(manifest) : 0,
      detailGeometryMiB:
        Math.round((details.geometryBytes() / 1048576) * 10) / 10,
    };
  }
  function animate(time: number) {
    if (disposed) return;
    loop = requestAnimationFrame(animate);
    if (!framePacer.shouldUpdate(time, profile.maxFps)) return;
    navigation.step(time);
    const moving = controls.update();
    if (orbiting && !tween) {
      if (reduced.matches) setOrbit(false);
      else {
        const offset = benchmarkRun
          ? benchmarkRun.position(time)
          : orbitOffset
              .subVectors(camera.position, controls.target)
              .applyAxisAngle(
                orbitAxis,
                Math.min(0.05, (time - lastFrame) / 1000) * 0.13,
              );
        camera.position.copy(controls.target).add(offset);
        camera.lookAt(controls.target);
        dirty = true;
      }
    }
    if (tween) {
      const f = Math.min(1, (time - tween.start) / 1300);
      const e = 1 - (1 - f) ** 3;
      camera.position.lerpVectors(tween.from, tween.to, e);
      controls.target.lerpVectors(tween.fromTarget, tween.toTarget, e);
      updateFlightCamera();
      if (f === 1) tween = null;
      dirty = true;
    }
    // Input handlers may update OrbitControls before this tick. Only actual
    // camera motion should drive adaptive quality, not GLB arrival intervals.
    const inMotion = Boolean(moving || poseChanged || orbiting || tween);
    poseChanged = false;
    if (
      initialReady &&
      qualityControl.updateCloseup(
        time,
        camera.position.distanceTo(controls.target),
        inMotion,
        Boolean(orbiting || tween),
      )
    )
      applyQuality();
    if (!inMotion) stats.pause();
    if (
      initialReady &&
      lake.updateRest(
        time,
        camera,
        inMotion,
        profile.idleReflections && layers.water,
      )
    )
      dirty = true;
    if (initialReady && (dirty || moving || tween)) {
      cameraChanged = true;
      // Campus meshes reach 105 m. A third of the clearance above 120 m
      // resolves thin finishes while keeping labels beyond twice the near
      // distance (NDC z >= 0), even at the edge of the shifted 41° view.
      const near = Math.max(1, (camera.position.y - 120) / 3);
      if (camera.near !== near) {
        camera.near = near;
        camera.updateProjectionMatrix();
      }
      lighting.fit(
        controls.target,
        camera.position.distanceTo(controls.target),
        preset,
      );
      if (
        trees.updateLOD(camera.position, profile.detailRanges?.treeSector ?? 0)
      )
        renderer.shadowMap.needsUpdate = true;
      if (inMotion && layers.water && !reduced.matches)
        lake.advance(time - lastFrame);
      renderScene();
      // Paint the complete geometry first. Only the shadow-free smooth tier
      // needs this CPU-side optimisation; switching away cancels its need.
      if (
        baseRoot &&
        baseRefined &&
        modeSmooth &&
        !convexCulling &&
        convexPreparation === undefined
      ) {
        convexPreparation = setTimeout(() => {
          convexPreparation = undefined;
          if (disposed || !baseRoot || !modeSmooth) return;
          convexCulling = createConvexCulling(baseRoot);
          dirty = true;
        }, 0);
      }
      dirty = false;
      lastFrame = time;
      if (inMotion) stats.rendered(time, true);
      labels.layout(camera, {
        hovered,
        selected,
        frame,
        hidden: labelHidden,
        buildingsVisible: layers.buildings,
      });
    }

    if (cameraChanged && time - cameraSampleAt > 200) {
      callbacks.onCamera(getSnapshot());
      cameraSampleAt = time;
      cameraChanged = false;
    }
    if (benchmarkRun ? benchmarkRun.sampleDue() : stats.due(time)) {
      const activeFrames = stats.sample(time);
      callbacks.onMetrics?.(metrics());
      if (qualityControl.sample(stats.fps, activeFrames, inMotion))
        applyQuality();
    }
    if (
      manifest &&
      initialReady &&
      pendingRequest &&
      time - pendingRequest > 450
    ) {
      pendingRequest = 0;
      details.reconcile();
    }
  }
  loop = requestAnimationFrame(animate);
  void initialize();
  const onLost = (event: Event) => {
    event.preventDefault();
    callbacks.onStatus('图形显示中断，恢复后将自动重绘，也可刷新页面', true);
  };
  const onRestored = () => {
    callbacks.onStatus('');
    renderer.shadowMap.autoUpdate = false;
    renderer.shadowMap.needsUpdate = true;
    dirty = true;
  };
  canvas.addEventListener('webglcontextlost', onLost);
  canvas.addEventListener('webglcontextrestored', onRestored);
  return {
    focus,
    setHovered,
    landmarkView,
    setOrbit,
    setViewport,
    setLayer: (key, on) => {
      if (!on) setHovered(null);
      layers[key] = on;
      applyLayers();
      if (
        key === 'buildings' ||
        key === 'roads' ||
        key === 'sports' ||
        key === 'vegetation'
      )
        details.reconcile();
      if (key === 'boundary' && on) void loadBoundary();
      updateLoadStatus();
    },
    setPreset,
    setQuality,
    view,
    zoomStart: (direction: 1 | -1) => navigation.zoomPress(direction),
    zoomStop: () => navigation.zoomRelease(),
    exportImage: createSceneExport({
      renderer,
      camera,
      sync: () => {
        syncEffects();
        syncRoadLights();
      },
      render: renderScene,
      showBoundary: () => layers.boundary && boundaryReady,
      t,
    }),
    retry: () => {
      // A rejected decoderPending is permanent for that loader instance.
      // All subsequent parses must share a fresh decoder after a failed preload.
      loader.recover();
      if (!initialReady) void initialize();
      else {
        void loadBoundary();
        void streets.loadPlanting();
        streets.loadDetails(manifest?.fitments, models.load);
        details.retry();
        trees.resetFailures();
        details.reconcile();
        if (!trees.loaded)
          void trees.load(manifest!).catch(() => {
            if (!disposed) updateLoadStatus();
          });
      }
    },
    setLocale,
    getSnapshot,
    restoreSnapshot,
    frameViewpoint,
    endViewpoint,
    dispose: () => {
      disposed = true;
      lifecycle.abort();
      details.dispose();
      cancelAnimationFrame(loop);
      clearTimeout(convexPreparation);
      observer.disconnect();
      releaseWheel();
      controls.dispose();
      loader.dispose();
      picking.dispose();
      canvas.removeEventListener('webglcontextlost', onLost);
      canvas.removeEventListener('webglcontextrestored', onRestored);
      convexCulling = null;
      disposeObject(scene);
      contextStyle.dispose();
      effects.dispose();
      lake.dispose();
      plaza.dispose();
      courts.dispose();
      sky.dispose();
      renderer.dispose();
      canvas.remove();
      labels.dispose();
    },
  };
}
