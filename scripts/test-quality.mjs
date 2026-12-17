import test from 'node:test';
import assert from 'node:assert/strict';
import {
  AdaptiveQuality,
  qualityProfile,
  QualityControl,
} from '../lib/campus/quality.ts';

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

test('自动档的停稳倒影独立于后处理和视口大小，尊重流畅和省流量', () => {
  for (const compact of [false, true]) {
    for (const level of [0, 1, 2]) {
      for (const still of [false, true]) {
        const options = (choice, save = false) =>
          qualityProfile(choice, compact, save, level, still);
        assert.equal(options('auto').idleReflections, true);
        assert.equal(options('auto').postprocessing, false);
        assert.equal(options('auto', true).idleReflections, false);
        assert.equal(options('smooth').idleReflections, false);
        assert.equal(options('fine').idleReflections, false);
        assert.equal(options('fine').postprocessing, true);
      }
    }
  }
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

test('定点取景提升树木和阴影，保留省流量、手动档和移动时的原预算', () => {
  const stationary = qualityProfile('auto', true, false, 2, true);
  assert.equal(stationary.shadows, true);
  assert.equal(stationary.nearTrees, true);
  assert.equal(stationary.postprocessing, false);
  assert.equal(stationary.detailBudgetMiB, 32);
  for (const args of [
    ['auto', false, true, 0],
    ['smooth', false, false, 0],
    ['fine', true, false, 1],
  ]) {
    assert.deepEqual(qualityProfile(...args, true), qualityProfile(...args));
  }
  const control = new QualityControl();
  assert.equal(control.setStill(true), true);
  assert.equal(control.setStill(true), false);
  assert.equal(control.sample(10, 30, true), false);
  assert.equal(control.sample(10, 30, true), false);
  assert.equal(control.setStill(false), true);
  assert.equal(control.automaticLevel, 1);
});

test('桌面近景停稳后补回投影与树冠，轻移保留缓存，拉远和飞行释放', (t) => {
  globalThis.window = { innerWidth: 1280 };
  globalThis.document = { hidden: false };
  t.after(() => {
    delete globalThis.window;
    delete globalThis.document;
  });
  const control = new QualityControl();
  const base = control.profile();
  const step = (now, distance = 150, moving = false, travel = false) =>
    control.updateCloseup(now, distance, moving, travel);
  assert.equal(step(0, 1000), false);
  assert.equal(step(1500), false);
  assert.equal(step(2100, 150, true), false);
  assert.equal(step(2200), false);
  assert.equal(step(3049), false);
  assert.equal(step(3050), true);
  const close = control.profile();
  assert.equal(close.shadows && close.nearTrees, true);
  assert.ok(
    close.detailRanges.treePrefetch > 0 && close.detailRanges.treeSector > 0,
  );
  assert.equal(close.postprocessing, false);
  assert.equal(close.detailBudgetMiB, base.detailBudgetMiB);
  for (const key of [
    'landmarkRadius',
    'buildingRadius',
    'sportsRadius',
    'roadRadius',
  ])
    assert.equal(close.detailRanges[key], base.detailRanges[key]);
  assert.equal(step(3150, 415, true), false);
  assert.deepEqual(control.profile(), close);
  assert.equal(step(3210, 570, true), true);
  assert.deepEqual(control.profile(), base);
  assert.equal(step(4500), false);
  assert.equal(step(5500), true);
  assert.equal(step(5600, 150, true, true), true);
  assert.deepEqual(control.profile(), base);
  assert.equal(step(6600, 150, true, true), false);
});

test('自动近景尊重画质选择、小屏幕和省流量，性能不足时不会反复升级', (t) => {
  for (const args of [
    ['fine', false, false, 1],
    ['smooth', false, false, 1],
    ['auto', true, false, 1],
    ['auto', false, true, 1],
    ['auto', false, false, 2],
    ['auto', false, false, 0],
  ]) {
    assert.deepEqual(
      qualityProfile(...args, false, true),
      qualityProfile(...args),
    );
  }
  globalThis.window = { innerWidth: 1280 };
  globalThis.document = { hidden: false };
  t.after(() => {
    delete globalThis.window;
    delete globalThis.document;
  });
  const control = new QualityControl();
  const rest = (now) => control.updateCloseup(now, 110, false, false);
  assert.equal(rest(0), false);
  assert.equal(rest(900), true);
  assert.equal(control.sample(14, 18, true), false);
  assert.equal(control.sample(14, 18, true), true);
  assert.equal(rest(1500), false);
  assert.equal(rest(3500), false);
  assert.equal(control.profile().level, 2);
  assert.equal(control.setStill(true), true);
  assert.equal(control.profile().detailBudgetMiB, 64);
  assert.equal(control.setStill(false), true);
  assert.equal(control.profile().level, 2);
});
