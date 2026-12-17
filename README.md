<h1 align="center">广西大学 校园地图</h1>

<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>

广西大学主校区（大学东路）的 3D 地图。底图来自 OpenStreetMap，主要建筑与地标参考公开资料在 Blender 中细化，网页端用 Three.js 和 React 搭建。

**[在线浏览](https://wcqqq1214.github.io/gxu-campus-3d/)**

![广西大学校园鸟瞰图与地点列表](docs/screenshots/readme/overview.jpg)

## 功能一览

- 按分类浏览地点，或直接搜中英文名、简称和院系，按回车跳到首条结果。
- 35 站自动游览，点选任意建筑可切换全貌、俯视和正背立面视角；「光影 → 校园取景」内置 52 个[预设机位](data/campus-views.json)。
- 切换清晨、白天、黄昏、夜晚四种时段，可开关图层、调节画质并支持中英文界面。
- 复制当前视角链接分享，导出带 OpenStreetMap 署名的 PNG 截图，或在校园取景中保存 1920 × 1080 图片。
- 点选地图后可用 WASD / 方向键漫游、鼠标左键拖动环视，也支持触屏手势和系统的减少动态效果设置。

## 本地运行

纯静态前端，不需要后端服务或地图 API 密钥。环境要求 Node.js 24（见 [.nvmrc](.nvmrc)）：

```sh
git clone --branch dev https://github.com/wcqqq1214/gxu-campus-3d.git
cd gxu-campus-3d
npm ci
npm run dev
```

打开终端输出的地址即可。本地构建并预览静态站点：

```sh
npm run build:pages   # 输出到 out/
npm run preview       # 本地预览 http://127.0.0.1:4300/gxu-campus-3d/
```

### 测试与校验

```sh
npm run check          # TypeScript 类型检查、oxlint 和前端单元测试（快速类型检查可用 npm run typecheck:fast）
npm run test:data      # Python 数据测试（Python 3.12，见 .python-version；格式化与检查见 lint:python / format:python）
npm run test:browser   # Playwright 浏览器回归（首次运行前先执行 npx playwright install chromium）
npm run test:geometry  # Blender 几何回归
```

完整脚本和 CI 配置见 [package.json](package.json) 与 [pages.yml](.github/workflows/pages.yml)。

## 数据与许可

场景覆盖东、西、北三个校园区域。由于未做实地测绘，部分楼高、立面和场地细节依据公开资料估算。完整校园 Blender 源文件不随仓库分发，网页运行不需要它。

- 概览统计：[public/data/overview.json](public/data/overview.json)
- 参考来源：[public/data/sources.json](public/data/sources.json)（补充链接见 [data/provenance-archive.json](data/provenance-archive.json)）

原创代码、文档、模型、材质和渲染图采用 [MIT](LICENSE) 许可。OpenStreetMap 地理数据及其衍生数据遵循 ODbL，署名 **© OpenStreetMap contributors**。其余第三方资源的授权见 [THIRD_PARTY.md](licenses/THIRD_PARTY.md)，参考照片与视频不随仓库分发。
