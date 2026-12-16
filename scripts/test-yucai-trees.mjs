import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { Box3, DoubleSide, Matrix4, Quaternion, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

// The plaza trees are shared mesh instances inside base.glb. They do not
// appear in vegetation.json, so the general planting audit cannot see them.
async function asset({ url }) {
  const file = readFileSync('public/' + url);
  const end = 20 + file.readUInt32LE(12);
  const doc = JSON.parse(file.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, file.subarray(end + 8));
  return {
    nodes: doc.nodes,
    parts: (node) => doc.meshes[node.mesh].primitives,
    decode,
    doc,
  };
}

function transform(node) {
  if (node.matrix) return new Matrix4().fromArray(node.matrix);
  return new Matrix4().compose(
    new Vector3(...(node.translation ?? [])),
    new Quaternion(...(node.rotation ?? [])),
    new Vector3(...(node.scale ?? [1, 1, 1])),
  );
}

await test('育才广场树冠避开综合实验大楼近远景、窗框和檐灯', async () => {
  const catalog = JSON.parse(readFileSync('public/data/models.json', 'utf8'));
  const base = await asset(catalog.base);
  const near = await asset(
    catalog.landmarks.find((l) => l.id === 'laboratory'),
  );
  const trim = await asset(catalog.fitments);
  const trees = base.nodes.filter((n) =>
    n.name?.startsWith('yucai-plaza-garden-tree-'),
  );
  assert.equal(trees.length, 25);
  const surfaces = [];
  function include(model, node) {
    assert(node);
    for (const p of model.parts(node)) {
      const g = model.decode(p).applyMatrix4(transform(node));
      surfaces.push({ name: node.name, bvh: new MeshBVH(g) });
    }
  }
  for (const model of [base, near]) {
    include(
      model,
      model.nodes.find((n) => n.name === 'landmark-laboratory'),
    );
  }
  for (const key of ['lab-entrance', 'lab-gallery', 'lab-lights']) {
    include(
      trim,
      trim.nodes.find((n) => n.extras?.GXU_Fitment === 'college/' + key),
    );
  }
  const templates = new Map();
  for (const tree of trees) {
    const pose = transform(tree);
    const bounds = new Box3();
    for (const part of base.parts(tree)) {
      if (!templates.has(part)) {
        const g = base.decode(part);
        g.boundsTree = new MeshBVH(g);
        templates.set(part, g);
      }
      const mesh = templates.get(part);
      const box = mesh.boundingBox.clone().applyMatrix4(pose);
      bounds.union(box);
      for (const { name, bvh } of surfaces) {
        if (!bvh.geometry.boundingBox.intersectsBox(box)) continue;
        assert(
          !bvh.intersectsGeometry(mesh, pose),
          tree.name + ' intersects ' + name,
        );
      }
    }
    if (tree.name !== 'yucai-plaza-garden-tree-01') continue;
    const { x, z } = new Vector3().setFromMatrixPosition(pose);
    const down = new Ray(new Vector3(x, 10, z), new Vector3(0, -1, 0));
    const ground = base.nodes.find((n) => n.name === 'terrain.001');
    const hits = [];
    for (const p of base.parts(ground)) {
      if (base.doc.materials[p.material].name !== 'grass') continue;
      const { min, max } = base.doc.accessors[p.attributes.POSITION];
      if (x < min[0] || x > max[0] || z < min[2] || z > max[2]) continue;
      const hit = new MeshBVH(base.decode(p)).raycastFirst(down, DoubleSide);
      if (hit) hits.push(hit.point.y);
    }
    const surface = Math.max(...hits);
    assert(
      surface >= bounds.min.y && surface - bounds.min.y < 0.25,
      'East tree root',
    );
    const height = bounds.max.y - surface;
    assert(height > 11 && height < 16, 'South steps crown height ' + height);
    assert(bounds.max.x - bounds.min.x > height, 'Expected a spreading crown');
  }
});
