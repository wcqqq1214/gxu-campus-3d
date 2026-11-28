import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { DoubleSide, Mesh, MeshBasicMaterial, Raycaster, Vector3 } from 'three';

import { createPrimitiveDecoder } from './draco-geometry.mjs';

// World-space probes from the two zoom-dependent flicker reproductions.
const sites = [
  {
    node: 'chunk-n2-n3',
    exposed: ['entryGrassPaver'],
    materials: ['entryGrassPaver', 'green', 'path'],
    points: [[-491.40725, 2.16, 916.59675]],
  },
  {
    node: 'chunk-p0-n1',
    exposed: ['paleRoof', 'Office animalWest'],
    materials: ['paleRoof', 'Office animalWest'],
    points: [
      [236.09275, 24.98, 250.09675],
      [237.34275, 24.98, 249.84675],
      [238.59275, 24.98, 249.59675],
    ],
  },
];

async function readModel(name) {
  const raw = await readFile(
    new URL(`../public/models/${name}.glb`, import.meta.url),
  );
  const end = 20 + raw.readUInt32LE(12);
  const doc = JSON.parse(raw.subarray(20, end));
  return {
    doc,
    decode: await createPrimitiveDecoder(doc, raw.subarray(end + 8)),
  };
}

for (const lod of ['base', 'near']) {
  test(`${lod} 导出模型的植草铺装和动科学院西翼屋面各只有一层可见饰面`, async () => {
    const base = lod === 'base' ? await readModel('base') : null;
    for (const site of sites) {
      const { doc, decode } = base ?? (await readModel(site.node));
      const node = doc.nodes.find((n) => n.name === site.node);
      const meshes = doc.meshes[node.mesh].primitives.flatMap((primitive) => {
        const name = doc.materials[primitive.material].name;
        if (!site.materials.includes(name)) return [];
        const mesh = new Mesh(
          decode(primitive),
          new MeshBasicMaterial({ side: DoubleSide }),
        );
        mesh.name = name;
        return [mesh];
      });
      for (const [x, y, z] of site.points) {
        // The mapped probes lie on the eave. Quantization can put the ray on
        // either side. The exposed finish must still have clear depth behind it.
        const ray = new Raycaster(
          new Vector3(x, y + 0.03, z),
          new Vector3(0, -1, 0),
          0,
          0.15,
        );
        const [top, ...below] = ray.intersectObjects(meshes);
        const where = `${site.node} at ${[x, y, z].join(',')}`;
        assert.ok(top && site.exposed.includes(top.object.name), where);
        assert.ok(
          below.every(
            (hit) =>
              hit.object.name === top.object.name ||
              hit.distance - top.distance > 0.03,
          ),
          `stacked finishes at ${where}`,
        );
      }
      for (const mesh of meshes) {
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
    }
  });
}
