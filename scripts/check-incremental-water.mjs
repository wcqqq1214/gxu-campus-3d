// Verify the exported Biyun water and revetment use the same corrected datum.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const root = path.resolve(process.argv[2]);
process.chdir(root);
const read = (file) => JSON.parse(fs.readFileSync(root + '/' + file));
const config = read('data/biyun-lake.json');
const surface = read('public/data/surfaces.json').find(
  (item) => item.id === config.waterId,
);
const near = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.02;
const ring = [];
for (let index = 0; index < surface.vertices.length;) {
  const point = surface.vertices[index];
  const stretch = config.shoreline.replace.find((item) => near(item[0], point));
  if (!stretch) {
    ring.push(point);
    index++;
    continue;
  }
  const end = surface.vertices.findIndex(
    (item, other) => other > index && near(item, stretch.at(-1)),
  );
  assert(end > index, 'Biyun replacement does not rejoin the shoreline');
  ring.push(point, ...stretch.slice(1, -1), surface.vertices[end]);
  index = end + 1;
}

const raw = fs.readFileSync(root + '/public/models/base.glb');
const end = 20 + raw.readUInt32LE(12);
const doc = JSON.parse(raw.subarray(20, end).toString());
const decode = await createPrimitiveDecoder(doc, raw.subarray(end + 8));
const logicalName = (name) => name.replace(/\.\d{3,}$/, '');
function positions(name, material) {
  const node = doc.nodes.find((item) => logicalName(item.name) === name);
  assert(node, `Missing exported ${name} node`);
  const points = [];
  for (const primitive of doc.meshes[node.mesh].primitives) {
    if (material && doc.materials[primitive.material].name !== material)
      continue;
    const geometry = decode(primitive);
    const position = geometry.attributes.position;
    for (let i = 0; i < position.count; i++)
      points.push([position.getX(i), position.getY(i), position.getZ(i)]);
    geometry.dispose();
  }
  assert(points.length, `Missing decoded positions for ${name}`);
  return points;
}
const water = positions('water');
const bank = positions('site-biyun-lake', 'biyunLakeGranite');
const level = config.waterLevel;
const tolerance = 0.06;
for (const [x, y] of ring) {
  const atShore = (point) =>
    Math.abs(point[0] - x) < tolerance && Math.abs(point[2] + y) < tolerance;
  const waterZ = water.filter(atShore).map((point) => point[1]);
  assert(
    waterZ.some((z) => Math.abs(z - level) < tolerance),
    `Exported water at ${x},${y} is not ${level} m: ${JSON.stringify(waterZ)}`,
  );
  const bankZ = bank.filter(atShore).map((point) => point[1]);
  assert(
    bankZ.some(
      (z) => Math.abs(z - (level - config.revetment.foot)) < tolerance,
    ),
    `Exported revetment foot at ${x},${y} is not synchronized: ${JSON.stringify(bankZ)}`,
  );
  assert(
    bankZ.some((z) => z >= level + config.revetment.freeboard - tolerance),
    `Exported revetment crest at ${x},${y} does not retain the water`,
  );
}
const report = { waterLevel: level, checkedShoreVertices: ring.length };
fs.writeFileSync(
  root + '/work/incremental-candidate-glb.json',
  JSON.stringify(report, null, 2) + '\n',
);
console.log(JSON.stringify(report));
