import { Vector2, type PerspectiveCamera, type WebGLRenderer } from 'three';

import type { MessageKey } from './i18n';

export function createSceneExport({
  renderer,
  camera,
  sync,
  render,
  showBoundary,
  t,
}: {
  renderer: WebGLRenderer;
  camera: PerspectiveCamera;
  sync: () => void;
  render: () => void;
  showBoundary: () => boolean;
  t: (key: MessageKey) => string;
}) {
  return async (photo = false) => {
    const segments = [t('广西大学 校园地图'), '© OpenStreetMap contributors'];
    if (showBoundary()) segments.push(t('白色细线：校园大致边界'));
    const download = () =>
      downloadCanvas(renderer.domElement, segments, t('广西大学-校园视图.png'));
    if (photo) return renderStill(renderer, camera, sync, render, download);
    render();
    return download();
  };
}

/** Export the full 16:9 lens even on a phone. Copy the pixels synchronously,
 * restoring the live view before waiting for the PNG encoder. */
export function renderStill<T>(
  renderer: WebGLRenderer,
  camera: PerspectiveCamera,
  sync: () => void,
  render: () => void,
  capture: () => T,
): T {
  const size = renderer.getSize(new Vector2());
  const ratio = renderer.getPixelRatio();
  const { aspect, zoom } = camera;
  const view = camera.view && { ...camera.view };
  try {
    renderer.setDrawingBufferSize(1920, 1080, 1);
    camera.aspect = 16 / 9;
    camera.zoom = 1;
    camera.clearViewOffset();
    sync();
    render();
    return capture();
  } finally {
    renderer.setDrawingBufferSize(size.x, size.y, ratio);
    camera.aspect = aspect;
    camera.zoom = zoom;
    camera.view = view;
    camera.updateProjectionMatrix();
    sync();
    render();
  }
}

/**
 * Download the rendered canvas as a PNG with an attribution footer. The caller
 * must render the frame immediately before, since the drawing buffer is not
 * preserved between frames.
 */
export async function downloadCanvas(
  canvas: HTMLCanvasElement,
  segments: string[],
  filename: string,
) {
  const out = document.createElement('canvas');
  out.width = canvas.width;
  out.height = canvas.height;
  const ctx = out.getContext('2d');
  if (!ctx) throw new Error('Canvas unavailable');
  ctx.drawImage(canvas, 0, 0);
  const size = Math.max(15, Math.round(out.width / 110));
  ctx.font = `${size}px sans-serif`;
  const label = segments.join('  |  ');
  const available = out.width - size * 2;
  const lines = ctx.measureText(label).width <= available ? [label] : segments;
  const lineHeight = size * 1.5;
  const footerHeight = lineHeight * lines.length + size;
  ctx.fillStyle = '#1d3b31dd'; // Radix jade-12
  ctx.fillRect(0, out.height - footerHeight, out.width, footerHeight);
  ctx.fillStyle = 'white';
  for (let i = 0; i < lines.length; i++) {
    ctx.font = `${size}px sans-serif`;
    const fittedSize = Math.min(
      size,
      (size * available) / ctx.measureText(lines[i]).width,
    );
    ctx.font = `${fittedSize}px sans-serif`;
    ctx.fillText(
      lines[i],
      size,
      out.height - footerHeight + size + lineHeight * i,
    );
  }
  const blob = await new Promise<Blob | null>((resolve) =>
    out.toBlob(resolve, 'image/png'),
  );
  if (!blob) throw new Error('Export failed');
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
