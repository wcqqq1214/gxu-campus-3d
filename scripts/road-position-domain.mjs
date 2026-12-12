// Read the encoded lattice; decoded bounds shrink after each display trim.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

export async function roadPositionDomain(file) {
  return (await positionInfo(file, 'roads')).domain;
}

async function positionInfo(file, name, material) {
  const raw = fs.readFileSync(file),
    size = raw.readUInt32LE(12);
  const doc = JSON.parse(raw.subarray(20, 20 + size));
  const decode = await createPrimitiveDecoder(doc, raw.subarray(28 + size));
  const nodes = doc.nodes.filter(
    (n) => n.name.replace(/\.\d{3,}$/, '') === name,
  );
  assert.equal(nodes.length, 1);
  const losslessMaterials = [];
  let domain;
  let selected = false;
  for (const p of doc.meshes[nodes[0].mesh].primitives) {
    const matches = !material || doc.materials[p.material].name === material;
    // Other layers have independent grids. Ordinary roads must agree as a whole.
    if (!matches && name !== 'roads') continue;
    const current = decode(p, { positionDomainOnly: true });
    if (current === null) {
      assert.equal(name, 'roads', 'Expected quantized positions');
      losslessMaterials.push(doc.materials[p.material].name);
      continue;
    }
    if (domain) assert.deepEqual(current, domain);
    domain = current;
    if (matches) selected = true;
  }
  assert(selected, 'No encoded position domain');
  if (name === 'roads') assert.equal(domain.bits, 18);
  return { domain, losslessMaterials };
}

if (process.argv[1]?.endsWith('/road-position-domain.mjs')) {
  assert(
    process.argv[2],
    'Usage: node scripts/road-position-domain.mjs BASE_GLB [NODE [MATERIAL]] [--export]',
  );
  const args = process.argv.slice(3);
  const exporting = args.at(-1) === '--export';
  if (exporting) args.pop();
  const info = await positionInfo(process.argv[2], args[0] ?? 'roads', args[1]);
  console.log(JSON.stringify(exporting ? info : info.domain));
}
