import * as THREE from 'three';

// Decorative planting inside Jinghu (way/685589481), not surveyed positions.
// Keep it along the west bank and leave the long view of the portico open.
export function jinghuLotus() {
  const points: number[] = [];
  const colors: number[] = [];
  const veins: number[] = [];
  const indices: number[] = [];
  const tau = 2 * Math.PI;
  let seed = 528;
  const random = () =>
    (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  function vertex(
    x: number,
    y: number,
    z: number,
    color: THREE.Color,
    light = 1,
    u = 0,
    v = -3,
  ) {
    points.push(x, y, z);
    colors.push(color.r * light, color.g * light, color.b * light);
    veins.push(u, v);
    return points.length / 3 - 1;
  }
  function quad(a: number, b: number, c: number, d: number) {
    indices.push(a, b, c, c, d, a);
  }
  const stem = new THREE.Color('#658243');
  const pollen = new THREE.Color('#ffba32');
  const anther = new THREE.Color('#ffdb64');
  const pink = new THREE.Color('#df2755');
  const ivory = new THREE.Color('#ffdfdd');
  function petiole(x: number, z: number, height: number) {
    for (let j = 0; j <= 5; j++) {
      const a = (j * tau) / 5;
      const dx = 0.006 * Math.cos(a),
        dz = 0.006 * Math.sin(a);
      const i = vertex(x + dx, -0.06, z + dz, stem);
      vertex(x + dx, height, z + dz, stem);
      if (j) quad(i - 2, i - 1, i + 1, i);
    }
  }
  function bloom(x: number, z: number) {
    const h = 0.23 + random() * 0.39;
    const radius = 0.1 + random() * 0.055;
    const phase = random() * tau;
    for (let j = 0; j <= 8; j++) {
      const a = (j * tau) / 8;
      const dx = Math.cos(a),
        dz = Math.sin(a);
      const i = vertex(x + 0.007 * dx, -0.06, z + 0.007 * dz, stem);
      vertex(x + 0.006 * dx, h, z + 0.006 * dz, stem);
      vertex(x + 0.027 * dx, h + 0.046, z + 0.027 * dz, pollen);
      vertex(x + 0.001 * dx, h + 0.052, z + 0.001 * dz, pollen);
      if (j) for (let k = i; k < i + 3; k++) quad(k - 4, k - 3, k + 1, k);
    }
    for (let j = 0; j < 24; j++) {
      const a = phase + (j * tau) / 24;
      const dx = Math.cos(a),
        dz = Math.sin(a);
      const top = h + 0.052 + 0.006 * Math.cos(j * 4.7);
      const i = vertex(x + dx * 0.016, h + 0.024, z + dz * 0.016, pollen);
      vertex(
        x + dx * 0.034 - dz * 0.0025,
        top,
        z + dz * 0.034 + dx * 0.0025,
        anther,
      );
      vertex(
        x + dx * 0.034 + dz * 0.0025,
        top,
        z + dz * 0.034 - dx * 0.0025,
        anther,
      );
      vertex(x + dx * 0.034, top + 0.005, z + dz * 0.034, anther);
      indices.push(i, i + 1, i + 2, i + 2, i + 1, i + 3);
    }
    for (let j = 0; j < 19; j++) {
      const a = phase + j * 2.4,
        dx = Math.cos(a),
        dz = Math.sin(a);
      const open = (1 - j / 34) * (1.04 + 0.19 * Math.cos(phase));
      // A curved shell with a common tip and base. Keep the innermost
      // petals short enough to reveal the ring of anthers from above.
      const base = vertex(x + dx * 0.006, h, z + dz * 0.006, ivory, 0.65, 0, 2);
      for (const t of [0.2, 0.51, 0.79, 0.935]) {
        const r = radius * (0.055 + open * Math.sin(t * 1.42) + 0.13 * t);
        const width = radius * 0.36 * Math.sqrt(Math.sin(Math.PI * t));
        const color = ivory.clone().lerp(pink, t ** 4 * 0.91);
        for (let k = 0; k < 4; k++) {
          const side = (2 * k) / 3 - 1;
          const y =
            h +
            radius *
              (t * (0.9 - 0.82 * open + 0.052 * Math.sin(a)) +
                0.21 * t * t +
                side * side * 0.13 * Math.sin(t * Math.PI));
          const i = vertex(
            x + r * dx - width * side * dz,
            y,
            z + r * dz + width * side * dx,
            color,
            1.28 - 0.18 * side * side,
            side,
            2 + t,
          );
          if (!k) continue;
          if (i <= base + 4) indices.push(base, i, i - 1);
          else quad(i - 5, i - 4, i, i - 1);
        }
      }
      const reach = radius * (0.185 + open * Math.sin(1.42));
      const tip = vertex(
        x + reach * dx,
        h + radius * (1.11 - 0.82 * open + 0.052 * Math.sin(a)),
        z + reach * dz,
        pink,
        1,
        0,
        3,
      );
      for (let i = tip - 4; i < tip - 1; i++) indices.push(i, i + 1, tip);
    }
  }
  const used: number[][] = [];
  for (const [cx, cz, rx, rz, count] of [
    [-435, 714, 4, 2, 72],
    [-444, 701, 2.6, 6, 88],
    [-438, 673, 4, 1.9, 60],
  ]) {
    for (let n = 0; n < count; n++) {
      const angle = tau * random(),
        d = Math.sqrt(random());
      const x = cx + Math.cos(angle) * rx * d,
        z = cz + Math.sin(angle) * rz * d;
      const r = 0.15 + random() * 0.21;
      if (
        used.some(
          ([px, pz, pr]) =>
            (px - x) ** 2 + (pz - z) ** 2 < (0.88 * (r + pr)) ** 2,
        )
      )
        continue;
      used.push([x, z, r]);
      const leaf = new THREE.Color('#397052').lerp(
        new THREE.Color('#91ac65'),
        random(),
      );
      const height = 0.019 + random() ** 4 * 0.16;
      petiole(x, z, height);
      const phase = random() * tau;
      const center = vertex(x, height, z, leaf, 0.68, 0, 0);
      for (let j = 0; j <= 32; j++) {
        const a = phase + (j * tau) / 32;
        const radius = r * (1 + 0.035 * Math.cos(7 * a));
        const y = Math.max(
          0.008,
          height +
            r *
              (0.099 +
                0.07 * Math.sin(4 * a) +
                (0.1 + height) * Math.cos(a + phase)),
        );
        vertex(
          x + radius * 0.66 * Math.cos(a),
          height + 0.26 * (y - height),
          z + radius * 0.66 * Math.sin(a),
          leaf,
          j % 2 ? 0.88 : 0.94,
          0.66 * Math.cos(a),
          0.66 * Math.sin(a),
        );
        const i = vertex(
          x + radius * Math.cos(a),
          y,
          z + radius * Math.sin(a),
          leaf,
          j % 2 ? 0.95 : 1.1,
          Math.cos(a),
          Math.sin(a),
        );
        if (j) {
          indices.push(center, i - 1, i - 3);
          quad(i - 3, i - 1, i, i - 2);
        }
      }
      if (n % 5 === 0) bloom(x + r * 0.82, z + r * 0.6);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(points, 3),
  );
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(veins, 2));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(
    geometry,
    new THREE.MeshStandardMaterial({
      vertexColors: true,
      side: THREE.DoubleSide,
      roughness: 0.68,
    }),
  );
  mesh.name = 'jinghu-lotus';
  // The UV bands distinguish foliage, petals and smooth stems within one
  // draw. Suppress fine venation when it becomes smaller than a pixel.
  mesh.material.onBeforeCompile = (shader) => {
    shader.vertexShader =
      'varying vec2 detailUV;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\ndetailUV=uv;',
      );
    shader.fragmentShader =
      'varying vec2 detailUV;\n' +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        `
        #include <color_fragment>
        float detail = 1. - smoothstep(.035,.14,length(fwidth(detailUV)));
        if (detailUV.y > 1.5) {
          float fibre = cos(detailUV.x*32. + detailUV.y*2.);
          diffuseColor.rgb *= 1. + .064*detail*fibre;
        } else if (detailUV.y > -1.5) {
          float r = length(detailUV);
          float angle = atan(detailUV.y,detailUV.x+1.e-6);
          float primary = pow(max(0.,cos(angle*18.)),18.);
          float fork = pow(max(0.,cos(angle*36.+18.*r)),7.);
          float ribs = .18*primary + .066*fork;
          diffuseColor.rgb *= 1.+detail*(ribs*smoothstep(.03,.18,r)+.38*(1.-smoothstep(.01,.06,r)));
        }
      `,
      );
  };
  mesh.position.y = 1.52;
  mesh.receiveShadow = true;
  mesh.castShadow = true;
  return mesh;
}
