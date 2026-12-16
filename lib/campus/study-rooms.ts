// Front and back elevations in the same ENU metres as library.py and
// teaching_six.py. The paving and opaque wall faces do not use this map.
export const studyFronts = [
  {
    landmark: 'library',
    origin: [208.003098, -487.953374, 3.57],
    axis: [0.97952279, 0.20133331],
    // Minimum/maximum northing, half width, bottom, top, vertical atlas offset.
    strips: [
      [-40.1, -26.1, 55.8, 0.1, 48.3, 1],
      [26.64, 38.2, 39.4, 0.1, 27.3, 53],
    ],
  },
  {
    landmark: 'teaching-six',
    origin: [263.969865, -135.710212, 2.73],
    axis: [0.97999877, 0.19900357],
    strips: [
      [-34.62, -28.61, 56.2, 0.04, 26.36, 83],
      [28.61, 34.62, 56.2, 0.04, 26.36, 113],
    ],
  },
];

export const studyMaterials = new Set([
  'glass',
  'libraryGlass',
  'libraryNorthGlazing',
  'libraryNorthPane',
  'libraryRibbon',
  'libraryLobbyGlass',
  'sixthGlazing',
]);

// Relative heights and light levels, from the plinth to the upper unlit
// facade. Cycles and Three interpolate between the same pairs with smoothstep.
const {
  origin: [east, north, datum],
  axis: [c, s],
} = studyFronts[0];
// Centre between the two bronze sconces, in east/north/elevation metres.
export const mathSconces = {
  center: [-274.409, -884.879, 4.249],
  offset: 3.6,
  scale: [1.57, 1.68, 0.839],
  radius: 1.47,
  indirect: 0.138,
};

export const entranceProfiles = [
  {
    materials: [
      'libraryLanding',
      'libraryApproach',
      'libraryTread',
      'libraryPavingJoint',
      'libraryPavingKerb',
      'libraryPavingConcrete',
      'libraryForecourtPaving',
    ],
    datum,
    tint: [0.716, 0.834, 0.932],
    stops: [
      [0, 1],
      [12, 1],
    ],
  },
  {
    materials: ['sixthGranite'],
    datum: studyFronts[1].origin[2],
    tint: [1, 0.827, 0.666],
    stops: [
      [0, 0.393],
      [1.21, 0.28],
      [2.66, 0.28],
      [8.46, 0.856],
      [9.06, 0.856],
      [14.86, 0.28],
    ],
  },
  {
    materials: ['libraryAshlar', 'libraryColumn', 'libraryLimestone'],
    datum,
    tint: [0.895, 0.866, 0.79],
    // Narrow uplights aimed at the tapered piers, above the canopy.
    beams: {
      centres: [1.8 - 13.55, 1.8 + 13.55].map((x) => [
        east + c * x + s * 38.77,
        north + s * x - c * 38.77,
        datum + 12.78,
      ]),
      scale: [0.364, 0.364, 0.072],
      strength: 0.481,
    },
    stops: [
      [1.1, 0.285],
      [3.93, 0.241],
      [8.95, 0.409],
      [9.85, 0.409],
      [14.8, 0.214],
      [18, 0.097],
      [26, 0],
    ],
  },
];

const widthM = 128,
  heightM = 144,
  density = 8;
// One tall glazed sheet with 18 vertical and 23 horizontal divisions.
const screenLevels = [0, 2, 5, 8, 11, 14, 17, 20, 23].map(
  (i) => 10.4 + (36.55 * i) / 23,
);
const palette = {
  a: [1, 0.567, 0.287], // reading lamp
  b: [0.856, 0.663, 0.457],
  c: [0.45, 0.738, 1], // cool-white ceiling tubes
  d: [0.838, 0.844, 0.776],
  e: [0.578, 0.347, 0.21], // indirect light
};
const clamp = (q: number) => Math.min(1, Math.max(0, q));
const fraction = (q: number) => q - Math.floor(q);
const tint = (lamp: string) => palette[lamp as keyof typeof palette];

// In each schedule the first row is the lowest floor. A dot is a room at
// rest. The patterns are illustrative and do not track actual occupancy.
export function studyAtlas() {
  const width = widthM * density,
    height = heightM * density;
  const pixels = new Uint8Array(width * height * 4);
  for (let i = 0; i < pixels.length; i += 4) {
    pixels[i] = 5;
    pixels[i + 1] = 9;
    pixels[i + 2] = 14;
    pixels[i + 3] = 255;
  }
  function runs(
    bottom: number,
    top: number,
    left: number,
    right: number,
    pattern: string,
    gain: number,
    offset: number,
    stacks = false,
  ) {
    const w = (right - left) / pattern.length;
    const h = top - bottom;
    const first = Math.floor((offset + bottom) * density);
    const last = Math.ceil((offset + top) * density);
    for (let j = 0; j < pattern.length; j++) {
      const lamp = pattern[j];
      if (lamp === '.') continue;
      const rgb = tint(lamp);
      const start = left + j * w;
      const seed = fraction(
        Math.abs(start * 1.679 + bottom * 3.371 + offset * 0.16),
      );
      const intensity = gain * (0.686 + 0.392 * seed);
      const edge = Math.round((start + widthM / 2) * density);
      const stop = Math.round((start + w + widthM / 2) * density);
      const shade = seed > 0.845 ? 0.64 + 0.26 * seed : 1;
      // Ceiling coves sit behind the actual mullions. Short return walls,
      // lowered shades and shelf ends break the long runs of glass.
      for (let i = edge; i < stop; i++) {
        const x = (i + 0.5) / density - widthM / 2 - start;
        const u = x / w;
        const wall = 0.44 + 0.56 * clamp(Math.min(x, w - x) / 0.366);
        const hotspot = 1 - Math.abs(2 * fraction(u * 2 + seed * 0.26) - 1);
        const fascia = seed > 0.48 && u < 0.25 ? 0.81 : 1;
        const curtain = u > 0.63 ? shade : 1;
        const bay = fraction(x / 1.018);
        const column = 0.9 + 0.1 * clamp(Math.min(bay, 1 - bay) * 12);
        for (let k = first; k < last; k++) {
          const t = (k + 0.5) / density - offset - bottom;
          const v = t / h;
          const drop = h - t;
          const jamb = 0.217 + 0.783 * clamp(Math.min(t, drop) / 0.236);
          const soft = 0.572 + 0.284 * v + 0.153 * hotspot;
          const strip =
            clamp(1.37 - Math.abs(drop - 0.365) * 8.3) *
            clamp((hotspot - 0.21) * 4);
          const head = 0.12 * clamp(1 - Math.abs(drop - 0.56) * 1.29);
          const blind = v > curtain ? 0.42 : 1;
          let shadeBelow = 1;
          if (stacks && v < 0.31 && u > 0.09 && u < 0.89) {
            const top = 0.152 + 0.072 * Math.floor(fraction(u * 4) * 2.7);
            shadeBelow = v < top ? 0.42 + 0.11 * fraction(i * 0.371) : 1;
            if (bay < 0.098) shadeBelow *= 0.65;
          } else if (!stacks && v < 0.167) {
            shadeBelow = 0.69 + 0.22 * clamp(v * 7);
          }
          const strength =
            intensity * wall * blind * fascia * column * jamb * shadeBelow;
          const p = (k * width + i) * 4;
          for (let channel = 0; channel < 3; channel++) {
            const light =
              strength *
              ((soft + head) * rgb[channel] +
                strip * (0.26 + 0.42 * rgb[channel]));
            pixels[p + channel] = Math.round(
              255 * Math.sqrt(clamp(light / 1.4)),
            );
          }
        }
      }
    }
  }
  const [library, six] = studyFronts;
  const [south, north] = library.strips.map((s) => s[5]);
  // The southern reading hall is a single pane behind 18 by 23 real
  // divisions. Tie runs to mullion lines, including the two shorter end rows.
  const levels = screenLevels;
  const screen = [
    '.e..d.',
    '..b.a.',
    'a..b..',
    'e.d.ba',
    '..aa.c',
    'da..e.',
    '.b.aab',
    '..cd..',
  ];
  screen.forEach((row, i) =>
    runs(
      levels[i] + 0.14,
      levels[i + 1] - 0.19,
      -11.9,
      15.5,
      row,
      0.621,
      south,
      true,
    ),
  );
  const west = [
    'a..b',
    '.aa.',
    '..ee',
    '.ad.',
    'c..b',
    'e..a',
    '.db.',
    'ab..',
    '..de',
  ];
  const east = [
    '.b.d',
    '..ce',
    'b..a',
    '.e..',
    'a.d.',
    '..eb',
    '.aa.',
    '.c..',
    'b..b',
  ];
  for (let floor = 0; floor < 9; floor++) {
    const bottom = 10.41 + floor * 4.384;
    const light = [1, 1, 0.79, 0.206, 0.057, 0.039, 0.109, 0.028, 0.057][floor];
    // A decorated bay has nine small panes around one room, not nine rooms.
    runs(
      bottom - 0.28,
      bottom + 2.71,
      -54.11,
      -37.44,
      ['..e.', 'db..', '..ae', '..d.', 'ee..', '.a.e', '..b.', 'ee..', '.b..'][
        floor
      ],
      0.298 * light,
      south,
    );
    runs(
      bottom - 0.28,
      bottom + 2.71,
      37.49,
      55.02,
      ['aed.', '..c.', 'ea..', '.ed.', '..ce', 'b..d', '...a', '..e.', 'ea..'][
        floor
      ],
      0.285 * light,
      south,
    );
    runs(
      bottom - 0.11,
      bottom + 2.43,
      -31.72,
      -11.9,
      west[floor],
      0.815 * light,
      south,
      true,
    );
    runs(
      bottom - 0.11,
      bottom + 2.43,
      15.5,
      35.44,
      east[floor],
      0.785 * light,
      south,
      true,
    );
  }
  for (const elevation of [south, north]) {
    for (const base of [0.66, 5.175]) {
      runs(
        base,
        base + 4.29,
        -38.96,
        38.96,
        base < 1 ? '.a.e.ebab.e..ad.' : '..e..bddb..ae...',
        elevation === south ? 0.424 : 0.55,
        elevation,
        true,
      );
    }
  }
  // North open-book motif. The four opaque sill bands and finely spaced
  // metal grid are part of the building. Keep a dark ledge behind the book.
  for (const [i, [base, end]] of [
    [10.53, 11.69],
    [12.61, 15.62],
    [16.54, 18.59],
    [19.51, 22.44],
  ].entries())
    runs(
      base,
      end,
      -12.95,
      11.85,
      ['...bee..', '.da..be.', 'ee.aa..d', '..b.eaa.'][i],
      0.665,
      north,
      true,
    );
  for (let i = 0; i < 5; i++) {
    const low = 5.78 + 4.53 * i;
    runs(
      low,
      low + 3.39,
      -39.41,
      -16.1,
      ['d...', '.ae.', '..ba', '.c.e', 'a..a'][i],
      0.659,
      north,
      true,
    );
    runs(
      low,
      low + 3.39,
      15.05,
      38.3,
      ['.ab.', 'c..e', 'ba..', '.d..', '..ae'][i],
      0.661,
      north,
      true,
    );
  }
  // Nine classroom bays, each containing three casements. All panes of a
  // single classroom keep one colour temperature, including the fanlights.
  for (const [side, strip] of six.strips.entries()) {
    const offset = strip[5];
    const classes = side
      ? ['.db..e.a.', 'c.aa...eb', '..e.ab..c', 'ba..d.e..']
      : ['.a..be.d.', 'dc.a..b..', '..bb.d.e.', 'ea..abc.e'];
    for (let i = 0; i < 4; i++) {
      const low = 9.48 + i * 3.65;
      runs(low - 0.18, low + 2.66, -38.475, 38.475, classes[i], 0.903, offset);
    }
    for (const sign of [-1, 1]) {
      const right = sign > 0;
      const x = right ? 7.236 : -54.454;
      runs(
        0.656,
        7.425,
        x,
        x + 47.218,
        right ? 'b..a..ea.' : '.da..e..c',
        0.663,
        offset,
      );
      for (let i = 0; i < 5; i++) {
        const low = 8.32 + i * 3.46;
        const start = right ? 38.7 : -47.9;
        runs(
          low,
          low + 3.16,
          start,
          start + 9.2,
          (right
            ? ['.b', '.e', 'b.', '.a', '..']
            : ['d.', '..', 'ae', '..', 'c.'])[i],
          0.707,
          offset,
        );
        runs(
          low,
          low + 3.2,
          right ? 48 : -56.17,
          right ? 56.17 : -48,
          (right
            ? ['c.', '.b', 'ee', '..', '.d']
            : ['..', 'ab', 'e.', 'b.', '.a'])[i],
          0.661,
          offset,
        );
      }
    }
    runs(0.475, 4.685, -7.23, 7.23, 'ebe', 0.675, offset);
    runs(5.32, 8.81, -7.23, 7.23, 'bad', 0.676, offset);
  }
  return {
    width,
    height,
    pixels,
    fronts: studyFronts,
    metres: [widthM, heightM],
  };
}

// Multipliers for the existing diffuse glass, stored at four texels / m.
// Fritted spandrels and the tops of shelves sit at the floor lines, while
// adjacent sashes have slightly different films. The sky stays live.
export function studyShades() {
  const rate = 4,
    width = widthM * rate,
    height = heightM * rate;
  const pixels = new Uint8Array(width * height * 4);
  pixels.fill(102);
  for (let i = 3; i < pixels.length; i += 4) pixels[i] = 255;
  function row(
    offset: number,
    l: number,
    r: number,
    bottom: number,
    top: number,
    count: number,
    colour: number[],
    ribbon = false,
  ) {
    const left = Math.round((widthM / 2 + l) * rate),
      right = Math.round((widthM / 2 + r) * rate);
    const low = Math.round((offset + bottom) * rate),
      high = Math.round((offset + top) * rate);
    for (let i = left; i < right; i++) {
      const sash = ((i + 0.5 - left) * count) / (right - left);
      const cell = Math.floor(sash);
      const seed = fraction(
        0.27 +
          cell * 0.7293 +
          Math.floor(cell / 3) * 0.372 +
          bottom * 0.174 +
          offset * 0.361,
      );
      const cloth = fraction(
        0.112 + Math.floor(cell / 2) * 0.603 + bottom * 0.441,
      );
      const blind = cloth > 0.74 ? 0.16 + 0.336 * seed : 0;
      const book = fraction(i * 0.483 + cell * 0.71 + bottom);
      const glass = 0.834 + 0.342 * seed;
      const edge =
        0.86 + 0.14 * clamp(11 * Math.min(fraction(sash), 1 - fraction(sash)));
      for (let j = low; j < high; j++) {
        const y = (j + 0.5 - low) / rate;
        const v = (y * rate) / (high - low);
        const apron = !ribbon && y < 0.46;
        const shadow =
          (0.68 + 0.32 * clamp((1 - v) * 9)) * (0.74 + 0.26 * clamp(0.24 + y));
        const behind =
          y > 0.48 && y < 0.76 + book * 0.46 && seed > 0.362 && !ribbon
            ? 0.72 + 0.24 * book
            : 1;
        const frame = apron ? 0.48 : shadow * behind;
        const fabric = v > 1 - blind && !apron;
        const start = (j * width + i) * 4;
        for (let c = 0; c < 3; c++) {
          const shade = fabric ? [2.248, 1.954, 1.556][c] : glass * colour[c];
          pixels[start + c] = Math.min(
            255,
            Math.round(102 * frame * edge * shade),
          );
        }
      }
    }
  }
  const [south, north] = studyFronts[0].strips.map((s) => s[5]);
  for (let i = 0; i < screenLevels.length - 1; i++)
    row(
      south,
      -11.9,
      15.5,
      screenLevels[i],
      screenLevels[i + 1],
      18,
      [1.27, 1.679, 1.293],
    );
  for (const [a, b] of [
    [10.5, 11.69],
    [12.61, 15.62],
    [16.54, 18.59],
    [19.51, 22.44],
  ])
    row(north, -12.95, 11.85, a, b, 20, [1.018, 1.479, 1.081], true);
  for (let i = 0; i < 9; i++) {
    const base = 10.41 + 4.384 * i;
    for (const [l, r] of [
      [-31.72, -11.9],
      [15.5, 35.44],
    ])
      row(south, l, r, base - 0.12, base + 2.43, 14, [1.34, 1.732, 1.48], true);
  }
  for (const strip of studyFronts[1].strips) {
    for (let i = 0; i < 4; i++) {
      const base = 9.48 + i * 3.65;
      row(
        strip[5],
        -38.475,
        38.475,
        base,
        base + 2.48,
        27,
        [1.334, 1.365, 1.32],
        true,
      );
    }
  }
  return { width, height, pixels };
}
