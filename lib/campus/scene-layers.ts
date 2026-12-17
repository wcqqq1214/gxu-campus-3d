import type { Group, Object3D } from 'three';
import type { createDetailStreaming } from './scene-details.ts';
import { DEFAULT_LAYERS, type Landmark, type LayerKey } from './types.ts';

type DetailSet = Pick<
  ReturnType<typeof createDetailStreaming>,
  'loaded' | 'isWanted'
>;

function baseLayer(object: Object3D) {
  let node: Object3D | null = object;
  while (node) {
    if (node.userData.layer) return node.userData.layer as string;
    node = node.parent;
  }
  return '';
}

/** Use the same layer assignment for streaming, visibility and orbit picking. */
export function createModelLayers(landmarks: Landmark[]) {
  const layers = { ...DEFAULT_LAYERS };
  const bridges = new Set(
    landmarks
      .filter((l) => l.placeKind === 'bridge')
      .map((l) => 'landmark-' + l.id),
  );

  function detailLayer(key: string): LayerKey {
    if (key.startsWith('basketball-bank-')) return 'sports';
    if (key.startsWith('infra-') || bridges.has(key)) return 'roads';
    return 'buildings';
  }

  function orbitRoots(base: Group | null, loaded: DetailSet['loaded']) {
    const roots = (base?.children ?? []).filter(
      (root) =>
        baseLayer(root) === 'buildings' || root.name.startsWith('landmark-'),
    );
    for (const [key, root] of loaded)
      if (detailLayer(key) === 'buildings' || key.startsWith('landmark-'))
        roots.push(root);
    return roots;
  }

  function syncModels(
    base: Group | null,
    details: DetailSet,
    smooth: boolean,
    updateAnchor: (id: string) => void,
  ) {
    // Decide on streamed replacements first. A resident but hidden detail
    // must never leave a hole in the base model.
    for (const [key, root] of details.loaded) {
      const enabled = layers[detailLayer(key)];
      const isZone =
        key.startsWith('chunk-') ||
        key.startsWith('infra-') ||
        key.startsWith('basketball-bank-');
      const visible = enabled && (!isZone || !smooth) && details.isWanted(key);
      if (root.visible === visible) continue;
      root.visible = visible;
      if (enabled && key.startsWith('landmark-'))
        updateAnchor(key.slice('landmark-'.length));
    }
    for (const child of base?.children ?? []) {
      const layer = baseLayer(child);
      child.visible =
        layer !== 'navigation' &&
        layer !== 'context' &&
        (layers[layer as LayerKey] ?? true) &&
        !details.loaded.get(child.name)?.visible;
    }
  }

  return { layers, detailLayer, orbitRoots, syncModels };
}
