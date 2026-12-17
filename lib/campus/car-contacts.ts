import {
  Box2,
  DataTexture,
  RedFormat,
  LinearFilter,
  LinearMipmapLinearFilter,
  Vector2,
  Mesh,
  MeshStandardMaterial,
  BufferAttribute,
  type BufferGeometry,
  type Object3D,
} from 'three';

type Footprint = [number, number, number][];
const receivers: Readonly<Record<string, string>> = {
  'college/five-cars': 'college/five-shoulder',
  'college/shuttle-cars': 'college/shuttle-lawn',
  'college/training-cars': 'college/training-square',
  'college/sports-cars': 'college/sports-walk',
  'college/gym-cars': 'college/gym-west',
  'college/gym-south-cars': 'college/gym-plaza',
  'college/animal-cars': 'college/animal-walk',
  'college/student-cars': 'college/student-bays',
  'college/agriculture-cars': 'college/agriculture-walk',
  'college/clinic-cars': 'college/clinic-walk',
  'college/life-cars': 'college/life-walk',
  'college/yulin-cars': 'college/yulin-pavers',
  'college/arts-cars': 'college/arts-plaza',
  'college/electric-cars': 'college/electric-plaza',
  'college/lab-cars': 'college/lab-square',
  'college/food-cars': 'college/food-court',
  'college/one-cars': 'college/one-walk',
  'college/three-cars': 'college/three-walk',
  'college/ten-cars': 'college/ten-paving',
  'college/library-cars': 'college/library-bays',
  'college/math-cars': 'college/math-pavers',
  'college/computing-cars': 'college/computing-pavers',
  'huicui/news-cars': 'huicui/passage',
};

// A separate red channel preserves the stone UVs and bicycle contact marks.
// White is unobstructed sky. Direct sunlight and cast shadows stay independent.
const density = 20;
function mask(area: Box2) {
  const width = Math.ceil((area.max.x - area.min.x) * density) + 1;
  const height = Math.ceil((area.max.y - area.min.y) * density) + 1;
  const pixels = new Uint8Array(width * height).fill(255);
  const texture = new DataTexture(pixels, width, height, RedFormat);
  texture.name = 'campusCarContact';
  texture.channel = 1;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  function uv(g: BufferGeometry) {
    const p = g.getAttribute('position'),
      data = new Float32Array(p.count * 2);
    for (let i = 0; i < p.count; i++) {
      data[2 * i] = ((p.getX(i) - area.min.x) * density) / width;
      data[2 * i + 1] = ((p.getZ(i) - area.min.y) * density) / height;
    }
    g.setAttribute('uv1', new BufferAttribute(data, 2));
  }
  function draw(rows: Footprint[]) {
    pixels.fill(255);
    for (const [a, b, , d] of rows) {
      const dx = b[0] - a[0],
        dz = a[1] - b[1];
      const wheelbase = Math.hypot(dx, dz),
        u = dx / wheelbase,
        v = dz / wheelbase;
      const track = Math.hypot(b[0] - d[0], b[1] - d[1]);
      const cx = ((a[0] + d[0]) * 0.5 - area.min.x) * density;
      const cz = (-(a[1] + d[1]) * 0.5 - area.min.y) * density;
      const r = 3.25 * density;
      for (
        let j = Math.max(0, Math.floor(cz - r));
        j < Math.min(height, cz + r);
        j++
      ) {
        for (
          let i = Math.max(0, Math.floor(cx - r));
          i < Math.min(width, cx + r);
          i++
        ) {
          const x = (i + 0.5 - cx) / density,
            z = (j + 0.5 - cz) / density;
          const along = Math.abs(u * x + v * z),
            across = Math.abs(v * x - u * z);
          const rim =
            Math.hypot(Math.max(0, along - 1.87), Math.max(0, across - 0.57)) -
            0.32;
          const tire =
            ((along - wheelbase / 2) / 0.27) ** 2 +
            ((across - track / 2) / 0.19) ** 2;
          const cover =
            0.84 * (1 - smooth(-0.38, 0.43, rim)) +
            0.12 * (1 - smooth(0, 0.76, rim));
          const value = (1 - cover) * (1 - 0.94 * Math.max(0, 1 - tire) ** 2);
          const k = j * width + i;
          pixels[k] = Math.min(pixels[k], Math.round(255 * value));
        }
      }
    }
    texture.needsUpdate = true;
  }
  return { texture, draw, uv };
}
function smooth(a: number, b: number, x: number) {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
}

export function createCarContacts() {
  // The Materials forecourt straddles the base roads and two building
  // levels of detail. Keep the same texel grid across all three surfaces,
  // even if a detail arrives before the vehicle model.
  let grid: ReturnType<typeof mask> | undefined;
  let sharedCars: Footprint[] = [];
  let roads = true;
  const point = new Vector2();
  function refresh() {
    grid?.draw(roads ? sharedCars : []);
  }
  return {
    setVisible(on: boolean) {
      if (roads !== on) {
        roads = on;
        refresh();
      }
    },
    attach(root: Object3D, key: string) {
      const pads = new Map<string, Footprint[]>();
      if (key === 'base') {
        const area = new Box2();
        root.traverse((o) => {
          if (!(o instanceof Mesh) || !grass(o.material.name)) return;
          const p = o.geometry.getAttribute('position');
          for (let i = 0; i < p.count; i++)
            area.expandByPoint(point.set(p.getX(i), p.getZ(i)));
        });
        if (!area.isEmpty()) {
          grid = mask(area.expandByScalar(1));
          refresh();
        }
      } else if (key === 'campus-fitments') {
        root.traverse((o) => {
          const { GXU_CarSeats: raw, GXU_Fitment: id } = o.userData;
          if (!raw) return;
          const rows: Footprint[] = JSON.parse(raw);
          if (id === 'college/materials-cars') {
            sharedCars = rows;
            refresh();
          } else if (receivers[id]) pads.set(receivers[id], rows);
        });
      }
      return (mesh: Mesh) => {
        const mat = mesh.material;
        if (
          !(mat instanceof MeshStandardMaterial) ||
          (mat.aoMap && mat.aoMap !== grid?.texture) ||
          mesh.geometry.hasAttribute('uv1')
        )
          return;
        const rows = pads.get(mesh.userData.GXU_Fitment);
        if (rows) {
          const area = new Box2();
          for (const feet of rows)
            for (const [x, n] of feet) area.expandByPoint(point.set(x, -n));
          const surface = mask(area.expandByScalar(2.1));
          surface.draw(rows);
          surface.uv(mesh.geometry);
          const pad = mesh.userData.GXU_Parking ? mat : mat.clone();
          pad.aoMap = surface.texture;
          mesh.material = pad;
        } else if (grid && key !== 'campus-fitments' && grass(mat.name)) {
          grid.uv(mesh.geometry);
          mat.aoMap = grid.texture;
        }
      };
    },
  };
}
function grass(name: string) {
  return name === 'materialsGrassPaver' || name === 'entryGrassPaver';
}
