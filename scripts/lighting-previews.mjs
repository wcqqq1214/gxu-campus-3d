// Local Vite page. Render the actual WebGL scene without map overlays or reference imagery.
import { zipSync } from 'three/addons/libs/fflate.module.js';
import { createScene } from '../lib/campus/scene.ts';
import {
  lightingSlots,
  previewKey,
  viewpoints,
} from '../lib/campus/viewpoints.ts';

const host = document.querySelector('#scene');
const status = document.querySelector('#status');
const run = document.querySelector('#run');
const save = document.querySelector('#save');
const sheet = document.querySelector('#sheet');
const ctx = sheet.getContext('2d', { alpha: false });
const nextFrame = () =>
  new Promise((resolve) => requestAnimationFrame(resolve));
const noop = () => {};
const requested = new URLSearchParams(location.search).get('views')?.split(',');
const cameras = viewpoints.filter(
  ({ id }) =>
    previewKey(id) === id &&
    (!requested || requested.some((key) => previewKey(key) === id)),
);
const missing = requested?.filter(
  (key) => !viewpoints.some(({ id }) => key === id),
);
if (missing?.length) {
  run.disabled = true;
  status.textContent = '请检查机位名称 ' + missing.join('、');
} else {
  status.textContent = '共 ' + cameras.length + ' 个角度';
}

async function read(name) {
  const res = await fetch('/data/' + name + '.json');
  if (!res.ok) throw new Error(name);
  return res.json();
}

async function capture() {
  const [buildings, landmarks] = await Promise.all([
    read('buildings'),
    read('landmarks'),
  ]);
  let ready = false,
    ticks = 0,
    metrics,
    error;
  const scene = createScene(
    host,
    buildings.filter((b) => b.insideCampus),
    landmarks,
    {
      onReady: () => {
        ready = true;
      },
      onMetrics: (m) => {
        ticks++;
        metrics = m;
      },
      onStatus: (message, failed) => {
        if (failed) error = JSON.stringify(message);
      },
      onSelect: noop,
      onInteract: noop,
      onOrbit: noop,
      onHover: noop,
      onCamera: noop,
    },
  );
  const src = host.querySelector('canvas');
  const files = {};
  try {
    scene.setViewport(
      { top: 0, left: 0, width: host.clientWidth, height: host.clientHeight },
      true,
    );
    scene.setQuality('fine');
    scene.setLayer('labels', false);
    ctx.imageSmoothingQuality = 'high';
    for (const [index, view] of cameras.entries()) {
      status.textContent =
        index + 1 + ' / ' + cameras.length + '　' + view.title;
      scene.setPreset('day');
      scene.frameViewpoint(view);
      const start = ticks,
        deadline = performance.now() + 90000;
      // Account for the delayed LOD reconciliation before using a zero queue.
      while (
        !ready ||
        ticks < start + 2 ||
        metrics?.postprocessing !== 'ready' ||
        !metrics.captureReady
      ) {
        if (error || performance.now() > deadline)
          throw new Error(error || '未完成加载 ' + view.title);
        await nextFrame();
      }
      if (error) throw new Error(error);
      for (const [slot, preset] of lightingSlots.entries()) {
        scene.setPreset(preset);
        // Copy in the paint frame. WebGL discards its drawing buffer afterwards.
        await nextFrame();
        ctx.drawImage(
          src,
          (slot % 2) * 384,
          Math.floor(slot / 2) * 216,
          384,
          216,
        );
      }
      const blob = await new Promise((resolve) =>
        sheet.toBlob(resolve, 'image/webp', 0.85),
      );
      if (blob?.type !== 'image/webp') throw new Error('浏览器无法编码 WebP');
      files[view.id + '.webp'] = new Uint8Array(await blob.arrayBuffer());
    }
  } finally {
    scene.dispose();
  }
  const zip = new Blob([zipSync(files, { level: 0 })], {
    type: 'application/zip',
  });
  save.href = URL.createObjectURL(zip);
  save.hidden = false;
  status.textContent = '完成 ' + cameras.length + ' 组取景';
}
run.onclick = async () => {
  run.disabled = true;
  status.textContent = '正在准备校园场景…';
  try {
    await capture();
  } catch (e) {
    status.textContent = String(e);
    run.disabled = false;
  }
};
