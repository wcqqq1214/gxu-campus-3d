<h1 align="center">Guangxi University Campus Map</h1>

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

An interactive 3D map of Guangxi University's main campus on Daxue East Road. Geographic footprints come from OpenStreetMap, key buildings and landmarks are modeled in Blender from public sources, and the web app runs on Three.js and React.

**[Explore online](https://wcqqq1214.github.io/gxu-campus-3d/)**

![Campus overview and place list](docs/screenshots/readme/overview.jpg)

## Features

- Filter places by category or search in Chinese or English by name, abbreviation, or school. Press Enter to open the first result.
- Follow a 35-stop tour through campus, including No. 3 Teaching Building and Yulin Building. Select a building to switch between an overview, a top view, and views of its facades.
- Switch between Morning, Day, Evening, and Night lighting, Chinese and English UI, map layers, and graphics quality.
- Open **Lighting → Campus views** for 52 [camera positions shared with Blender](blender/CAMPUS_LOOK.md). Download a 1920 × 1080 still from the current viewpoint.
- Share a link to your current view or export a PNG screenshot with OpenStreetMap attribution.
- Click the map, then hold WASD or an arrow key to move while dragging with the left mouse button to look around. Touch gestures and the system’s reduced-motion preference are supported.
- Trees and the base campus load in parallel for the first view. More detailed foliage and buildings load as you approach.

<details>
<summary>See lighting, close-ups, and mobile screenshots</summary>

| Morning | Day |
| --- | --- |
| ![Library in morning light](docs/screenshots/readme/library-morning.jpg) | ![Library in daylight](docs/screenshots/readme/library-day.jpg) |
| Evening | Night |
| ![Library at dusk](docs/screenshots/readme/library-evening.jpg) | ![Library at night](docs/screenshots/readme/library-night.jpg) |
| North side of the library | Road beneath Chongzuo Bridge |
| ![North side and entrance of the library](docs/screenshots/readme/library-north.jpg) | ![Road beneath Chongzuo Bridge](docs/screenshots/readme/chongzuo-bridge.jpg) |
| Teaching Building 3 | Comprehensive Laboratory and Yucai Plaza |
| ![The two wings of Teaching Building 3 and its place details](docs/screenshots/readme/teaching-three.jpg) | ![The south facade and trees at the Comprehensive Laboratory](docs/screenshots/readme/laboratory.jpg) |
| Mobile place details | Mobile tools |
| ![Teaching Building 6 on mobile](docs/screenshots/readme/mobile-detail.jpg) | ![Mobile tools menu](docs/screenshots/readme/mobile-tools.jpg) |

![Basketball courts west of the east athletics field](docs/screenshots/readme/basketball-east.jpg)

</details>

> Screenshots show the local static build from 2026-12-16. The live site may differ. Mobile screenshots use a simulated 390 × 844 viewport.

## Run locally

This project uses Node.js 24 (pinned in [.nvmrc](.nvmrc) and matched in CI; with nvm, run `nvm install && nvm use`). No map API key or backend service is needed:

```sh
git clone --branch dev https://github.com/wcqqq1214/gxu-campus-3d.git
cd gxu-campus-3d
npm ci
npm run dev
```

Open the Local URL printed in your terminal. To generate and preview a static build locally:

```sh
npm run build:pages   # Build static assets into out/
npm run preview       # Serve at http://127.0.0.1:4300/gxu-campus-3d/
```

### Checks and tests

- **Frontend checks**: `npm run check` runs TypeScript type checking, oxlint, and JS/TS unit tests. You can also run `npm run typecheck:fast` for fast type checking with tsrs.
- **Python checks and tests**: Python is pinned to 3.12 in [.python-version](.python-version). After installing dev dependencies, run `npm run lint:python`, `npm run format:python`, and `npm run test:data` (data and contract tests).
- **Browser regressions**: Install Chromium with `npx playwright install chromium`, then run `npm run test:browser` to verify menus, camera controls, and the bilingual interface (supports `-- --only=...` to run individual suites).

Pushes to `dev` trigger CI jobs in parallel by changed paths across frontend, Python, Blender geometry regressions (`npm run test:geometry`), and browser regressions; pushes or PRs to `main` run the full suite, and only pushes to `main` deploy. See [package.json](package.json) and [pages.yml](.github/workflows/pages.yml) for scripts and CI configuration.

## Data and provenance

The model covers the east, west, and north campus areas. It is not based on an on-site survey; some heights, facades, and layouts are estimated from public sources.

- Summary statistics: [public/data/overview.json](public/data/overview.json)
- Public source references: [public/data/sources.json](public/data/sources.json) (supplemental archival URLs in [data/provenance-archive.json](data/provenance-archive.json))
- The full campus Blender source file is not distributed; the website runs without it

Original code, documentation, models, materials, and renders are [MIT-licensed](LICENSE). OpenStreetMap geographic databases and derived databases are licensed under ODbL with attribution to **© OpenStreetMap contributors**. See [third-party notices](licenses/THIRD_PARTY.md) for other assets. Reference photos and videos are not distributed.
