import {
  RepeatWrapping,
  SRGBColorSpace,
  TextureLoader,
  type Texture,
} from 'three';

// Both tiers may reference the same sampler. Load only once, and finish
// the screenshot even if the optional local texture could not be fetched.
export function reflectionAtlas(url: URL, name: string, redraw: () => void) {
  const image: { value: Texture | null } = { value: null };
  const ready = { value: 0 };
  let source: Texture | undefined;
  let pending = false;
  let enabled = false;
  let disposed = false;
  function setActive(active: boolean) {
    if (disposed) return;
    enabled = active;
    ready.value = enabled && image.value ? 1 : 0;
    if (!enabled || source) return;
    pending = true;
    source = new TextureLoader().load(
      url.href,
      (map) => {
        pending = false;
        if (disposed) return;
        map.name = name;
        map.wrapS = RepeatWrapping;
        map.colorSpace = SRGBColorSpace;
        map.needsUpdate = true;
        image.value = map;
        ready.value = enabled ? 1 : 0;
        redraw();
      },
      undefined,
      () => {
        pending = false;
        if (!disposed) redraw();
      },
    );
  }
  function dispose() {
    if (disposed) return;
    disposed = true;
    source?.dispose();
    image.value = null;
    ready.value = 0;
    pending = false;
  }
  return {
    image,
    ready,
    setActive,
    dispose,
    settled: () => !enabled || !pending,
  };
}
