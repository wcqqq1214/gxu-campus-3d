import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const data = JSON.parse(
  await readFile(new URL('../public/data/sources.json', import.meta.url)),
);
const landmarks = JSON.parse(
  await readFile(new URL('../public/data/landmarks.json', import.meta.url)),
);

test('全部地标的主来源和附加来源均可解析，来源ID唯一且链接完整', () => {
  const refs = Object.fromEntries(
    data.sources.map((source) => [source.id, source]),
  );
  assert.equal(
    Object.keys(refs).length,
    data.sources.length,
    'duplicate source IDs',
  );
  for (const place of landmarks) {
    for (const id of [place.reference, ...(place.additionalReferences ?? [])]) {
      const source = refs[id];
      assert.ok(source, `${place.id}: missing ${id}`);
      assert.ok(source.name.trim(), `${id}: missing name`);
      assert.ok(['http:', 'https:'].includes(new URL(source.url).protocol), id);
    }
  }
  assert.ok(refs.huicuiExterior2020.name.includes('荟萃'));
});

test('建模依据分类覆盖全部地点，并与可再生成的源目录一致', async () => {
  const catalogue = JSON.parse(
    await readFile(new URL('../data/landmarks.json', import.meta.url)),
  );
  const sculptures = JSON.parse(
    await readFile(new URL('../data/sculptures.json', import.meta.url)),
  );
  for (const place of landmarks) {
    assert.ok(
      ['photo', 'type', 'inferred'].includes(place.modelingBasis),
      place.id,
    );
    const source = [...catalogue, ...sculptures].find(
      (item) => item.id === place.id,
    );
    if (source) {
      assert.equal(place.modelingBasis, source.modelingBasis, place.id);
      assert.equal(place.description, source.description, place.id);
    }
  }
  assert.equal(
    landmarks.find((p) => p.id === 'teaching-two').modelingBasis,
    'photo',
  );
  assert.equal(
    landmarks.find((p) => p.id === 'new-east-gate').modelingBasis,
    'photo',
  );
  for (const id of ['bocui-bridge', 'huixian-bridge']) {
    assert.equal(landmarks.find((p) => p.id === id).modelingBasis, 'inferred');
  }
});

test('来源条目日期遵循结构化格式且不使用占位文本', () => {
  const isoDate = /^\d{4}(-\d{2}(-\d{2})?)?(T[\d:.]+Z)?$/;
  const placeholder = /^(unknown|n\/a|未注明|未知|不详|待核)$/i;
  for (const source of data.sources) {
    assert.match(String(source.retrievedAt), isoDate, `${source.id}: retrievedAt`);
    if (source.publishedAt !== null && source.publishedAt !== undefined) {
      assert.match(
        String(source.publishedAt),
        isoDate,
        `${source.id}: publishedAt`,
      );
    }
    for (const field of ['publishedAt', 'capturedAt', 'eventAt', 'retrievedAt']) {
      if (typeof source[field] === 'string') {
        assert.equal(
          placeholder.test(source[field].trim()),
          false,
          `${source.id}: placeholder ${field}=${source[field]}`,
        );
      }
    }
  }
});
