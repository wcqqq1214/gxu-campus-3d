// Check every authored rooftop equipment pad against the actual decoded
// building in both LODs, independently of the source scene's ray casts.
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const manifest = JSON.parse(readFileSync('public/data/models.json'));
function read(path) {
  const bytes = readFileSync(path);
  const end = 20 + bytes.readUInt32LE(12);
  const doc = JSON.parse(bytes.toString('utf8', 20, end));
  return { doc, bin: bytes.subarray(end + 8) };
}

function supports(geometry, query) {
  const p = geometry.attributes.position.array,
    ids = geometry.index.array;
  for (let i = 0; i < ids.length; i += 3) {
    const a = ids[i] * 3,
      b = ids[i + 1] * 3,
      c = ids[i + 2] * 3;
    const x = p[a],
      z = p[a + 2],
      bx = p[b] - x,
      bz = p[b + 2] - z,
      cx = p[c] - x,
      cz = p[c + 2] - z;
    const area = bx * cz - bz * cx;
    if (Math.abs(area) < 1e-7) continue;
    for (const pt of query) {
      if (pt.ok) continue;
      const dx = pt.x - x,
        dz = pt.z - z;
      const u = (dx * cz - dz * cx) / area,
        v = (bx * dz - bz * dx) / area;
      if (u < -1e-5 || v < -1e-5 || u + v > 1.00001) continue;
      const y = p[a + 1] * (1 - u - v) + p[b + 1] * u + p[c + 1] * v;
      if (Math.abs(y - pt.y) < 0.017) pt.ok = true;
    }
  }
}

export async function unsupportedPads(
  file = 'public/' + manifest.fitments.url,
) {
  const { nodes } = read(file).doc;
  const records = nodes.flatMap((n) => JSON.parse(n.extras?.GXU_Seats ?? '[]'));
  const supportsByBuilding = new Map(
    nodes
      .filter((n) => n.extras?.GXU_Collectors)
      .map((n) => [
        n.extras.GXU_Fitment.slice('dongyuan/'.length),
        JSON.parse(n.extras.GXU_Collectors),
      ]),
  );
  assert.equal(supportsByBuilding.size, 4, 'Dongyuan roof records');
  const issues = [];
  const base = read('public/' + manifest.base.url);
  const decodeBase = await createPrimitiveDecoder(base.doc, base.bin);
  const matched = new Set();
  for (const group of manifest.zones) {
    const rows = records.filter((r) => group.featureIds.includes(r[0]));
    const solar = group.featureIds.filter((k) => supportsByBuilding.has(k));
    if (!rows.length && !solar.length) continue;
    for (const [id] of rows) matched.add(id);
    for (const id of solar) matched.add(id);
    const near = read('public/' + group.url);
    for (const { doc, bin } of [base, near]) {
      const decoder =
        doc === base.doc ? decodeBase : await createPrimitiveDecoder(doc, bin);
      const query = [];
      for (const id of solar)
        for (const [x, n, y] of supportsByBuilding.get(id))
          query.push({ x, z: -n, y, ok: false, row: [id, x, n, y] });
      for (const row of rows) {
        const [, x, n, y, a, large] = row;
        for (const du of large ? [-2.425, 0, 2.425] : [-1.765, 0, 1.765])
          for (const dv of [-1.055, 0, 1.055])
            query.push({
              x: x + du * Math.cos(a) - dv * Math.sin(a),
              z: -n - dv * Math.cos(a) - du * Math.sin(a),
              y,
              ok: false,
              row,
            });
      }
      for (const node of doc.nodes) {
        if (node.name !== group.id) continue;
        assert(
          !node.matrix && !node.translation && !node.rotation && !node.scale,
          'expected world-space vertices',
        );
        for (const p of doc.meshes[node.mesh].primitives) {
          if (
            !['paleRoof', 'EastDorm_roof'].includes(
              doc.materials[p.material].name,
            )
          )
            continue;
          supports(decoder(p), query);
        }
      }
      for (const bad of new Set(
        query.filter((pt) => !pt.ok).map((pt) => pt.row),
      ))
        issues.push([group.id, doc === base.doc ? 'base' : 'detail', ...bad]);
    }
  }
  assert.equal(
    matched.size,
    new Set([...records.map((r) => r[0]), ...supportsByBuilding.keys()]).size,
  );
  return {
    issues,
    buildings: matched.size,
    pads: records.length,
    supports: [...supportsByBuilding.values()].reduce(
      (n, v) => n + v.length,
      0,
    ),
  };
}

if (import.meta.main) {
  const report = await unsupportedPads(process.argv[2]);
  console.log(
    'Roof checks',
    report.buildings,
    report.pads,
    report.supports,
    report.issues.length,
    report.issues.slice(0, 8),
  );
  if (report.issues.length > 0) process.exitCode = 1;
}
