// The browser and editable source share their near meshes and placements.
import { readFileSync } from 'node:fs';
import { Object3D, Vector3 } from 'three';
import { leafTone } from '../lib/campus/foliage.ts';
import { branchDetail } from '../lib/campus/crown-detail.ts';
import {
  treeAppearance,
  treeCrownWidthFactor,
  treeRotation,
} from '../lib/campus/vegetation.ts';
import { createRoadLights, roadIllumination } from '../lib/campus/night.ts';
import { lampReceivers } from '../lib/campus/road-surface.ts';
import { lightHeads, streetTemplates } from '../lib/campus/streetscape.ts';
import { sprigMesh, sprigTexture } from '../lib/campus/sprays.ts';

const plan = JSON.parse(
  readFileSync(new URL('../public/data/streetscape.json', import.meta.url)),
);
const texture = sprigTexture();
function mesh(g) {
  return {
    xyz: Array.from(g.attributes.position.array),
    rgb: Array.from(g.attributes.color.array),
    uv: g.attributes.uv ? Array.from(g.attributes.uv.array) : null,
    triangles: Array.from(g.index.array),
  };
}
const heads = [];
const models = streetTemplates(plan).map(
  ({ name, build, instances, detail }) => {
    for (const bulb of lightHeads(name)) {
      for (const instance of instances)
        heads.push(new Vector3(...bulb).applyMatrix4(instance.matrix));
    }
    const geometry = build(true);
    const foliage = detail ? sprigMesh(geometry, name) : null;
    return {
      name,
      body: mesh(geometry),
      bulbs: geometry.userData.bulbs,
      shoots: foliage ? mesh(foliage) : null,
      placements: instances.map(({ matrix, tint }) => [
        ...matrix.elements,
        ...tint.toArray(),
      ]),
    };
  },
);
// Source trees have their own scaling and orientation. Each branch assembly
// is linked to its original editable tree in street_garden.py.
const existing = JSON.parse(
  readFileSync(new URL('../public/data/vegetation.json', import.meta.url)),
);
const pose = new Object3D();
for (const type of [0, 1]) {
  const { body, shoots } = branchDetail(type);
  const placements = [];
  for (const [x, n, h, t, z] of existing) {
    if (t !== type) continue;
    const s = h / 9,
      width = s * treeCrownWidthFactor(x, n);
    pose.position.set(x, z, -n);
    pose.scale.set(width, s, width);
    pose.rotation.y = treeRotation(x, n);
    pose.updateMatrix();
    placements.push([...pose.matrix.elements, ...treeAppearance(x, n).tint]);
  }
  models.push({
    name: 'canopy' + type,
    body: mesh(body),
    shoots: mesh(shoots),
    placements,
  });
}
const { texture: pools, extent } = roadIllumination(createRoadLights(heads));
process.stdout.write(
  JSON.stringify({
    leafTone,
    mask: Buffer.from(texture.image.data).toString('base64'),
    size: texture.image.width,
    models,
    pools: {
      size: pools.image.width,
      extent: extent.toArray(),
      mask: Buffer.from(pools.image.data).toString('base64'),
      receivers: [...lampReceivers],
    },
  }),
);
