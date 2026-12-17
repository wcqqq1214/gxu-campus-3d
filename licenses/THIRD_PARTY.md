# 第三方来源与许可

| 内容 | 许可与署名 |
| --- | --- |
| OpenStreetMap 原始与衍生地理数据库（含 `public/data/geography.geojson`、`data/snapshots/`、建筑轮廓、道路与水体） | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)，© OpenStreetMap contributors（见 [OSM 版权说明](https://www.openstreetmap.org/copyright)） |
| 校外远景轮廓（[处理后的数据库](../public/data/perimeter-massing.json)，投影、抽稀、筛选、三角剖分） | [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) Buildings 2026-11-18.0，[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。© OpenStreetMap contributors 及 Qian Shi et al. (2023) [A First High-quality Vector Data of Buildings in East Asian Countries Based on a Comprehensive Large-scale Mapping Framework](https://doi.org/10.5281/zenodo.8174931)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。缺失的高度以示意体量呈现。 |
| Mapzen Terrain Tiles 高程数据 | [数据产品说明](https://registry.opendata.aws/terrain-tiles/)及[底层来源署名](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)。SRTM 底层数据属 NASA/USGS 公共领域，瓦片中可能混有其他全球高程源，此处沿用产品方汇总署名。 |
| Three.js | MIT，© three.js authors（见 npm 包随附许可） |
| Draco 解码器（`public/draco`） | Apache 2.0，© The Draco Authors（条款见 [DRACO-LICENSE.txt](DRACO-LICENSE.txt)） |
| React、Vite、shadcn / Base UI、Lucide、three-mesh-bvh 等前端依赖 | 适用各自 npm 包内的 LICENSE 及 `package-lock.json` 版本声明 |
| Ma Shan Zheng 字体（`blender/fonts/MaShanZheng-Regular.ttf`） | SIL OFL 1.1（[OFL.txt](../blender/fonts/OFL.txt)）。用于生成南门立体校名字形，近似还原原校名书法。 |
| 门牌与标识字体子集（`blender/fonts/GXUGateSerif.otf`、`GXUDiningSans.ttf`、`GXUFlavorSign.ttf`、`GXUArtsSign.ttf`、`GXUShawSign.ttf`、`GXUOfficeSouthSign.ttf`、`GXUHospitalSign.ttf`、`GXUCollegeSigns.ttf`、`GXUEngineeringSans.ttf`、`GXUPlazaText.ttf`） | SIL OFL 1.1（条款分别见 `blender/fonts/` 下对应 `*-OFL.txt`）。按校门、食堂、学院、办公楼、校医院与广场铭牌字符裁剪的 Noto Sans SC / Noto Serif SC 子集。 |
| Noto Serif SC 子集（`app/fonts/gxu-serif.woff2`） | SIL OFL 1.1，© 2017–2024 Adobe (http://www.adobe.com/)（[NOTO-SERIF-OFL.txt](NOTO-SERIF-OFL.txt)）。按界面标题字符裁剪的子集。 |
| 校方照片、视频与 PDF 资料 | 版权归校方或原作者所有；仅作外观参考并保留链接，不随网页纹理或模型分发。 |

本项目原创的代码、文档、模型、自制材质（含独创建筑细部、植被几何与纹理）及渲染图采用 [MIT](../LICENSE) 许可，不改变上述第三方资源与依赖的原有授权（使用 OSM 衍生数据时仍须遵守 ODbL 的署名及“相同方式共享”条款）。此前按 CC BY 4.0 发布的原创资源，其既有授权依然有效。
