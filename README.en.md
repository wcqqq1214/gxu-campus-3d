<h1 align="center">Guangxi University Campus Map</h1>

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

A 3D map of Guangxi University's main campus on Daxue East Road. Footprints, roads, and waterways come from OpenStreetMap, key landmarks are detailed in Blender from public sources, and the web app is built with Three.js and React.

**[Open live map](https://wcqqq1214.github.io/gxu-campus-3d/)**

![Aerial view of Guangxi University and the campus place list](docs/screenshots/readme/overview.jpg)

## What's inside

- Browse places by category or search in Chinese or English by name, abbreviation, or school. Hit Enter to jump to the first match.
- Take a 35-stop guided tour, or select any building to switch between overview, top-down, and facade views. **Lighting → Campus views** includes 52 [preset viewpoints](data/campus-views.json).
- Switch between Morning, Day, Evening, and Night lighting, toggle map layers, adjust graphics quality, and swap between Chinese and English UI.
- Copy a link to the current camera view, export a PNG screenshot with OpenStreetMap attribution, or download a 1920 × 1080 still from Campus views.
- Click the map to roam with WASD or arrow keys while dragging with the left mouse button to look around. Touch gestures and the system reduced-motion setting are also supported.

## Run locally

This is a static frontend with no backend or map API key required. Requires Node.js 24 (see [.nvmrc](.nvmrc)):

```sh
git clone --branch dev https://github.com/wcqqq1214/gxu-campus-3d.git
cd gxu-campus-3d
npm ci
npm run dev
```

Open the local URL printed in your terminal. To build and preview the static output:

```sh
npm run build:pages   # Build into out/
npm run preview       # Preview at http://127.0.0.1:4300/gxu-campus-3d/
```

### Checks and tests

```sh
npm run check          # TypeScript check, oxlint, and JS/TS unit tests (use npm run typecheck:fast for tsrs)
npm run test:data      # Python data tests (Python 3.12 in .python-version; also lint:python / format:python)
npm run test:browser   # Playwright browser tests (run npx playwright install chromium first)
npm run test:geometry  # Blender geometry tests
```

See [package.json](package.json) and [pages.yml](.github/workflows/pages.yml) for all scripts and CI steps.

## Data and license

The map covers the east, west, and north campus areas. Without an on-site survey, some heights, facades, and grounds are estimated from public sources. The full campus Blender source file is not distributed; the web app runs without it.

- Summary stats: [public/data/overview.json](public/data/overview.json)
- Public sources: [public/data/sources.json](public/data/sources.json) (extra archival links in [data/provenance-archive.json](data/provenance-archive.json))

Original code, docs, models, materials, and renders are under the [MIT License](LICENSE). OpenStreetMap geographic databases and derived data are licensed under ODbL (**© OpenStreetMap contributors**). Other third-party assets are listed in [THIRD_PARTY.md](licenses/THIRD_PARTY.md). Reference photos and videos are not distributed.
