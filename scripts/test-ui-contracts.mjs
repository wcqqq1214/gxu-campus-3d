import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import ts from 'typescript';
import { englishMessages } from '../lib/campus/i18n/messages.ts';
import { campusNames } from '../lib/campus/i18n/names.ts';

const ROOT = new URL('..', import.meta.url);
const readText = (rel) => fs.readFileSync(new URL(rel, ROOT), 'utf8');
const readJson = (rel) => JSON.parse(readText(rel));

function collectTsxFiles(dirs) {
  return dirs.flatMap((dir) =>
    fs
      .readdirSync(new URL(dir + '/', ROOT), { recursive: true })
      .filter((file) => file.endsWith('.tsx'))
      .map((file) => `${dir}/${file}`),
  );
}

function hasVisibleTextChild(children) {
  for (const child of children) {
    if (ts.isJsxText(child) && child.text.trim()) return true;
    if (ts.isJsxExpression(child) && child.expression) {
      const expr = child.expression;
      // Ignore pure icon switches like {orbit ? <Pause /> : <Orbit />}
      if (
        ts.isConditionalExpression(expr) &&
        ts.isJsxElement(expr.whenTrue) &&
        ts.isJsxElement(expr.whenFalse)
      ) {
        continue;
      }
      if (ts.isJsxSelfClosingElement(expr) || ts.isJsxElement(expr)) continue;
      return true;
    }
    if (ts.isJsxElement(child)) {
      const tag = child.openingElement.tagName.getText();
      if (tag === 'span' || tag === 'small' || tag === 'strong') {
        const isAriaHidden = child.openingElement.attributes.properties.some(
          (p) =>
            ts.isJsxAttribute(p) &&
            p.name.text === 'aria-hidden' &&
            p.initializer &&
            ts.isStringLiteral(p.initializer) &&
            p.initializer.text === 'true',
        );
        if (!isAriaHidden && hasVisibleTextChild(child.children)) return true;
      } else if (hasVisibleTextChild(child.children)) {
        return true;
      }
    }
  }
  return false;
}

function hasSrOnlyChild(children) {
  for (const child of children) {
    if (ts.isJsxElement(child)) {
      const hasSr = child.openingElement.attributes.properties.some(
        (p) =>
          ts.isJsxAttribute(p) &&
          p.name.text === 'className' &&
          p.initializer &&
          ts.isStringLiteral(p.initializer) &&
          p.initializer.text.split(/\s+/).includes('sr-only'),
      );
      if (hasSr || hasSrOnlyChild(child.children)) return true;
    }
  }
  return false;
}

test('icon-only buttons expose an accessible name', () => {
  const buttonTags = new Set(['button', 'MapToolButton', 'ZoomToolButton']);
  const violations = [];
  for (const rel of collectTsxFiles(['app', 'components'])) {
    const source = readText(rel);
    const ast = ts.createSourceFile(rel, source, ts.ScriptTarget.Latest, true);
    function visit(node) {
      if (ts.isJsxElement(node)) {
        const tag = node.openingElement.tagName.getText(ast);
        if (buttonTags.has(tag)) {
          const attrs = node.openingElement.attributes.properties;
          const hasSpread = attrs.some((p) => ts.isJsxSpreadAttribute(p));
          const hasLabelAttr = attrs.some(
            (p) =>
              ts.isJsxAttribute(p) &&
              ['aria-label', 'aria-labelledby', 'label', 'title'].includes(
                p.name.text,
              ),
          );
          if (
            !hasSpread &&
            !hasLabelAttr &&
            !hasVisibleTextChild(node.children) &&
            !hasSrOnlyChild(node.children)
          ) {
            const line =
              ast.getLineAndCharacterOfPosition(node.getStart(ast)).line + 1;
            violations.push(`${rel}:${line} <${tag}>`);
          }
        }
      }
      ts.forEachChild(node, visit);
    }
    visit(ast);
  }
  assert.deepEqual(
    violations,
    [],
    `Icon-only buttons missing accessible names: ${violations.join(', ')}`,
  );
});

test('browser regression locators match current i18n messages or place names', () => {
  const landmarks = readJson('public/data/landmarks.json');
  const validStrings = new Set([
    ...Object.keys(englishMessages),
    ...Object.values(englishMessages),
    ...landmarks.map((l) => l.name),
    ...Object.keys(campusNames),
    ...Object.values(campusNames).flat(),
    '语言 / Language',
    'English',
    '中文',
  ]);
  for (const [zh, en] of Object.entries(campusNames)) {
    validStrings.add(`返回 ${zh}`);
    validStrings.add(`Back to ${en[1]}`);
  }
  for (const l of landmarks) {
    validStrings.add(`返回 ${l.name}`);
  }

  const scripts = [
    'scripts/check-menu-interactions-browser.mjs',
    'scripts/check-i18n-browser.mjs',
    'scripts/check-panel-camera-browser.mjs',
  ];
  const missing = [];
  for (const rel of scripts) {
    const source = readText(rel);
    const ast = ts.createSourceFile(rel, source, ts.ScriptTarget.Latest, true);
    function visit(node) {
      if (ts.isCallExpression(node)) {
        const callee = node.expression.getText(ast);
        if (
          callee.endsWith('.getByTitle') &&
          ts.isStringLiteral(node.arguments[0])
        ) {
          const literal = node.arguments[0].text;
          if (!validStrings.has(literal)) missing.push(`${rel}: ${literal}`);
        }
        if (
          callee.endsWith('.getByRole') &&
          node.arguments[1] &&
          ts.isObjectLiteralExpression(node.arguments[1])
        ) {
          for (const prop of node.arguments[1].properties) {
            if (
              ts.isPropertyAssignment(prop) &&
              prop.name.getText(ast) === 'name' &&
              ts.isStringLiteral(prop.initializer)
            ) {
              const literal = prop.initializer.text;
              if (!validStrings.has(literal))
                missing.push(`${rel}: ${literal}`);
            }
          }
        }
      }
      ts.forEachChild(node, visit);
    }
    visit(ast);
  }
  assert.deepEqual(
    missing,
    [],
    `Stale browser locators: ${missing.join(', ')}`,
  );
});

function jpegDimensions(buffer) {
  assert.equal(buffer[0], 0xff);
  assert.equal(buffer[1], 0xd8);
  let offset = 2;
  while (offset + 8 < buffer.length) {
    if (buffer[offset] !== 0xff) {
      offset++;
      continue;
    }
    const marker = buffer[offset + 1];
    if (marker === 0xc0 || marker === 0xc1 || marker === 0xc2) {
      return {
        height: buffer.readUInt16BE(offset + 5),
        width: buffer.readUInt16BE(offset + 7),
      };
    }
    const length = buffer.readUInt16BE(offset + 2);
    offset += 2 + length;
  }
  throw new Error('Missing JPEG SOF marker');
}

test('lighting preset thumbnails are 640x360 JPEGs', () => {
  for (const preset of ['morning', 'day', 'evening', 'night']) {
    const buf = fs.readFileSync(
      new URL(`public/images/presets/${preset}.jpg`, ROOT),
    );
    assert.deepEqual(jpegDimensions(buf), { width: 640, height: 360 }, preset);
  }
});

test('repository keeps local artifacts out of output/outputs directories', () => {
  for (const forbidden of ['output', 'outputs']) {
    assert.equal(
      fs.existsSync(path.join(ROOT.pathname, forbidden)),
      false,
      `Forbidden top-level directory exists: ${forbidden}/`,
    );
  }
});

test('createScene keeps core scene.ts modular without closure bloat', () => {
  const lines = readText('lib/campus/scene.ts').split('\n').length;
  assert.ok(
    lines <= 1250,
    `lib/campus/scene.ts grew to ${lines} lines (limit 1250); extract helpers into focused modules`,
  );
});

test('UI components never expose internal modelingBasis or zone fields', () => {
  for (const rel of collectTsxFiles(['app', 'components'])) {
    const source = readText(rel);
    assert.equal(
      /\bmodelingBasis\b/.test(source),
      false,
      `${rel} must not expose internal modelingBasis`,
    );
    assert.equal(
      /\.\s*zone\b/.test(source),
      false,
      `${rel} must not expose internal modeling zone`,
    );
  }
});

test('CSS preserves >= 44px touch targets for primary mobile interactive controls', () => {
  const css = readText('app/globals.css');
  for (const selector of [
    '.header-action',
    '.dock-toggle',
    '.dock-back',
    '.detail-actions button',
    '.place-row',
    '.tour-start',
    ".panel-tabs [data-slot='tabs-trigger']",
    '.map-tools button',
  ]) {
    const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const match = new RegExp(
      `${escaped}[^{]*\\{[^}]*(?:min-height|height)\\s*:\\s*(?:4[4-9]|[5-9]\\d)px`,
      's',
    ).test(css);
    assert.ok(
      match,
      `Missing >= 44px height rule for ${selector} in app/globals.css`,
    );
  }
});
