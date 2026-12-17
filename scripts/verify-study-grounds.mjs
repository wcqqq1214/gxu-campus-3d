// Independent sight lines through the shipped Teaching Six fitments and
// the seven south steps and the library's open north square.
import assert from 'node:assert/strict';
import { DoubleSide, Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { studyFronts } from '../lib/campus/study-rooms.ts';

export function studyGrounds({
  objects,
  read,
  geometry,
  checkTrim,
  library,
  ground,
  flights,
}) {
  const ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
  const buildings = read('buildings');
  function frame(front) {
    const {
      architecture: { origin, angle },
      elevation,
    } = buildings.find((b) => b.landmark === front.landmark);
    const [x, n] = origin,
      c = Math.cos(angle),
      s = Math.sin(angle);
    assert.ok(
      Math.hypot(
        x - front.origin[0],
        n - front.origin[1],
        elevation - front.origin[2],
      ) < 0.001,
    );
    assert.ok(Math.hypot(c - front.axis[0], s - front.axis[1]) < 0.00001);
    return (u, v, z) =>
      new Vector3(x + u * c - v * s, elevation + z, -n - u * s - v * c);
  }
  const [lp, vp] = studyFronts.map(frame);
  function mesh(key) {
    return new MeshBVH(geometry('college/' + key));
  }
  function down(bvh, pt) {
    ray.origin.copy(pt);
    const hit = bvh.raycastFirst(ray, DoubleSide, 0, 32);
    assert.ok(hit, bvh.geometry.name + ' at ' + pt.toArray());
    return hit.point.y;
  }
  assert(!objects.has('college/library-inlays'));
  checkTrim('college/library-court', library.get('axis'), 0.013, 0.023);
  const deck = mesh('library-court');
  const trim = mesh('library-portico');
  const lamps = mesh('library-portico-lights');
  for (const u of [-12.201, 11.101]) {
    for (const group of [trim, lamps]) {
      ray.origin.copy(lp(u, 59.6, 10));
      assert.equal(
        group.raycastFirst(ray, DoubleSide),
        null,
        'Lamp on the north square',
      );
    }
  }
  for (let x = -9; x <= 9; x++) {
    for (let y = 42; y <= 67; y++) down(deck, lp(x - 0.55, y, 2));
  }
  const square = mesh('library-square');
  const garden = mesh('library-garden');
  // Site checks use the final GLB tiles, including the hidden subgrade
  // under the library's open reading room.
  const red = library.get('red');
  for (let x = -33; x <= 53; x += 1) {
    const p = lp(x, 65.977, 7);
    down(x < -13 || x >= 12 ? square : deck, p);
    assert.equal(
      red.raycastFirst(ray, DoubleSide),
      null,
      'Sidewalk on the library apron',
    );
  }
  // Walk both service lanes and their returns under the galleries.
  // The eastern lane is concrete up to the stone bays. The west side
  // falls from the raised road to the loading door.
  const drive = mesh('library-lane');
  const flags = mesh('library-flags');
  const returns = mesh('library-returns');
  const metal = mesh('library-fittings');
  let stations = 0;
  for (const [u, start, end] of [
    [65, -23, 53],
    [-70, -20, 40],
  ]) {
    let last = down(drive, lp(u, start, 3));
    for (let v = start + 0.25; v <= end; v += 0.25) {
      const z = down(drive, lp(u, v, 3));
      assert(
        Math.abs(z - last) < 0.106,
        'Library drive grade ' + [u, v, last, z],
      );
      last = z;
      stations++;
    }
  }
  for (const [u, v] of [
    [-59, -21],
    [-45, -32],
    [55, -15],
    [45, -32],
    [59, -4],
  ]) {
    down(flags, lp(u, v, 4));
  }
  for (const [u, v] of [
    [59, -5.33],
    [58, -7.309],
    [56, -3.387],
    [-61.01, -5.19],
  ]) {
    const diff =
      down(returns, lp(u, v, 4)) - down(u < 0 ? drive : flags, lp(u, v, 4));
    assert(
      diff > 0.005 && diff < 0.018,
      'Library service bay markings ' + [u, v, diff],
    );
  }
  for (const [u, v] of [
    [65.26, -6.26],
    [66.73, -11.8],
    [-68.333, -5.991],
    [-71.19, 6.78],
    [55.629, -5.63],
  ]) {
    const diff =
      down(metal, lp(u, v, 4)) -
      down(u > 0 && u < 60 ? flags : drive, lp(u, v, 4));
    assert(
      diff > 0.02 && diff < 0.055,
      'Library drainage level ' + [u, v, diff],
    );
  }
  const foot = lp(58.59, -8.44, 4);
  let tread = down(returns, foot);
  const sill = tread - down(flags, foot);
  assert(sill > 0.017 && sill < 0.043, 'Library east threshold ' + sill);
  for (let i = 0; i < 15; i++) {
    const next = down(returns, lp(58.437 - (i + 0.5) * 0.27, -8.44, 4));
    assert(
      next - tread > 0.097 && next - tread < 0.197,
      'Library east stair ' + [i, next, tread],
    );
    tread = next;
  }
  console.log(
    'Library drives',
    stations,
    'east treads 15, covers 5, markings 4',
  );
  for (const part of [drive, flags, returns, metal]) part.geometry.dispose();
  const court = mesh('library-reading');
  const shop = mesh('library-shop');
  for (const x of [38.53, 53.81]) {
    let z = down(court, lp(x, 32.33, 1));
    for (let j = 0; j < 21; j++) {
      const h = down(court, lp(x, 32.402 + (j + 0.5) * 0.308, 2));
      assert(
        Math.abs(h - z - 0.16) < 0.004,
        'Reading court step ' + [j, x, z, h],
      );
      z = h;
    }
    assert(
      Math.abs(z - down(mesh('library-return'), lp(x, 39.218, 2))) < 0.047,
    );
  }
  let count = 0;
  for (let x = 37.433; x < 55.31; x += 0.61)
    for (let y = 22.37; y < 38.84; y += 0.52) {
      ray.origin.copy(lp(x, y, 3));
      const hits = ground
        .map((g) => g.raycastFirst(ray, DoubleSide))
        .filter(Boolean);
      assert(
        hits.length && hits.every((h) => Math.abs(h.point.y - 0.19) < 0.003),
        'Reading court terrain ' + [x, y],
      );
      count++;
    }
  // A missing character in the font subset would leave an empty frame.
  // Measure each sculpted glyph independently of the steel rack.
  const signs = shop.geometry.attributes.position;
  const glyphs = Array.from({ length: 8 }, () => new Set());
  const base = lp(0, 0, 0);
  for (let i = 0; i < signs.count; i++) {
    if (signs.getY(i) < 4 || signs.getY(i) > 4.87) continue;
    const x = signs.getX(i) - base.x,
      n = base.z - signs.getZ(i);
    const [c, s] = studyFronts[0].axis;
    const v = n * c - x * s,
      u = x * c + n * s;
    const j = Math.round((54.12 - u) / 0.926);
    if (j >= 0 && j < 8 && v < 28.5 && v > 24.7)
      glyphs[j].add(u.toFixed(3) + '/' + signs.getY(i).toFixed(3));
  }
  for (const [i, corners] of glyphs.entries())
    assert(
      corners.size >= 25,
      'Missing glyph ' + '阅读创造无限可能'[i] + ' ' + corners.size,
    );
  console.log(
    'Reading court ground',
    count,
    'steps 42 glyphs',
    glyphs.map((x) => x.size).join(','),
  );
  for (const tile of ground) tile.geometry.dispose();
  const slab = library.get('libraryCourtPaving');
  const lifts = [];
  for (const name of [
    'east',
    'west',
    'shelter',
    'shed-lights',
    'shade-east',
    'shade-west',
  ]) {
    assert.equal(
      objects.has('college/library-' + name),
      false,
      'North plaza parking ' + name,
    );
  }
  const { origin, axis } = studyFronts[0];
  const street = read('streetscape');
  for (const rows of [
    street.cycles,
    street.lamps,
    street.trees,
    street.frontage,
    street.beds,
    read('vegetation'),
  ]) {
    for (const [x, n] of rows) {
      const u = (x - origin[0]) * axis[0] + (n - origin[1]) * axis[1];
      const v = (n - origin[1]) * axis[0] - (x - origin[0]) * axis[1];
      const near = rows === street.cycles ? 35 : 45.8;
      assert.ok(
        !(Math.abs(u) < 50 && v > near && v < 67),
        'North square obstruction ' + [x, n, u, v],
      );
    }
  }
  // The paving runs across the full north front. Both beds end near
  // the wings. Nothing should be planted on the way to the road.
  for (const [lo, hi, v] of [
    [-49.7, -13.26, 55],
    [12.22, 49.81, 54.8],
  ]) {
    for (let i = 0; i <= 56; i++) {
      const x = lo + ((hi - lo) * i) / 56;
      const a = down(slab, lp(x, v - 0.041, 2));
      const b = down(square, lp(x, v + 0.041, 2));
      lifts.push(Math.abs(a - b));
      for (let j = 0; j < 10; j++) {
        const pt = lp(x, v + 0.11 + j * (x < -43.82 ? 0.45 : 0.96), 2);
        down(square, pt);
        assert.equal(garden.raycastFirst(ray, DoubleSide), null);
      }
    }
  }
  for (const x of [-38, -25, -16.7, 15.14, 26, 34.8]) {
    down(garden, lp(x, 44.3, 2));
  }
  assert.ok(
    Math.max(...lifts) < 0.046,
    'Library north seam ' + Math.max(...lifts),
  );

  // The bottom rise is measured from the exported surface of the plaza,
  // not the nominal building origin beneath the tile.
  let profiles = 0;
  for (const parts of flights) {
    const tiles = ['sixthTilepale', 'sixthTileblue'].map((key) =>
      parts.get(key),
    );
    function tile(x, y) {
      ray.origin.copy(vp(x, y, 2));
      const hits = tiles
        .map((t) => t.raycastFirst(ray, DoubleSide))
        .filter(Boolean);
      assert.ok(hits.length, 'Missing tile ' + [x, y]);
      return Math.max(...hits.map((h) => h.point.y));
    }
    for (let i = -13; i <= 13; i++) {
      const u = i + 0.131;
      const base = tile(u, -34.018);
      let last = base;
      for (let step = 0; step < 7; step++) {
        const p = vp(u, -33.966 + 0.35 * step + 0.14, 2);
        const h = down(parts.get('gateStone'), p);
        const rise = h - last;
        assert.ok(
          Math.abs(rise - 0.15) < (step ? 0.011 : 0.048),
          'Sixth riser ' + [i, step, rise],
        );
        last = h;
      }
      assert.ok(Math.abs(last - base - 1.05) < 0.048);
      assert.ok(
        Math.abs(last - down(parts.get('gateStone'), vp(u, -30.12, 2))) < 0.009,
      );
      if (Math.abs(u) < 6) assert.ok(Math.abs(last - tile(u, -29.81)) < 0.012);
      profiles++;
    }
    for (const item of parts.values()) item.geometry.dispose();
  }
  const ceiling = mesh('six-ceiling-lights');
  let cells = 0;
  for (const side of [-1, 1]) {
    for (let j = 0; j < 16; j++) {
      const centre = vp((j - 7.5) * 3, side * 33.14, 10);
      assert.ok(Math.abs(down(ceiling, centre) - centre.y + 0.754) < 0.007);
      cells++;
    }
    for (let i = 0; i < 4; i++) {
      for (const x of [-2.1, 2.1]) {
        const p = vp(x, side * (15.09 + i * 4.18), 5.6);
        assert.ok(Math.abs(down(ceiling, p) - p.y + 0.5735) < 0.007);
      }
    }
  }
  const facade = mesh('six-facade');
  let louvres = 0;
  for (const side of [-1, 1]) {
    ray.direction
      .copy(vp(0, 0, 0))
      .sub(vp(0, side, 0))
      .normalize();
    for (let tier = 0; tier < 4; tier++) {
      for (let i = -4; i <= 4; i++) {
        if (!tier && Math.abs(i) <= 3) continue;
        for (let j = 0; j < 4; j++) {
          ray.origin.copy(
            vp(i * 8.55 + 0.257, 32 * side, 9.404 + tier * 3.65 + j * 0.111),
          );
          const h = facade.raycastFirst(ray, DoubleSide, 0, 0.58);
          assert.ok(
            h && Math.abs(h.distance - 0.516) < 0.004,
            'Blade ' + [side, i, tier, j],
          );
          louvres++;
        }
      }
    }
  }
  for (const bvh of [deck, trim, square, garden, ceiling, facade])
    bvh.geometry.dispose();
  console.log(
    'Sixth south seven risers',
    profiles,
    'Library north square seams',
    lifts.length,
    'max lip mm',
    (Math.max(...lifts) * 1000).toFixed(2),
    'Sixth ceiling lights',
    cells,
    'gallery louvres',
    louvres,
  );
}
