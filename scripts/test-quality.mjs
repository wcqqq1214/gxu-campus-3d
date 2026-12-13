import test from 'node:test';
import assert from 'node:assert/strict';
import { AdaptiveQuality, qualityProfile, QualityControl } from '../lib/campus/quality.ts';

test('持续低帧率分两级减少阴影、精细植被与资源预算，单次慢帧不降档', () => {
  const adaptive = new AdaptiveQuality();
  adaptive.level = 0;
  assert.equal(adaptive.sample(18, 20), false);
  assert.equal(adaptive.sample(18, 20), true);
  let p = qualityProfile('auto', false, false, adaptive.level);
  assert.deepEqual(
    [p.level, p.shadows, p.nearTrees, p.treeDensity, p.detailBudgetMiB],
    [1, false, false, 0.75, 48],
  );
  adaptive.sample(18, 20);
  adaptive.sample(18, 20);
  p = qualityProfile('auto', false, false, adaptive.level);
  assert.deepEqual([p.level, p.treeDensity, p.detailBudgetMiB], [2, 0.55, 24]);
});

test('流畅档稳定达到48fps以上可恢复，但必须连续稳定并经过冷却，30fps、空闲和零样本不升级', () => {
  const adaptive = new AdaptiveQuality();
  adaptive.level = 0;
  for (let i = 0; i < 4; i++) adaptive.sample(18, 20);
  for (let i = 0; i < 19; i++) adaptive.sample(50, 50);
  assert.equal(adaptive.level, 2);
  assert.equal(adaptive.sample(50, 50), true);
  assert.equal(adaptive.level, 1);
  for (let i = 0; i < 30; i++) adaptive.sample(60, 0);
  assert.equal(adaptive.level, 1);
  for (let i = 0; i < 10; i++) adaptive.sample(60, 50);
  assert.equal(adaptive.level, 0);

  for (let i = 0; i < 4; i++) adaptive.sample(18, 20);
  assert.equal(adaptive.level, 2);
  for (let i = 0; i < 25; i++) assert.equal(adaptive.sample(30, 30), false);
  assert.equal(adaptive.level, 2);
});

test('手动画质、手机及省流量偏好保持优先，仅省流量自动档保持30fps上限', () => {
  assert.deepEqual(
    [
      qualityProfile('fine', true, true, 2).level,
      qualityProfile('fine', true, true, 2).maxFps,
    ],
    [0, null],
  );
  assert.deepEqual(
    [
      qualityProfile('smooth', false, false, 0).level,
      qualityProfile('smooth', false, false, 0).maxFps,
    ],
    [2, 60],
  );
  assert.deepEqual(
    [
      qualityProfile('auto', true, false, 0).level,
      qualityProfile('auto', true, false, 0).maxFps,
    ],
    [2, 60],
  );
  assert.deepEqual(
    [
      qualityProfile('auto', false, true, 0).level,
      qualityProfile('auto', false, true, 0).maxFps,
    ],
    [2, 30],
  );
  assert.equal(qualityProfile('auto', false, false, 1).maxFps, null);
  assert.equal(qualityProfile('auto', false, false, 2).maxFps, 60);
  const adaptive = new AdaptiveQuality();
  adaptive.sample(12, 20);
  adaptive.sample(12, 20);
  adaptive.reset();
  assert.equal(adaptive.level, 1);
  assert.equal(adaptive.sample(12, 20), false);
});

test('自动档从均衡启动且昂贵后处理只用于手动精细', () => {
  const a = new AdaptiveQuality();
  assert.equal(a.level, 1);
  assert.equal(qualityProfile('fine', false, false, 1).postprocessing, true);
  for (const level of [0, 1, 2]) {
    assert.equal(
      qualityProfile('auto', false, false, level).postprocessing,
      false,
    );
    assert.equal(
      qualityProfile('smooth', false, false, level).postprocessing,
      false,
    );
  }
  a.sample(29, 30);
  a.sample(29, 30);
  assert.equal(a.level, 2);
});

test('持续渲染不足1fps也能降档，零帧与稀疏静态操作不误降', () => {
  const a = new AdaptiveQuality();
  assert.equal(a.sample(0.5, 1), false);
  assert.equal(a.sample(0.5, 1), false);
  assert.equal(a.level, 1);
  assert.equal(a.sample(0.5, 1, true), false);
  assert.equal(a.sample(0.5, 1, true), true);
  assert.equal(a.level, 2);
  a.reset();
  for (let i = 0; i < 10; i++) assert.equal(a.sample(0.5, 0, true), false);
  assert.equal(a.level, 1);
});

test('流畅档减少约19%像素预算，自动降到流畅时使用相同预算', () => {
  assert.equal(qualityProfile('smooth', false, false, 0).resolutionScale, 0.9);
  assert.equal(qualityProfile('auto', false, false, 2).resolutionScale, 0.9);
  assert.equal(qualityProfile('auto', false, false, 1).resolutionScale, 1);
  assert.equal(qualityProfile('fine', false, false, 0).resolutionScale, 1);
});

test('自动调节只在桌面自动档进行，更换画质选择会重新开始', (t) => {
  const page = { innerWidth: 1280 };
  t.after(() => {
    delete globalThis.window;
    delete globalThis.document;
  });
  globalThis.window = page;
  globalThis.document = { hidden: false };
  const control = new QualityControl();
  const slow = () => control.sample(20, 30, false);
  assert.equal(slow(), false);
  assert.equal(slow(), true, 'two slow samples lower the automatic level');
  assert.equal(control.automaticLevel, 2);
  assert.equal(control.select('auto'), false);
  assert.equal(control.automaticLevel, 2, 'repeating the choice keeps tuning');
  assert.equal(control.select('fine'), true);
  assert.equal(control.automaticLevel, 1);
  for (let i = 0; i < 4; i++) assert.equal(slow(), false, 'fixed choice');
  control.select('auto');
  page.innerWidth = 390;
  for (let i = 0; i < 4; i++) assert.equal(slow(), false, 'phone layout');
  assert.equal(control.profile().level, 2);
});
