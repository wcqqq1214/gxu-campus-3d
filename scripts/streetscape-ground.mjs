// Sample the delivered GLBs, not the 20 m DEM. Red paving, tree pits and
// grade corrections in the editable model are much smaller than a DEM cell.
import fs from 'node:fs';
import { Matrix4, Quaternion, Vector3 } from 'three';
import path from 'node:path';
import { createPrimitiveDecoder } from './draco-geometry.mjs';

const output = process.argv[2];
const x0 = -1220,
  n0 = -1608,
  scale = 2;
const width = 4881,
  height = 6433,
  count = width * height;
const elevation = new Float32Array(count).fill(-Infinity);
const flags = new Uint8Array(count);
const campus = { x0, n0, width, height, scale, flags, elevation };
const parking = {
  cycles: [],
  shuttles: [],
  island: [],
  trees: [],
  shrubs: [],
  lampSeats: [],
};
// Sample the narrow tree grates and drain channel at 10 cm on the two
// documented avenue sections. At campus resolution a curb may disappear.
const avenues = { x0: -487, n0: -1155, scale: 10, width: 2190, height: 2520 };
const vergeCells = avenues.width * avenues.height;
const profiles = {
  ...avenues,
  flags: new Uint8Array(vergeCells),
  elevation: new Float32Array(vergeCells).fill(-Infinity),
};
const turf = 1,
  street = 2,
  walk = 4,
  solid = 8,
  fixed = 16,
  pavement = 32;
function classify(node, name) {
  // The legacy arms on Nongyuan Rd. stand 8 m up, unlike a low kerb.
  if (name === 'lampMetal' || name === 'lampGlass') return solid;
  if (name === 'grass' || name === 'green') return turf;
  if (name === 'asphalt') return street;
  if (name === 'road') return pavement;
  if (
    ['path', 'yucaiSidewalkAggregate', 'pavingRed', 'westWalkRedBond'].includes(
      name,
    )
  )
    return walk;
  if (/^(?:chunk-|landmark-)/.test(node) && !/^(?:leaf|bark|lamp)/.test(name))
    return solid;
  return fixed;
}

// Cell centres are at integer half-metres. For planting take the top of
// overlapping lawn faces. Always reject *any* other surface in the column.
function raster(geom, tag, grid = campus) {
  const { x0, n0, width, height, scale, flags, elevation } = grid;
  const p = geom.getAttribute('position').array;
  const ids = geom.index.array;
  for (let i = 0; i < ids.length; i += 3) {
    const a = ids[i] * 3,
      b = ids[i + 1] * 3,
      c = ids[i + 2] * 3;
    const x = (p[a] - x0) * scale,
      y = (-p[a + 2] - n0) * scale;
    const bx = (p[b] - p[a]) * scale,
      by = (p[a + 2] - p[b + 2]) * scale;
    const cx = (p[c] - p[a]) * scale,
      cy = (p[a + 2] - p[c + 2]) * scale;
    const d = bx * cy - cx * by;
    if (Math.abs(d) < 1e-9) continue;
    const left = Math.max(0, Math.ceil(x + Math.min(0, bx, cx)));
    const right = Math.min(width - 1, Math.floor(x + Math.max(0, bx, cx)));
    const bottom = Math.max(0, Math.ceil(y + Math.min(0, by, cy)));
    const top = Math.min(height - 1, Math.floor(y + Math.max(0, by, cy)));
    if (right < left || top < bottom) continue;
    for (let row = bottom; row <= top; row++)
      for (let u = left; u <= right; u++) {
        const s = ((u - x) * cy - (row - y) * cx) / d,
          t = (bx * (row - y) - by * (u - x)) / d;
        if (s < -1e-8 || t < -1e-8 || s + t > 1.00000001) continue;
        const k = row * width + u;
        flags[k] |= tag;
        const z =
          p[a + 1] + s * (p[b + 1] - p[a + 1]) + t * (p[c + 1] - p[a + 1]);
        if (z > elevation[k]) elevation[k] = z;
      }
  }
  // Slender, vertical fixtures may miss every sample centre. Reserve
  // their vertices too, including eaves, railings, posts and fixed trees.
  if (grid === campus && (tag === solid || tag === fixed)) {
    for (let i = 0; i < p.length; i += 3) {
      const x = Math.round((p[i] - x0) * scale),
        y = Math.round((-p[i + 2] - n0) * scale);
      if (x >= 0 && y >= 0 && x < width && y < height)
        flags[y * width + x] |= tag;
    }
  }
}

async function sample(file, base) {
  const bytes = fs.readFileSync('public/' + file);
  const end = 20 + bytes.readUInt32LE(12);
  const doc = JSON.parse(bytes.toString('utf8', 20, end));
  const decode = await createPrimitiveDecoder(doc, bytes.subarray(end + 8));
  function visit(index, parent) {
    const node = doc.nodes[index];
    if (node.extras?.GXU_Shrubs)
      parking.shrubs.push(...JSON.parse(node.extras.GXU_Shrubs));
    if (node.extras?.GXU_LampSeats) {
      const posts = JSON.parse(node.extras.GXU_LampSeats);
      parking.lampSeats.push(...posts);
      if (node.extras.GXU_Fitment === 'college/student-walk')
        parking.activityLampSeats = posts;
    }
    if (node.extras?.GXU_CourtTrees)
      parking.trees.push(...JSON.parse(node.extras.GXU_CourtTrees));
    if (node.extras?.GXU_Parking) {
      const guides = JSON.parse(node.extras.GXU_Parking);
      parking.cycles.push(...guides.cycles);
      parking.shuttles.push(...(guides.shuttles ?? []));
      parking.island.push(...guides.island);
    }
    if (
      node.name?.startsWith('navigation-') ||
      // Decorative paint sits entirely on asphalt. It must not set a
      // second obstacle buffer or alter the height of nearby rain inlets.
      node.extras?.GXU_Fitment?.startsWith('markings/') ||
      node.extras?.layer === 'navigation'
    )
      return;
    const frame = node.matrix
      ? new Matrix4().fromArray(node.matrix)
      : new Matrix4().compose(
          new Vector3(...(node.translation ?? [0, 0, 0])),
          new Quaternion(...(node.rotation ?? [0, 0, 0, 1])),
          new Vector3(...(node.scale ?? [1, 1, 1])),
        );
    frame.premultiply(parent);
    for (const child of node.children ?? []) visit(child, frame);
    if (node.mesh == null) return;
    for (const prim of doc.meshes[node.mesh].primitives) {
      const name = doc.materials[prim.material].name;
      // These surfaces extend past the road edges. Reserve the drop-off
      // for traffic and let only the surveyed trees stand on the walk.
      const tag = ['college/library-red', 'huicui/dropoff'].includes(
        node.extras?.GXU_Fitment,
      )
        ? fixed
        : classify(node.name, name);
      if (!base && tag !== solid && tag !== fixed) continue;
      const geom = decode(prim);
      raster(geom.applyMatrix4(frame), tag);
      if (base && tag === walk) raster(geom, 1, profiles);
      else if (base && tag === street) raster(geom, 2, profiles);
      else if (
        base &&
        ['curb', 'roadWhite', 'roadYellow', 'yucaiSidewalkGrate'].includes(name)
      )
        raster(geom, 4, profiles);
      geom.dispose();
    }
  }
  for (const index of doc.scenes[doc.scene ?? 0].nodes)
    visit(index, new Matrix4());
}

// Chamfer distances (decimetres). The planner adds a margin for the
// approx. 8% diagonal error and checks final footprints independently.
function distance(mask) {
  const a = new Uint8Array(count);
  for (let i = 0; i < count; i++) a[i] = flags[i] & mask ? 0 : 255;
  for (let i = width + 1; i < count - 1; i++)
    a[i] = Math.min(
      a[i],
      a[i - 1] + 5,
      a[i - width] + 5,
      a[i - width - 1] + 7,
      a[i - width + 1] + 7,
    );
  for (let i = count - width - 2; i >= 1; i--)
    a[i] = Math.min(
      a[i],
      a[i + 1] + 5,
      a[i + width] + 5,
      a[i + width - 1] + 7,
      a[i + width + 1] + 7,
    );
  return a;
}

const models = JSON.parse(fs.readFileSync('public/data/models.json'));
await sample(models.base.url, true);
for (const item of [
  ...models.landmarks,
  ...models.zones,
  ...models.infrastructure,
  ...models.sports,
  ...(models.fitments ? [models.fitments] : []),
])
  await sample(item.url, false);
fs.writeFileSync(
  path.join(output, 'grid.json'),
  JSON.stringify({ x0, n0, scale, width, height }),
);
fs.writeFileSync(path.join(output, 'elevation'), Buffer.from(elevation.buffer));
fs.writeFileSync(path.join(output, 'flags'), flags);
fs.writeFileSync(path.join(output, 'parking.json'), JSON.stringify(parking));
fs.writeFileSync(path.join(output, 'avenues.json'), JSON.stringify(avenues));
fs.writeFileSync(path.join(output, 'avenues-flags'), profiles.flags);
fs.writeFileSync(
  path.join(output, 'avenues-z'),
  Buffer.from(profiles.elevation.buffer),
);
for (const [label, mask] of Object.entries({
  boulevard: street,
  lane: street | pavement,
  path: walk,
  wall: solid,
  obstacle: solid | fixed,
  hard: solid | fixed | street | pavement | walk,
}))
  fs.writeFileSync(path.join(output, label), distance(mask));
