import test from 'node:test';
import assert from 'node:assert/strict';
import { FramePacer, FrameStats } from '../lib/campus/frame-pacing.ts';

function count(refresh, maxFps, jitter = 0) {
  const pacer = new FramePacer();
  let frames = 0;
  // Ten seconds, excluding the end point; all refresh callbacks remain monotonic.
  for (let i = 0; i < refresh * 10; i++) {
    const time = i * 1000 / refresh + jitter * Math.sin(i * 2.3);
    if (pacer.shouldUpdate(time, maxFps)) frames++;
  }
  return frames;
}

test('流畅档在不同刷新率保持约60次更新，省流量档保持约30次，不逐帧累积取整损失', () => {
  for (const refresh of [60, 75, 90, 120, 144]) {
    assert.ok(Math.abs(count(refresh, 60) - 600) <= 1, `60fps @ ${refresh} Hz`);
  }
  assert.ok(Math.abs(count(60, 60, 0.9) - 600) <= 1);
  assert.ok(Math.abs(count(120, 60, 1.5) - 600) <= 1);

  for (const refresh of [30, 60, 75, 90, 120, 144]) {
    assert.ok(Math.abs(count(refresh, 30) - 300) <= 1, `30fps @ ${refresh} Hz`);
  }
  assert.ok(Math.abs(count(60, 30, 1.5) - 300) <= 1);
  assert.ok(Math.abs(count(30, 30, 0.9) - 300) <= 1);
});

test('回调慢于目标帧率时不额外丢帧，长暂停后不补画积压帧', () => {
  assert.equal(count(30, 60), 300);
  assert.equal(count(20, 30), 200);
  const pacer = new FramePacer();
  assert.equal(pacer.shouldUpdate(0, 60), true);
  assert.equal(pacer.shouldUpdate(8, 60), false);
  assert.equal(pacer.shouldUpdate(10000, 60), true);
  assert.equal(pacer.shouldUpdate(10000, 60), false);
  assert.equal(pacer.shouldUpdate(10008, 60), false);
  assert.equal(pacer.shouldUpdate(10016.667, 60), true);
});

test('不限帧与不同上限之间切换会重置时间起点', () => {
  const pacer = new FramePacer();
  for (let i = 0; i < 240; i++)
    assert.equal(pacer.shouldUpdate(i * 1000 / 120, null), true);
  assert.equal(pacer.shouldUpdate(2000, 60), true);
  assert.equal(pacer.shouldUpdate(2008, 60), false);
  assert.equal(pacer.shouldUpdate(2009, 30), true);
  assert.equal(pacer.shouldUpdate(2025, 30), false);
  assert.equal(pacer.shouldUpdate(2026, null), true);
  assert.equal(pacer.shouldUpdate(2027, 60), true);
  assert.equal(pacer.shouldUpdate(2035, 60), false);
});

test('帧率只统计活动渲染，静止后的首帧不拉低结果', () => {
  const stats = new FrameStats(100);
  for (let t = 100; t <= 1100; t += 20) stats.rendered(t, false);
  // A static map renders again only after a long pause; that gap is not a slow frame.
  stats.rendered(4000, false);
  assert.equal(stats.due(1500), false);
  assert.equal(stats.due(1700), true);
  assert.equal(stats.sample(4000), 50);
  assert.equal(Math.round(stats.fps), 50);
  stats.rendered(5500, true);
  assert.equal(stats.sample(5600), 1);
  assert.ok(Math.abs(stats.fps - 1000 / 1500) < 1e-9);
  stats.restart(6000);
  stats.rendered(6010, true);
  assert.equal(stats.sample(6100), 0, 'restart drops the previous frame time');
});

test('静止加载的重绘间隔不降档，同一采样内保留暂停前后的真实慢帧', () => {
  const stats = new FrameStats(0);
  for (let i = 0; i < 18; i++) {
    stats.pause();
    stats.rendered(i * 100 + 1, true);
  }
  assert.equal(stats.sample(1800), 0);
  stats.pause();
  stats.rendered(2000, true);
  stats.rendered(2050, true);
  stats.pause();
  stats.rendered(2900, true);
  stats.rendered(2950, true);
  assert.equal(stats.sample(3000), 2);
  assert.equal(stats.fps, 20);
});
