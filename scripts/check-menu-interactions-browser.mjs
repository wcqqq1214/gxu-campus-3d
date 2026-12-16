/* Dev-server UI regressions. Set PLAYWRIGHT_MODULE / CHROMIUM_PATH if needed. */
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { browserCheck } from './browser-check.mjs';
import { getPlaceSearchIndex } from '../lib/campus/navigation.ts';
const landmarks = JSON.parse(
  await readFile(
    new URL('../public/data/landmarks.json', import.meta.url),
    'utf8',
  ),
);
const buildings = JSON.parse(
  await readFile(
    new URL('../public/data/buildings.json', import.meta.url),
    'utf8',
  ),
);
const { stops } = getPlaceSearchIndex(buildings, landmarks);
const browser = await browserCheck('menu');
const results = [];
const errors = [];
try {
  for (const width of [1280, 390]) {
    const page = await browser.newPage({ viewport: { width, height: 844 } });
    page.on('pageerror', (error) => errors.push(String(error)));
    // Exercise the fallback dialog without depending on host clipboard permissions.
    await page.addInitScript(() => {
      Object.defineProperty(navigator.clipboard, 'writeText', {
        value: async () => {
          throw new DOMException('Clipboard unavailable', 'NotAllowedError');
        },
      });
    });
    await page.goto(process.env.MENU_TEST_URL || 'http://127.0.0.1:3000/');
    await page.waitForFunction(
      () => document.querySelector('.place-row')?.disabled === false,
      undefined,
      { timeout: 90000 },
    );
    const passed = (name) => {
      results.push(`${width}: ${name}`);
      console.log(`PASS ${results.at(-1)}`);
    };
    const loaded = await page.evaluate(() =>
      performance
        .getEntriesByType('resource')
        .map((entry) => new URL(entry.name).pathname),
    );
    for (const asset of [
      'data/vegetation.json',
      'data/streetscape.json',
      'models/trees.glb',
    ])
      assert.ok(
        loaded.some((path) => path.endsWith('/' + asset)),
        asset + ' missing at first interaction',
      );
    passed('地图开放交互时树木实例和街景数据已就绪');
    const chooseGate = () =>
      page.locator('.place-row[data-place-id="south-gate"]').click();
    const back = () =>
      page.getByRole('button', { name: '返回地点列表', exact: true }).click();
    const minimap = page.getByRole('button', { name: '小地图', exact: true });
    const checkMinimap = () =>
      page.waitForFunction(() => {
        const box = (selector) =>
          document.querySelector(selector)?.getBoundingClientRect();
        const body = box('.dock-body');
        const map = box('.minimap-body');
        const toggle = box('.minimap-toggle');
        const more = box('.more-tools-button');
        return (
          document.querySelector('.legend-road') &&
          document.querySelector('.legend-boundary') &&
          toggle.top >= body.top - 1 &&
          map.bottom <= body.bottom + 1 &&
          (innerWidth >= 760 ||
            (more.height >= 44 && more.bottom <= box('.panel-dock').top))
        );
      });
    const search = page.getByRole('searchbox', { name: '搜索校园地点' });
    const placeIds = () =>
      page
        .locator('.place-row')
        .evaluateAll((rows) => rows.map((row) => row.dataset.placeId));
    const initialPlaces = await placeIds();
    const compareIds = (a, b) => a.localeCompare(b);
    assert.deepEqual(
      [...initialPlaces].sort(compareIds),
      stops.map((p) => p.id).sort(compareIds),
    );
    if (width >= 760) {
      await page.getByRole('button', { name: '筛选地点', exact: true }).click();
      await page
        .getByRole('menuitemradio', { name: '教学', exact: true })
        .click();
      assert.deepEqual(
        await placeIds(),
        stops.filter((p) => p.category === 'academic').map((p) => p.id),
      );
      await search.fill('三教');
      await search.press('Enter');
      await page
        .getByRole('heading', { name: '第三教学楼', exact: true })
        .waitFor();
      assert.equal(
        await page.locator('.building-facts').textContent(),
        '东段 7 层，西段 6 层，最高约 25 米',
      );
      for (const name of ['南侧', '北侧']) {
        const view = page.getByRole('button', { name, exact: true });
        await view.click();
        assert.equal(await view.getAttribute('aria-pressed'), 'true');
      }
      await minimap.click();
      await checkMinimap();
      await minimap.click();
      await back();
      await page.getByTitle('清除搜索', { exact: true }).click();
      assert.deepEqual(
        await placeIds(),
        stops.filter((p) => p.category === 'academic').map((p) => p.id),
      );
      await search.fill('校医院');
      assert.equal(await page.locator('.place-row').count(), 0);
      await page
        .getByRole('button', { name: '在全部地点中搜索', exact: true })
        .click();
      assert.equal(await search.inputValue(), '校医院');
      assert.equal((await placeIds())[0], 'way/759170267');
      await search.press('Escape');
      assert.deepEqual(await placeIds(), initialPlaces);
      passed('回车直达三教，清除关键词保留类别，跨类别寻找校医院保留关键词');
    }
    const gateRow = page.locator('.place-row[data-place-id="south-gate"]');
    await gateRow.scrollIntoViewIfNeeded();
    const menuScrollBefore = await page
      .locator('.dock-body')
      .evaluate((el) => el.scrollTop);
    await chooseGate();
    assert.equal(
      await page.getByRole('group', { name: '地点观察视角' }).isVisible(),
      true,
      'Landmark views must be available in the compact detail panel',
    );
    if (width >= 760) {
      await page.getByRole('button', { name: '环绕', exact: true }).click();
      await back();
      await page
        .getByRole('button', { name: '返回 南大门', exact: true })
        .click();
      assert.equal(
        await page
          .getByRole('button', { name: '暂停环绕', exact: true })
          .count(),
        0,
        'Returning to the list must pause orbit',
      );
      passed('返回列表暂停环绕');
      await page.locator('.tour-start').click();
      await back();
      assert.equal(
        await page.locator('.tour-start span').textContent(),
        '继续游览',
        'Returning to the list must pause the tour',
      );
      const station = await page.locator('.tour-copy small').textContent();
      await page.waitForTimeout(8800);
      assert.equal(
        await page.locator('.tour-copy small').textContent(),
        station,
        'Paused tour must not advance',
      );
      passed('返回列表暂停自动游览且不再切站');
      await page.locator('.tour-start').click();
      await page.getByRole('button', { name: '收起面板', exact: true }).click();
      assert.match(
        await page.locator('.tour-compact').textContent(),
        /暂停游览/,
      );
      await page.locator('.tour-compact').click();
      assert.match(
        await page.locator('.tour-compact').textContent(),
        /继续游览/,
      );
      await page.locator('.tour-compact').click();
      await page.getByRole('button', { name: '展开面板', exact: true }).click();
      await search.focus();
      assert.equal(
        await page.locator('.tour-start span').textContent(),
        '继续游览',
      );
      passed('收起面板可暂停继续，搜索暂停游览');
      await page.getByRole('button', { name: '结束游览', exact: true }).click();
      await search.fill('六教');
      assert.deepEqual(
        await page.locator('.place-group').evaluateAll((groups) =>
          groups.map((group) => ({
            name: group.getAttribute('aria-label'),
            ids: [...group.querySelectorAll('.place-row')].map((row) =>
              row.getAttribute('data-place-id'),
            ),
          })),
        ),
        [
          { name: '精选地点', ids: ['teaching-six'] },
          { name: '其他建筑', ids: ['north-campus/teaching-north-middle'] },
        ],
      );
      assert.equal(
        await page.locator('.building-row strong').textContent(),
        '第十六教学楼',
      );
      assert.equal(await page.locator('.place-group h3').count(), 2);
      await page.locator('.place-row[data-place-id="teaching-six"]').click();
      await back();
      assert.equal(await search.inputValue(), '六教');
      await page.waitForFunction(
        () =>
          document.activeElement?.getAttribute('data-place-id') ===
          'teaching-six',
      );
      await page.getByTitle('清除搜索', { exact: true }).click();
      assert.deepEqual(await placeIds(), initialPlaces);
      assert.equal(
        await search.evaluate((el) => document.activeElement === el),
        true,
      );
      assert.deepEqual(
        await page
          .locator('.place-group')
          .evaluateAll((groups) =>
            groups.map((group) => group.getAttribute('aria-label')),
          ),
        ['教学', '文体', '校门', '路桥', '生活', '校园服务'],
      );
      await search.fill('不存在的校园地点');
      assert.equal(await page.locator('.place-row').count(), 0);
      await page.getByRole('button', { name: '清空搜索', exact: true }).click();
      assert.equal(await search.inputValue(), '');
      assert.deepEqual(await placeIds(), initialPlaces);
      assert.equal(
        await search.evaluate((el) => document.activeElement === el),
        true,
      );
      passed('精选与普通建筑搜索分组、分类恢复、返回焦点和空结果重置');
      await page.getByRole('tab', { name: '光影', exact: true }).click();
      await page.getByRole('button', { name: '夜晚', exact: true }).click();
      await page.getByRole('tab', { name: '图层', exact: true }).click();
      const labels = page.getByRole('switch', {
        name: '地点名称',
        exact: true,
      });
      await labels.click();
      assert.equal(await labels.getAttribute('aria-checked'), 'false');
      await page.getByRole('tab', { name: '地点', exact: true }).click();
      await page.getByRole('tab', { name: '光影', exact: true }).click();
      assert.equal(
        await page
          .getByRole('button', { name: '夜晚', exact: true })
          .getAttribute('aria-pressed'),
        'true',
      );
      await page.getByRole('tab', { name: '图层', exact: true }).click();
      assert.equal(await labels.getAttribute('aria-checked'), 'false');
      await labels.click();
      passed('切换菜单保留光照和图层状态');
      await page.getByRole('button', { name: '分享', exact: true }).click();
    } else {
      const touchViolations = await page.evaluate(() => {
        const selectors = [
          '.masthead button',
          '.masthead a.header-action',
          '.map-tools button',
          '.dock-heading button',
          '.panel-tabs [role="tab"]',
          '.place-row',
          '.tour-start',
        ];
        const bad = [];
        for (const sel of selectors) {
          for (const el of document.querySelectorAll(sel)) {
            const rect = el.getBoundingClientRect();
            if (rect.width === 0 && rect.height === 0) continue;
            if (rect.width < 44 || rect.height < 44) {
              bad.push(
                `${sel}:${Math.round(rect.width)}x${Math.round(rect.height)}`,
              );
            }
          }
        }
        return bad;
      });
      assert.deepEqual(
        touchViolations,
        [],
        `Mobile touch targets below 44px: ${touchViolations.join(', ')}`,
      );
      await minimap.click();
      await checkMinimap();
      for (const [w, h] of [
        [375, 667],
        [568, 320],
        [320, 568],
      ]) {
        await page.setViewportSize({ width: w, height: h });
        await checkMinimap();
      }
      await page.getByRole('button', { name: '更多工具', exact: true }).click();
      await page.getByRole('dialog').waitFor();
      await page.keyboard.press('Escape');
      await page.getByRole('dialog').waitFor({ state: 'hidden' });
      const body = page.locator('.dock-body');
      await body.evaluate((el) => el.scrollTo(0, 0));
      await page.waitForFunction(
        () => document.querySelector('.dock-body').scrollTop === 0,
      );
      await page.setViewportSize({ width, height: 844 });
      await page.waitForFunction(
        () => document.querySelector('.dock-body').clientHeight > 280,
      );
      assert.equal(await body.evaluate((el) => el.scrollTop), 0);
      passed('横竖屏切换保留图例与更多工具，手动上翻后保留阅读位置');
      await body.evaluate((el) => el.scrollTo(0, el.scrollHeight));
      await checkMinimap();
      await back();
      await page.locator('.place-row').first().waitFor();
      assert.equal(await minimap.getAttribute('aria-expanded'), 'false');
      assert.equal(
        await body.evaluate((el) => el.scrollTop),
        menuScrollBefore,
      );
      passed('从打开的小地图返回列表时恢复原来的滚动位置');
      await page.getByRole('button', { name: '收起面板', exact: true }).click();
      await page.getByRole('button', { name: '展开面板', exact: true }).click();
      passed('手机端详情返回与面板收起展开');
      await page.getByRole('tab', { name: '光影', exact: true }).click();
      await page.getByRole('button', { name: '夜晚', exact: true }).click();
      await page.getByRole('tab', { name: '地点', exact: true }).click();
      await search.fill('六教');
      await page.locator('.place-row[data-place-id="teaching-six"]').click();
      await page.getByRole('button', { name: '更多工具', exact: true }).click();
      await page
        .getByRole('dialog')
        .getByRole('button', { name: '分享', exact: true })
        .click();
    }
    await page
      .getByRole('dialog', { name: '分享', exact: true })
      .getByRole('button', { name: '复制链接', exact: true })
      .click();
    const share = page.getByRole('dialog', { name: '复制链接', exact: true });
    await share.waitFor();
    const input = share.getByRole('textbox', { name: '视角链接' });
    const link = new URL(await input.inputValue());
    assert.equal(new URLSearchParams(link.hash.slice(1)).get('light'), 'night');
    assert.equal(
      new URLSearchParams(link.hash.slice(1)).get('place'),
      'teaching-six',
    );
    await input.focus();
    assert.equal(
      await input.evaluate((el) => el.selectionEnd - el.selectionStart),
      (await input.inputValue()).length,
    );
    await page.keyboard.press('Escape');
    await share.waitFor({ state: 'hidden' });
    await page.waitForTimeout(200);
    assert.equal(
      await page.evaluate(() => document.activeElement?.tagName),
      'BUTTON',
    );
    passed('剪贴板受限时可复制分享链接并恢复焦点');
    await browser.closePage(page);
  }
  assert.deepEqual(errors, []);
  console.log(JSON.stringify({ passed: results.length, errors }, null, 2));
} finally {
  await browser.close();
}
