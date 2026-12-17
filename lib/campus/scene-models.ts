import * as THREE from 'three';
import { asset, modelUrl, type BasePrefetch } from './boot.ts';
import {
  batchCampusFitments,
  batchDetailModel,
  batchSportsSurfaces,
  batchStaticRoadSurfaces,
} from './campus-batching.ts';
import type { createContextStyle } from './context-style.ts';
import { pruneGroundTriangles } from './ground-triangles.ts';
import type { createNightStyle } from './night.ts';
import type { createPalette } from './palette.ts';
import { disposeObject } from './resources.ts';
import { fetchModel, type StreamAsset } from './streaming.ts';
import { playingColor, finishPlayingSurface } from './playing-surfaces.ts';
import { createCarContacts } from './car-contacts.ts';
import { pavingCourses } from './paving-finish.ts';
import { finishParking, parkingContacts } from './parking-contacts.ts';
import type { Landmark, Preset } from './types.ts';
import type { Message } from './i18n/index.ts';

const DECAL_MATERIALS = new Set([
  'sportWhite',
  'roadWhite',
  'roadYellow',
  'tactile',
  'kerbTactile',
  'libraryPavingJoint',
  'libraryPavingKerb',
  'libraryPavingIron',
  'libraryPavingConcrete',
  'libraryForecourtPaving',
]);

const NO_SHADOW_CAST_MATERIALS = new Set([
  'campusPavement',
  'pavingRed',
  'yucaiSidewalkAggregate',
  'rongjiangFlags',
  'rongjiangApron',
  'libraryBroomFinish',
  'librarySideSlabs',
  'libraryApproach',
  'labCourtGranite',
  'timePlazaGranite',
  'pitch',
  'track',
  'trackApron',
  'fieldGreen',
  'fieldStripe',
  'courtGreen',
  'courtKey',
]);

export interface LoadProgress {
  label: string;
  name?: string;
  fraction: number;
}

/** Keep the selected building's progress stable as background requests finish. */
export function foregroundProgress(
  progresses: ReadonlyMap<string, LoadProgress>,
  selected: string | null,
) {
  const active =
    (selected && progresses.get('landmark-' + selected)) ||
    progresses.get('base') ||
    progresses.values().next().value;
  if (!active) return;
  const { label, name, fraction } = active;
  const percent = Math.round(fraction * 100);
  // Suppress a misleading 0% while the first bytes are still in flight.
  const message: Message = {
    text: name
      ? percent
        ? '正在加载{name} {percent}%'
        : '正在加载{name}'
      : percent
        ? '{label} {percent}%'
        : '{label}',
    values: { label, name: name ?? '', percent },
  };
  return { message, fraction };
}

/**
 * Downloads, decodes and styles campus models. Styling is sliced across
 * tasks so a large model does not block input; a preset change during those
 * slices is applied before the model is returned for publishing.
 */
export function createModelPipeline({
  loader,
  multiDraw = false,
  palette,
  contextStyle,
  nightStyle,
  landmarks,
  preset,
  lifetime,
  onProgress,
  schedule = (resume) => setTimeout(resume, 0),
}: {
  multiDraw?: boolean;
  loader: {
    parseAsync: (
      buffer: ArrayBuffer,
      path: string,
    ) => Promise<{ scene: THREE.Group }>;
  };
  palette: ReturnType<typeof createPalette>;
  contextStyle: Pick<ReturnType<typeof createContextStyle>, 'apply'>;
  nightStyle: ReturnType<typeof createNightStyle>;
  landmarks: Landmark[];
  preset: () => Preset;
  /** Aborted when the scene is disposed. */
  lifetime: AbortSignal;
  /** Reports a model's download progress; null once it has finished or failed. */
  onProgress: (key: string, progress: LoadProgress | null) => void;
  /** Runs `resume` in a later task between styling slices. */
  schedule?: (resume: () => void) => void;
}) {
  let loadedBytes = 0;
  /** Night windows, lamp glass and the Time Gate follow the current preset. */
  function applyLighting(root: THREE.Object3D) {
    const night = preset() === 'night';
    root.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      nightStyle.apply(o, night);
      for (const m of Array.isArray(o.material) ? o.material : [o.material]) {
        if (!(m instanceof THREE.MeshStandardMaterial)) continue;
        if (m.name === 'timeSilver' || m.name === 'timeLight') {
          m.emissive.set('#83b6e2');
          m.emissiveIntensity = night
            ? m.name === 'timeSilver'
              ? 0.16
              : 1.8
            : 0;
        }
      }
    });
  }
  const contacts = createCarContacts();
  function style(root: THREE.Object3D, key: string) {
    const refineTerrain = key !== 'base';
    const seatCars = contacts.attach(root, key);
    let walk: THREE.MeshStandardMaterial | undefined;
    let paint: THREE.MeshStandardMaterial | undefined;
    root.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      // Blender shares one vertex-colour material across the authored
      // details. Project the road lights only onto ground-level surfaces.
      if (
        o.userData.GXU_Fitment &&
        o.userData.layer === 'roads' &&
        o.material instanceof THREE.MeshStandardMaterial &&
        // Tiled extensions of existing courtyards retain their measured UVs.
        o.material.vertexColors &&
        !o.material.map &&
        o.material.name !== 'campusVehicle' &&
        (o.userData.GXU_Parking ||
          !Object.hasOwn(pavingCourses, o.material.name))
      ) {
        if (o.userData.GXU_Fitment.startsWith('markings/')) {
          paint ??= o.material.clone();
          paint.name = 'roadWhite';
          o.material = paint;
        } else if (o.userData.GXU_Parking) {
          const pad = o.material.clone();
          // Dedicated stone courses keep their metric joints under the
          // contact map. Other pads share the general footpath finish.
          if (!Object.hasOwn(pavingCourses, pad.name)) pad.name = 'path';
          pad.map = parkingContacts(
            o.geometry,
            JSON.parse(o.userData.GXU_Parking),
          );
          o.material = pad;
        } else {
          walk ??= o.material.clone();
          walk.name = 'path';
          o.material = walk;
        }
      }
      if (
        o.parent?.name === 'landmark-huixue' &&
        o.material instanceof THREE.MeshStandardMaterial &&
        o.material.name === 'white'
      ) {
        // Letters share a primitive with the entire white perimeter trim.
        // Keep its geometry and isolate the night wash on the name board.
        const trim = o.material.clone();
        trim.name = 'huixueLettering';
        trim.customProgramCacheKey = () => 'huixue-lettering-v1';
        trim.onBeforeCompile = (shader) => {
          shader.vertexShader =
            'varying float hallLabel;\n' +
            shader.vertexShader.replace(
              '#include <begin_vertex>',
              `#include <begin_vertex>
             vec3 labelD = abs(position - vec3(-178.123,18.60,510.725));
             hallLabel = float(all(lessThan(labelD, vec3(.1,1.,4.))));`,
            );
          shader.fragmentShader =
            'varying float hallLabel;\n' +
            shader.fragmentShader.replace(
              '#include <emissivemap_fragment>',
              '#include <emissivemap_fragment>\n totalEmissiveRadiance *= hallLabel;',
            );
        };
        o.material = trim;
      }
      seatCars(o);
      if (refineTerrain) palette.terrain(o);
      if (
        o.parent?.name === 'north-campus-sports' &&
        o.material instanceof THREE.MeshStandardMaterial &&
        o.material.name === 'pitch'
      ) {
        // Preserve the UV map shared with playing fields elsewhere.
        const pitch = o.material.clone();
        pitch.color.copy(playingColor(o.parent.name, pitch));
        finishPlayingSurface(pitch);
        o.material = pitch;
      }
      o.castShadow = true;
      o.receiveShadow = true;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      for (const m of mats) {
        if (m instanceof THREE.MeshStandardMaterial) {
          palette.surface(m);
          contextStyle.apply(m);
          finishParking(m);
          if (DECAL_MATERIALS.has(m.name)) {
            // Paint is a decal surface: bias its depth at oblique/distant views
            // as well as retaining geometric separation through Draco export.
            m.polygonOffset = true;
            m.polygonOffsetFactor = -2;
            m.polygonOffsetUnits = -2;
            o.castShadow = false;
          } else if (NO_SHADOW_CAST_MATERIALS.has(m.name)) {
            o.castShadow = false;
          }
          if (m.name === 'water') {
            o.castShadow = false;
            m.roughness = 0.3;
            m.metalness = 0.28;
          }
          if (m.name === 'timeSilver') m.envMapIntensity = 1.5;
        }
      }
    });
    applyLighting(root);
  }
  async function load(
    a: StreamAsset,
    key = 'base',
    signal = lifetime,
    prefetched?: Pick<BasePrefetch, 'base' | 'onProgress'>,
  ) {
    const label =
      key === 'base'
        ? '正在加载校园'
        : key.startsWith('trees')
          ? '正在加载树木'
          : key.startsWith('landmark-')
            ? '正在加载{name}'
            : '正在加载周边细节';
    const name = key.startsWith('landmark-')
      ? (landmarks.find((l) => 'landmark-' + l.id === key)?.name ?? '地标')
      : undefined;
    const progress = (fraction: number) =>
      onProgress(key, { label, fraction, name });
    let unsubscribe: (() => void) | undefined;
    try {
      let buffer: ArrayBuffer;
      if (prefetched) {
        unsubscribe = prefetched.onProgress(progress);
        buffer = await prefetched.base;
      } else buffer = await fetchModel(modelUrl(a), a.bytes, signal, progress);
      signal.throwIfAborted();
      const gltf = await loader.parseAsync(buffer, asset('models/'));
      if (lifetime.aborted || signal.aborted) {
        disposeObject(gltf.scene);
        throw new DOMException('Request cancelled', 'AbortError');
      }
      loadedBytes += a.bytes;
      const yieldLoading = async () => {
        await new Promise<void>((resolve) => schedule(resolve));
        signal.throwIfAborted();
        if (lifetime.aborted)
          throw new DOMException('Scene disposed', 'AbortError');
      };
      try {
        const fitments = key === 'campus-fitments';
        if (key !== 'base' && !fitments) palette.buildings(gltf.scene, key);
        const styledPreset = preset();
        style(gltf.scene, key);
        await yieldLoading();
        batchSportsSurfaces(gltf.scene, playingColor);
        await yieldLoading();
        batchStaticRoadSurfaces(gltf.scene);
        await yieldLoading();
        if (fitments) {
          await batchCampusFitments(gltf.scene, multiDraw, yieldLoading);
        } else if (key !== 'base' && !key.startsWith('trees')) {
          batchDetailModel(gltf.scene, {
            nightStyle,
            night: () => preset() === 'night',
            spatial: multiDraw,
          });
          await yieldLoading();
        }
        if (key === 'base') pruneGroundTriangles(gltf.scene);
        // Preset changes during a yield cannot reach this unattached root.
        // Synchronize after the last yield, before the caller publishes it.
        if (preset() !== styledPreset) applyLighting(gltf.scene);
        return gltf;
      } catch (error) {
        // A cancelled detail must not leak a decoded root while yielding.
        disposeObject(gltf.scene);
        throw error;
      }
    } finally {
      unsubscribe?.();
      onProgress(key, null);
    }
  }
  return {
    load,
    applyLighting,
    showCarContacts: (visible: boolean) => contacts.setVisible(visible),
    get loadedBytes() {
      return loadedBytes;
    },
  };
}
