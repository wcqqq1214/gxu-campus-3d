// Match the source anchors to the actual quantized high-detail zone,
// independently of the Blender extraction and renderer.
import { strict as assert } from 'node:assert';
import { readFileSync } from 'node:fs';
import { Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const read = (path) => JSON.parse(readFileSync(path));
const plan = read(process.argv[2] ?? 'public/data/facade-fittings.json');
const manifest = read('public/data/models.json');
const used = new Set(),
  issues = [],
  totals = {};
let error = 0,
  count = 0,
  points = 0;
const v = new Vector3();
for (const zone of manifest.zones) {
  const blocks = Object.entries(plan.blocks).filter(
    ([, b]) => b[0] === zone.id,
  );
  if (!blocks.length) continue;
  const bytes = readFileSync('public/' + zone.url);
  const end = bytes.readUInt32LE(12) + 20;
  const doc = JSON.parse(bytes.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, bytes.subarray(end + 8));
  const supports = { glass: [], wall: [], cabinet: [] };
  for (const node of doc.nodes) {
    if (node.name !== zone.id || node.mesh == null) continue;
    assert(!node.matrix && !node.translation && !node.rotation && !node.scale);
    for (const p of doc.meshes[node.mesh].primitives) {
      const name = doc.materials[p.material].name;
      const kind = ['glass', 'shadeGlass'].includes(name)
        ? 'glass'
        : name === 'paleRoof'
          ? 'cabinet'
          : 'wall';
      const geo = decode(p);
      supports[kind].push(new MeshBVH(geo));
    }
  }
  for (const [fid, [, stacks]] of blocks) {
    assert(zone.featureIds.includes(fid), fid);
    used.add(fid);
    for (const [key, e, n, theta, sx, , sz, ...heights] of stacks) {
      assert(plan.templates[key]);
      const a = theta * 0.00001;
      const pipe = ['downpipe', 'outlet', 'elbow'].includes(key);
      const kind = pipe ? 'wall' : key === 'condenser' ? 'cabinet' : 'glass';
      const w =
        ({
          wide: 3.8,
          school: 2.1,
          paired: 2.1,
          hood: 2.1,
          grille: 2.1,
          door: 2.2,
          enclosure: 3.4,
          sunshade: 3.4,
          condenser: 0.85,
        }[key] ?? 0) *
        sx *
        0.0001;
      for (const z of heights) {
        const y =
          z * 0.001 +
          (key === 'sunshade'
            ? -0.09
            : key === 'downpipe'
              ? 1.65 * sz * 0.0001
              : 0);
        count++;
        totals[key] = (totals[key] ?? 0) + 1;
        for (const dx of pipe ? [0] : [-w * 0.39, w * 0.39]) {
          v.set(e * 0.001 + dx * Math.cos(a), y, -n * 0.001 - dx * Math.sin(a));
          let best = Infinity;
          for (const tree of supports[kind]) {
            const hit = tree.closestPointToPoint(v, {}, 0, 0.025);
            if (hit) best = Math.min(best, hit.distance);
          }
          points++;
          if (best > 0.016) issues.push([fid, key, e, n, z, dx, best]);
          else error = Math.max(error, best);
        }
      }
    }
  }
}
console.log({
  buildings: used.size,
  count,
  points,
  totals,
  worstMillimeters: error * 1000,
  failures: issues.length,
});
assert.equal(used.size, Object.keys(plan.blocks).length);
assert(!issues.length, JSON.stringify(issues.slice(0, 10)));
