# 广西大学三维校园取景

## 浏览同一个机位

在网页「光影 → 校园取景」中选择地点，或在页面地址末尾加 `#shot=chongwen`。左右按钮按机位顺序切换。每个机位带有推荐时段，也可以手动改光。进入取景会暂时隐藏地名，退出时恢复之前的地名设置。校园白色边界线始终跟随「图层」里的开关。

自动游览共 35 站，前 27 站沿用原有顺序，随后依次到达第三教学楼、育林楼、土木建筑工程学院、萃苑餐厅、校医院、农林动教学科研实验中心、东校园体育馆和第十六教学楼。

「分享 → 下载图片」在取景中导出正对目标的 1920 × 1080 画面，保留数据署名。不同大小的面板和手机屏幕会裁去部分边缘，导出使用完整画幅。

自动画质在静止取景时启用近景树木和投影，开始移动后回到常规预算。用桌面端自由漫游时，自动档会在镜头靠近目标并停稳约 0.85 秒后补回树冠和投影，不扩大建筑加载范围。小幅微调保留细节，飞行、环绕、拉远或帧率持续偏低会结束近景增强。手机小屏幕只在定点取景时提升自动画质。手动选择「流畅」或使用省流量模式时，自动取景不会强行增加资源开销。自动档在可见的近水区域停稳约 0.48 秒后刷新一次倒影，拖动、飞行和环绕时只保留波纹与沿岸明暗。精细档在移动时也会实时更新倒影，并开启环境光遮蔽和夜景泛光。Blender 的水面使用同向的两层噪声模拟风纹和细浪，倒影由 Cycles 追踪场景得到。停稳调度和屏幕范围裁剪只适用于网页。

| 想看什么 | 在地址末尾使用 |
| --- | --- |
| 全校和南门中轴 | `#shot=campus`、`#shot=south`、`#shot=axis` |
| 西校园校道、停车和体育设施 | `#shot=chongwen`、`#shot=island`、`#shot=west-sport` |
| 东苑宿舍、校医院和田径场 | `#shot=east-room`、`#shot=clinic-side`、`#shot=pitch` |
| 农林动中心和试验田 | `#shot=agriculture`、`#shot=lecture`、`#shot=plots` |
| 北校园教学楼和运动场 | `#shot=north`、`#shot=sixteen`、`#shot=north-sport` |
| 清晨、黄昏和夜间 | `#shot=morning`、`#shot=dusk`、`#shot=lamps`、`#shot=agriculture-night` |

网页和 Blender 从 [campus-views.json](../data/campus-views.json) 读取相机位置、目标和时段。每行六个坐标依次为观察点和目标点的东、高、南，单位为米。Blender 中对应东、北、高。两端均使用 41° 垂直视场角。

网页的四时段缩略图按机位载入。未选机位时以综合实验大楼为例。改动模型、光照或相机后，在本地运行 `npm run dev`，从开发服务器打开 [scripts/lighting-previews.html](../scripts/lighting-previews.html)。点击「开始渲染」并保持页面可见，完成后下载并核对图片，将压缩包内的 WebP 文件解压到 `public/images/views/`。每个角度生成一张 2 × 2 图组，两组日夜同角度镜头各共用一张。下次构建前运行 `npm run check` 核对覆盖范围。

局部调整时可在出图页面的地址末尾加 `?views=west,campus`，只重绘西门和全校鸟瞰两个角度。先确认改动区域还会出现在哪些镜头里。

在本地 `blender/gxu-campus.blend` 的「校园取景 · 16∶9」集合中选一台相机，用 Ctrl + 数字键盘 0 将其设为活动相机。将「场景属性 → 自定义属性 → GXU_时段」设为该相机的 `GXU_推荐时段`。0 为清晨，1 为白天，2 为黄昏，3 为夜晚。用 Cycles 查看渲染结果。相机切换本身不会改动时段。

## 依据与取舍

- 综合实验大楼南侧台阶的两边可从[校方轴线照片](https://www.gxu.edu.cn/info/1021/18800.htm)、[2023 年航拍约 58 秒](https://www.bilibili.com/video/BV18T411X7PP/?t=58)和[低机位约 90 秒](https://www.bilibili.com/video/BV18T411X7PP/?t=90)看到树冠。育才广场东侧树 `yucai-plaza-garden-tree-01` 保留原树位。按楼层与台阶比例估计地上高约 13.4 米，冠幅东西约 20.6 米、南北约 17.85 米。尺寸均为模型估值。广场的 25 株树共用网格，各自有独立变换。

校内轮廓、道路和分区沿用本项目的西大数据。视频用于参考模型精细度、日间空气感、树影、玻璃反光与夜间亮度。校内细节结合校方资料和现有照片核对，照片不进入网页贴图。

- 南门进校两侧保留连续的浅色铺地。门外花坛、门侧原有草坪和门内人行道分别核对，避免把不同路段的绿化搬到入口。[学校迎新报道](https://news.gxu.edu.cn/info/1002/44136.htm)只作为门头与入口朝向参考。进门铺地按现场反馈和原有走道校正，`blender/test_south_gate_walks.py` 同时检查解码后的铺面和树池位置。
- 数学学院对照[学院迎新记录](https://mi.gxu.edu.cn/info/1004/6128.htm)和既有门面照片，调整石材包边、院名字形、铜色门扇及开启的东侧门洞。开角、内厅和灯位按现场可见范围估算。
- 六教对照[华蓝设计实景](https://www.gxhl.com/work/jianzhugongcheng/337.html)和[校园资料](../data/sources.json)中的入口照片，补南北走廊栏板百叶、檐下灯槽、门扇和架空层细节。[2017 年校方原图](https://www.gxu.edu.cn/__local/4/CC/80/EE6DC951359587A3A6B1239E58C_55B5AE93_17D753E.jpg)中，南门主梯靠右柱可辨七道前缘（原图 7794 × 5103，右端约在 x 5770–5886、y 3116–3188）。以广场中心砖面为起点，按照片透视估算每级约 15 厘米、踏面约 35 厘米，总高差约 1.05 米。连通门厅统一地坪，北、西、东入口按地面高差分别估计五、五、七级。西南角另有独立小阶。梁底高度按现有结构定位。雪景片约 10.7 秒的明暗用于组织相邻教室的窗光，屋顶不加片中文字。
- 图书馆以[外观记录](../data/library-exterior-evidence.json)、[设计方照片](https://gxhl.com/work/zhcs/472.html)和[航拍 00:59](https://www.bilibili.com/video/BV1hNpuznEqH/?t=59)为准。南侧双塔洗墙光、中央玻璃的分组窗光参照雪景片约 8.9 秒。[北面航拍 02:01–02:03](https://www.bilibili.com/video/BV15V4y1u7Eo/?t=121)可见两翼近楼处绿地和从台阶延伸至道路的连续铺地。按台阶边线和前排柱脚估计花坛端点，西侧靠台阶处留出低草坪。北台阶前接连续浅铺面，撤下门前红砖步道、路中灯杆、自行车位和棚架。航拍右侧能看到汽车，西翼侧面的车位数量和停放位置为估算。
- 东西侧按[院口街景和材料分区](../data/library-site-paving.json)分别接回原标高。西南保留弯道和三角草岛，东端补拉毛混凝土、灰色石板、石砌折墙和排水沟。东院的十五级台阶、井盖和地面标线沿用原定位。挡墙在视野外的收头、树高和局部弧度为估算。
- 南路按[博萃桥纵断面](../data/library-south-road-profile.json)及现有桥口、路缘逐段取高。西段紫灰砖带盲道，经过石质坡口过渡到东段红砖，过街线斜接馆前绿地。两侧共布置 31 个树池和 4 盏路缘灯。参考[学校绿化养护记录](https://ghjjc.gxu.edu.cn/info/1046/3037.htm)在挡墙上方种植紫花藤蔓。树距、灯位和花带范围按照片估算。修改坡口时联查 [library_bocui.py](library_bocui.py) 与 [library_avenue.py](library_avenue.py)，尤其注意桥南侧原地形切口的覆土。
- 漓江书院位于北楼东翼负一层。参照[出版集团门店实拍](https://gxcbcmjt.com/sxbg/zmsd/zmsdljsy/content_4911)和[入店记录](https://www.thepaper.cn/newsDetail_forward_5107509)，还原阶梯坐席、曲线灯带、转角门窗和雨棚文字。下沉深度、级数、门牌、书架和室内照明为示意。两端都用 [library_excavation.py](library_excavation.py) 的院口边线，Blender 处理原始地形，网页在地形分块后处理实际解码出的三角面。
- [时光之门](https://fls.gxu.edu.cn/info/1205/4151.htm)沿用学校的名称。参考[校方近照](https://cjxy.gxu.edu.cn/info/1041/1477.htm)、[全貌](https://www.sohu.com/a/718274615_121123989)、[基金会图册第 10 页](https://jjh.gxu.edu.cn/__local/A/1C/2D/C94DA67648AB9698A6BE04E1718_D3801DBD_2512297.pdf#page=10)和[图书馆北侧航拍 01:01](https://www.bilibili.com/video/BV1hNpuznEqH/?t=61)。金属外壳从草坪顶面到最高点按基金会记载的约 12.8 米校准。三足与拱面来自可编辑源文件的原始网格，铭牌压缩为题名、设计者、三足寓意和日期。南侧的花池、石带及汀步对照实景。北侧铺装、树种、灯具和夜间颜色按场地估算。雪景片只用来判断明暗和反光，常规四个时段保持原季节。
- 校医院西入口和北侧门廊参考 2019 年 3 月与 2016 年 5 月的街景，按可见的分段台阶和坡道建模。南侧车棚对照航拍，树池、停车数、灯位与背街通道按比例估算。
- [绿化养护资料](https://ghjjc.gxu.edu.cn/info/1046/3421.htm)与校道照片用于判断树干刷白、绿篱和树荫的位置关系。绿植密度、灯位和停车数量按场地可用空间布置。
- [校园实景](https://news.gxu.edu.cn/info/1002/44228.htm)与[项目来源记录](../data/building-sources.json)用于校准农林动中心的弧形报告厅、两侧楼梯和屋顶。幕墙分格、屋面设备和遮挡面保留估算。
- 西门两侧铺装参考[鲁班路街景](https://mapsv1.bdimg.com/?qt=pr3d&fovy=67&quality=90&panoid=09007200011605171547323869X&heading=116&pitch=1&width=1000&height=720)及现有门楼模型。铺地和棚脚按道路模型的高差配合，分缝、坡度及局部尺寸为估算。改动鲁班路后需重新核对 [west_gate_apron.py](west_gate_apron.py) 的路缘剖面，重建西门的两档模型和场地构件。
- 林学院南廊参考[林学院横幅](https://lxy.gxu.edu.cn/img/h2.jpg)、[学院活动照](https://lxy.gxu.edu.cn/info/1019/3412.htm)和[西南街景](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200011605171810591818P&heading=26&pitch=9&fovy=72&width=960&height=640&quality=95)。院石、竹丛和折叠门在东侧，树荫下的红砖停车带在西侧。遮挡的横批没有补字。
- 动科院按[校友会合影](https://dky.gxu.edu.cn/info/1240/4410.htm)和[2025 年正面照片](https://bwc.gxu.edu.cn/info/1012/9149.htm)覆盖原来的单行金字，改用深色中英双行门楣。入口东侧以[校方远景](https://www.gxu.edu.cn/en/info/1152/1716.htm)、[纪念台正面](https://dky.gxu.edu.cn/info/1240/3672.htm)和[侧面](https://dky.gxu.edu.cn/info/1240/3795.htm)为据。王丕建先生胸像是静态雕塑的简化造型，台座侧面只表现刻文的行距。
- 农学院参照[学院横幅](https://nxy.gxu.edu.cn/images/01-28h.jpg)和[学校活动照](https://www.gxu.edu.cn/info/1004/40379.htm)设置柱牌、红心小景、球灯与院石。柱牌文字结合[现代青年农场主学院](https://nkjdb.gxu.edu.cn/info/1240/2148.htm)、[甘蔗与制糖产业学院](https://sklcusa.gxu.edu.cn/info/1147/2522.htm)和[蔗糖产业省部共建协同创新中心](https://jwc.gxu.edu.cn/info/1517/3572.htm)核对。南侧两片停车场按 [Esri 影像](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=12054799.96849496%2C2613112.5755177527%2C12055044.122853775%2C2613300.2992288386&bboxSR=3857&imageSR=3857&size=697%2C536&format=jpg&f=image)估计范围，原有四处树干穿过铺面的位置留出土坑。车列、树木、饰面和坡度均为推定。两块院石的各字背面、三处台阶的远近模型、纪念台、轮胎和树池由[场地检查](../scripts/verify-landmark-grounds.mjs)复核。
- 生科院南门对照[学院官网大图](https://lst.gxu.edu.cn/images/college.jpg)和[校方学院风采](https://www.gxu.edu.cn/__local/4/37/E2/53CA57A94C16D563D15CF1F1BA0_8C3F5E36_900F1.jpg)。九字院名和“源”字石均用几何字形。两侧花池沿十级台阶倾斜，西坡和横路分别衔接原场地，十二棵示意树调到草坪外缘及侧路旁。道路走向和东侧车列结合 [Esri 影像](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=12054550.388483724%2C2613205.8945510974%2C12054804.309016893%2C2613389.278847012&bboxSR=3857&imageSR=3857&size=796%2C575&format=jpg&f=image)，拍摄年代可能不同。位置、尺寸和停车数为估算，未辨清的小铭文留空。
- [西综合体育馆南侧](https://www.gxu.edu.cn/info/1294/28211.htm)参照校方航拍 7 至 13 秒、[体育学院场馆图集](https://tyxy.gxu.edu.cn/info/1166/2372.htm)和通和路的[正面街景](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051258555339B&heading=0&pitch=0&fovy=84&width=1000&height=650&quality=95)。[gym_approach.py](gym_approach.py) 统一近远景的路缘与坡度，[gym_south.py](gym_south.py) 布置四段三级短梯、三个独立树池、两端绿篱和灰色石铺广场，再接原有 28 级主阶。对街红砖步道内侧保留一排树，汇学堂前的草地中央留空。树池侧壁、踏步立面与路缘的饰面沿水平方向外移 18 毫米，避免与底模重合。[地面检查](../scripts/verify-landmark-grounds.mjs)会分别在两档压缩模型上检查 23 处侧向间距。三棵阶间树的冠幅见 [stadium-crown-widths.json](../data/stadium-crown-widths.json)，西侧一棵沿用原树位，根部随树池土面取高。西廊十个树池沿用 [west_gym_apron.json](west_gym_apron.json) 的位置。树形、铺装尺度、台阶标高和临停位置按影像估算。草色采用同一块草地的轮廓，网页与 Cycles 的噪声纹理不同。
- [体育学院斜门](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051258485349B&heading=295&pitch=3&fovy=34&width=960&height=640&quality=95)和[训练馆东侧](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051258317299B&heading=220&pitch=0&fovy=63&width=960&height=640&quality=95)是两栋独立建筑。[sports_front.py](sports_front.py) 以门槛、斜墙和现有路面为基准，保留两段草带，按街景估算棕榈、植栽、车位、灯位与接坡。院名在两档模型中都保留。两处门廊夜色的范围由 `LOCAL_WASH` 和 [night.ts](../lib/campus/night.ts) 对应，属场景布光。
- 北校园十六教（原行健四教）的白底小门牌、灰色门楣、蓝帘窗栅和右侧双风扇外机，按[校方后勤换牌记录](https://ghjjc.gxu.edu.cn/info/1011/3371.htm)与 [北校园布局](../data/north-campus-layout.json)校正。门牌宽度约为开间的五分之一。门洞深处的侧门、公告栏、灯位和铁门开启程度为估计。
- 庭院南排另按[行健旧照](https://www.sohu.com/a/243780091_527160)补了外露楼梯的梯板、扶手与转角平台、门廊和蓝色墙裙。现用楼号未核实。门前铺装接上人行道，两个门洞的明暗按各自朝向和距出口的距离写进顶点色。北场按自身的跑道线形和标高建模。
- 土木学院东南檐面的同一组院名字形同时保留在基础和近景模型，便于手机近看。基础模型不额外加载高精度建筑分区。
- 汇学堂东门对照[校园实拍约 13 秒](https://www.douyin.com/video/7706475843001830707)和现有门洞轴线细化。门厅高窗共用暖光，匾额题字单独受光。两段踏步保留中间平台，门槛、仿铜五金、灯具、石材分缝和花境按比例估算。改动门洞、踏步或灰空间深度后应复核 [huixue_portal.py](huixue_portal.py) 与 [踏面校验](../scripts/verify-landmark-grounds.mjs)。
- 汇学堂门前的车道沿用校道底图中的沥青路面和嵌入式黄色虚线，两端接续原路。[路缘石与排水箅](lawn_street.py)按车道边线定位。[路面校验](../scripts/verify-rongjiang.mjs)检查两侧车道和十二段虚线。按现场反馈，东侧[大草坪](https://www.openstreetmap.org/way/822812174)的向阳处调为浅绿，靠树荫的 6.2 米范围渐变回原草色。
- [君武学堂](https://ghjjc.gxu.edu.cn/info/1011/3355.htm)处在一教和机械工程学院之间。依[北廊](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051329286499B&heading=220&pitch=22&fovy=83&width=960&height=640&quality=96)和[东面](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051307196779B&heading=250&pitch=8&fovy=77&width=960&height=640&quality=95)两处旧街景采用西三层、东两层，楼层间距约 3.55 米。北廊白栏在砖柱内侧收口，东门开在面朝路口的短墙，檐口按两个坡屋面相交推算。柱间距、门窗分格、改造后的细部均为估计，台阶和停车用现有道路查高。
- 机械工程学院的楼层轮廓沿用原模型的西高东低关系。依据[学校图库](https://www.gxu.edu.cn/__local/B/F4/BF/7DEA41088CF40D537913BCADFB0_D1A0F160_AEBD9.jpg)、[南门](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051015271949B&heading=34&pitch=13&fovy=75&width=960&height=640&quality=96)和[西门](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051016408639B&heading=103&pitch=13&fovy=75&width=960&height=640&quality=96)街景，南檐上的中英文方体字和楼上的竖排金字分开建模。横牌用[本地字体子集](fonts/GXUEngineeringSans-OFL.txt)，四组南门共用夜间暖光。西侧折扇退至门边，低花池沿弧形墙角接到南面。锚点来自现有台阶、路缘和照片，廊内门扇、东翼设备和停车数量取近似值。
- 工程实践与训练中心以[西北廊架](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051015238849B&heading=115&pitch=0&fovy=77&width=960&height=640&quality=95)和[北门](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051015324569B&heading=126&pitch=8&fovy=77&width=960&height=640&quality=95)为参考，保留南侧低后门及背窗的 0.07 米场景标高，北侧车间入口按道路和前场抬至 1.42 米。两处都是模型估值。
- [育才路草带](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051015148129B&heading=72&pitch=8&fovy=77&width=960&height=640&quality=95)上的接驳车尾部面向人行道，前轮朝支路。三种配色和车辆数量参考 2019 年影像，站牌细节简化。Blender 链接网页近景网格。网页将三类车分别实例化，远处用简化模型，停车位置和车轮落点随实际地面倾斜。
- 一教按[西端及东南侧街景记录](../data/building-sources.json)的 `teachingOneWest`、`teachingOneSouth` 核对。西端门洞、石脚和两级踏步，南侧浅粉外廊与树下停车地按原有楼层、开间及路缘建模。门内可见深度、背面窗台、花池与廊灯为估算。编辑门洞时同时检查 [teaching_classrooms.py](teaching_classrooms.py) 里的墙脚和 [first_court.py](first_court.py) 的门槛。
- 行道棕榈使用单独的不透明材质。近景的羽叶沿叶轴逐对建出，远景保留同一弧线与冠幅。Blender 用近景几何，网页切换时继续沿用原树高、朝向和树池坐标。
- 三教南廊补齐步道、自行车停放带和西翼的棕榈树池。二教和三教之间是独立两层的[原二教小红楼](https://www.gxu.edu.cn/info/1364/30429.htm)。按已有四坡顶、街景西门和原有墙脚补出斜脊、瓦檐、雨篷、门扇与楼间小路。自行车、棕榈和窗外设备的数量及铺装分缝为估算。小红楼门侧牌面保留形状，未补写无法确认的字样。
- 荟萃楼北门参考 2019 年 3 月街景站点 `09007200121903051018582069B` 和 `09007200121903051018449869B`。东西两端的红砖与对面草坪侧步道保留，正门黄网格外直接接主路。落客区与主路共用同一份沥青纹理、四米铺贴比例和底色。车位漆线、门廊石材与黄网格单独保留。楼影随时段变化。模型中落客区最后约半米平缓接入主路，避免近景出现悬边投影。放坡依据现有地面取高，详见 [huicui_throat.py](huicui_throat.py)。
- [榕江路](https://www.openstreetmap.org/way/685682492)从荟萃楼西边到育林楼，参照现场反馈和沿线街景。东侧车道平接楼前院坪，按弧形幕墙、门廊和花池位置收口。西侧方砖步道经过树池和石脚木座，到二教一带往水边退，路缘外留竹丛。这段车行道与校园其他主路共用沥青材质和四米铺贴比例，保留原分块及黄色标线。良丰桥面和横向出入口保留。竹丛起点、座椅位置和断面宽度为估算。原砖带和路缘由 [rongjiang_clearance.py](rongjiang_clearance.py) 清理，[两侧铺面](rongjiang_courts.py)和[设施](rongjiang_details.py)独立可编。
- [育林楼文学院](https://ditu.amap.com/place/B030305431)的内庭参照 [2024 年 7 月 3 日实景](https://aos-comment.amap.com/B030305431/comment/2a6cf62affaec329af99e1a100ee53b8_2048_2048_80.jpg)。在[既有天井内环](https://www.openstreetmap.org/relation/11970573)里保留六层窗位，沿两侧补回廊、白色实墙栏板、浅色铺砖、窗栏和排水沟。中间蓝绿色硬地按干燥状态表现。场地保持通透，沿西侧接入铺砖走廊。回廊开间和尺寸按既有内环估算，详见[内庭建模脚本](yulin_atrium.py)。
- 资源环境与材料学院按[正面](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051334010599B&heading=268&pitch=-3&fovy=80&width=1000&height=650&quality=95)和[北侧街景](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051339515259B&heading=233&pitch=-3&fovy=80&width=1000&height=650&quality=95)校正铺地。以东入口和路缘为高程控制线，重整原地形和两侧车道的基层。北面留出车道，挡车石、景石、植草砖、停车和树位按照片估算。重建时先执行 [入口标高](materials_plaza.py)再执行 [停车坪接坡](materials_bedding.py)，原生源文件已处理，不要重复迁移。
- [碧云湖东侧宿舍支路](https://www.openstreetmap.org/way/699156912)按[沿街实景](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200011605171653013368P&heading=185&pitch=0&fovy=92&width=960&height=576&quality=95)保留建筑轮廓，调整车道并接通湖侧红砖步道与楼侧灰色铺地。端部按两个既有路口收口，铺地宽度和标高为估算。
- 由北向南依次为荟萃楼、三教、二教和[育林楼（文法楼）](https://fxy.gxu.edu.cn/xygk/xyjj.htm)。依据[连续航拍约 12 分 30 秒起](https://www.bilibili.com/video/BV16x421S7v2/?t=750)和[街景站点](../data/building-sources.json)核对三教北窗和东梯。东梯的六处半层平台上方另有雨篷。模型取东段七层、西翼六层，层高估计 3.6 米。与[规划图](https://www.gxu.edu.cn/info/1074/18801.htm)和[历史捐赠项目册第 34 页](https://jjh.gxu.edu.cn/__local/A/1C/2D/C94DA67648AB9698A6BE04E1718_D3801DBD_2512297.pdf#page=34)的楼层标注存在差异。以后有实测资料时，从[楼栋参数](../data/building-overrides.json)更新，并同步核对屋面、转向平台、入口踏步和检索轮廓。
- 大礼堂南面以[修缮记录](https://ghjjc.gxu.edu.cn/info/1011/3543.htm)和[毕业合影](https://tmjz.gxu.edu.cn/info/1452/5053.htm)为参照。六根有凹槽的立柱、三角山花和五樘门沿用原建筑坐标，台阶按影像比例估计。大学生活动中心的弧形门廊和旋梯分别参考[门厅合影](https://dqgc.gxu.edu.cn/info/1057/3975.htm)与[临湖影像](https://www.bilibili.com/video/BV1VA41157pR/?t=2.7)。
- 艺术学院以[学校环境图集](https://art.gxu.edu.cn/info/1338/4615.htm)、[门玻璃维修记录](https://ghjjc.gxu.edu.cn/info/1011/3196.htm)和[中庭清洗记录](https://ghjjc.gxu.edu.cn/info/1011/3224.htm)为参照，保留西入口三道台阶、门廊、树池与临湖圆梯。树枝、设备和停车位置是估算。
- 土木建筑工程学院的[门厅](https://tmjz-en.gxu.edu.cn/info/1050/1096.htm)、[东向立体字](https://tmjz-en.gxu.edu.cn/images/banner_six.jpg)及[草坪两条斜路](https://mapsv0.bdimg.com/?qt=pr3d&panoid=09007200121903051334082609B&heading=299&pitch=2&fovy=49&width=960&height=640&quality=95)由独立构件补齐。塔楼保留原有 12 列、14 排幕墙分格。景石轮廓、路径宽度、檐灯与树位按影像比例估计。门柱牌面文字无法核实，保留金属板、压边和角钉。
- 研究生公寓按[封顶阶段](https://news.gxu.edu.cn/info/1002/43737.htm)表现。塔吊与施工围护、夜间亮窗分布均为示意。
- 以[校界](../public/data/campus-boundary.json)为范围，保留校内建筑和种植。网页默认显示白色校界线，切换视角时沿用用户的显示设置。外围保留地面和原有道路。

## 源文件与复核

以下命令在仓库根目录执行，需要已安装项目依赖的 Node.js 24 或更高版本、Blender 及本地校园源文件。完整源文件不随 Git 分发。网页运行只需要网页资源。

先备份现有主文件，检查本地是否有尚未保存的人工编辑。用新文件名写出候选，再用独立的 Blender 进程重新打开检查。生成脚本拒绝已存在的候选文件。下列示例不会替换主文件。

```sh
mkdir -p work
review=$(mktemp -d "$PWD/work/campus-review.XXXXXX")
source_file="$PWD/blender/gxu-campus.blend"
cp -p "$source_file" "$review/original.blend"
blender -b --factory-startup --disable-autoexec "$source_file" --python-exit-code 1 \
  -P blender/campus_look.py -- "$review/candidate.blend"
blender -b --factory-startup --disable-autoexec "$review/candidate.blend" --python-exit-code 1 \
  -P blender/validate_campus_look.py
blender -b --factory-startup --disable-autoexec "$review/candidate.blend" --python-exit-code 1 \
  -P blender/render_campus_views.py -- --output "$review/stills" \
  --views south chongwen east-room lecture north-sport lamps
cmp "$source_file" "$review/original.blend"
```

省略 `--views` 即可输出全部机位。渲染脚本按各机位的时段设置灯光，只在当前后台进程内改变活动相机。核对后如需替换源文件，写入前再比较原件与备份。若不一致，先整合并发改动。完整建模脚本 `build_campus.py` 会直接写主文件及网页资产，不适合用于仅刷新画面的场景。

### 育才广场与综合实验大楼

[广场源文件](assets/yucai-plaza.blend)和校园主文件保留相同的树木实例。[建模脚本](yucai_plaza/build.py)中的 `fit_east_tree` 以共享网格的局部尺寸分别换算三轴缩放，树干底部埋入坡地约 10 厘米。编辑广场时要同步相应资产和首屏模型。树木位于 `base.glb`，不在 `vegetation.json` 的抽查范围内。运行 `node --test scripts/test-yucai-trees.mjs`，对照综合实验大楼近景、远景和门窗檐灯，另查大台阶东侧树根接地与树高。

### 核对图书馆、六教和荟萃楼

[study-rooms.ts](../lib/campus/study-rooms.ts) 定义两栋楼的坐标、门前照明与窗内明暗。[reading_rooms.py](reading_rooms.py) 将窗格坐标保存到玻璃的面角属性，昼夜两张程序纹理随源文件打包。网页按视距过滤细节，Blender 用原生节点和灯光，反射、光晕与远景过渡仍有差别。

[地面检查](../scripts/verify-landmark-grounds.mjs)会同时运行[图书馆周边道路检查](../scripts/verify-library-streets.mjs)及[荟萃楼与榕江路检查](../scripts/verify-rongjiang.mjs)，读取已导出的模型，核对接缝、灯座、树池、路面材质和过街线。

改动主体后，先检查六教南门七级踏步、书院下沉空间和两侧台阶、图书馆西翼车轮接地、北广场净空、铺装接缝和立面窗格。用上面的重开命令检查灯光、窗格归属、纹理和坡道分缝，再在网页切换时段，确认雨棚下方不会和门灯一起发亮。

```sh
node --experimental-strip-types scripts/verify-landmark-grounds.mjs
node --experimental-strip-types scripts/verify-parked-cycles.mjs
```

### 更新入口玻璃

白天用 Cycles 从六处楼前的八个位置拍摄水平全景，位置和顺序在 `data/campus-reflections.json`。保留地平线上下各 45°，玻璃按实景模型中各自的朝向和位置取样。图集来自校园模型。近处的遮挡、凹凸和楼间反射在网页中仅作近似，Blender 中直接使用材质和光线追踪。

```sh
blender -b --factory-startup --disable-autoexec "$review/candidate.blend" --python-exit-code 1 \
  -P blender/render_facing_glass.py -- --output "$review/glass" --width 768 --samples 10
ffmpeg -loglevel error -i "$review/glass/%02d.png" -vf 'crop=iw:ih/2,tile=1x8' \
  -frames:v 1 -update 1 "$review/glass/atlas.png"
cwebp -quiet -m 6 -q 83 "$review/glass/atlas.png" -o "$review/glass/campus-glass.webp"
```

核实八行方向后，把生成的文件复制到 `lib/campus/assets/campus-glass.webp`。网页在进入相应楼宇近景时加载一次。流畅模式、隐藏相关图层或切换到其他时段时停用。

### 更新时光之门的反光

`blender/assets/time-gate-shell.json.gz` 存放本项目雕塑原稿的局部坐标及面索引，保证不同版本的 Blender 使用相同的褶面。近远景共用这一形体。雕塑附近的建筑、植被或灯光改变后，可用上面的候选文件生成四个时段的倒影。相机只在后台副本中移除银色外壳，保留地面及周围校园。

```sh
blender -b --factory-startup --disable-autoexec "$review/candidate.blend" --python-exit-code 1 \
  -P blender/render_time_plaza.py -- --output "$review/plaza" --width 768 --samples 10
ffmpeg -loglevel error -i "$review/plaza/morning.png" -i "$review/plaza/day.png" \
  -i "$review/plaza/evening.png" -i "$review/plaza/night.png" \
  -filter_complex "vstack=inputs=4" -frames:v 1 -update 1 "$review/plaza/atlas.png"
cwebp -quiet -m 6 -q 79 "$review/plaza/atlas.png" -o "$review/plaza/time-plaza.webp"
```

核实四行方向和顺序后，用生成的文件更新 `lib/campus/assets/time-plaza.webp`。网页加载这张图一次，夜间另加三处地灯的高光。Blender 的三盏投光灯位于「校园景观 · 可编辑细节」，由场景时段控制。近景铭牌用 `GXUPlazaText.ttf` 的字形网格，字体许可在同目录。

### 调整模型时的顺序

1. 主体几何由相应建模模块维护。修改建筑主体后先同步源模型和对应的基础、分区模型。新增构件由 [campus_fitments.py](campus_fitments.py) 管理。修改过生成构件或相机时，先核对手工修改，保留它们再生成候选。
2. 几何有变时，可先从候选运行 `-P blender/campus_fitments.py -- "$review/test.glb"`，检查后用 `--publish` 代替输出路径。后者只更新本地的 `public/models/campus-fitments.glb` 和 `public/data/models.json`。校验脚本会比较重新导出的构件和当前网页资产，版本不一致时会失败。
3. 道路、高程、树位或轮廓变化后，运行 `uv run --no-project --with-requirements scripts/requirements.txt python scripts/streetscape.py`。该脚本解码已导出的模型并重新计算树池、树篱、灯位和停车区。移动附属构件中的树时，它还会把 `GXU_CourtTrees` 的落点写到 `streetscape.json` 的 `frontage`，下一步用这些落点更新 Blender 里的街景实例。
4. 用最新输入再次生成新的候选文件。运行上述复核以及下列几何检查，确认网页和源模型版本一致。

```sh
node --experimental-strip-types scripts/verify-forecourts.mjs
node --experimental-strip-types scripts/verify-parked-cycles.mjs
node --experimental-strip-types scripts/verify-landmark-grounds.mjs
node --experimental-strip-types --test scripts/test-teaching-three-outline.mjs
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P blender/test_teaching_entries.py
node --experimental-strip-types scripts/verify-roof-seats.mjs
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P blender/validate_tree_clearance.py -- --scope all \
  --source "$review/candidate.blend" --report-prefix campus-review
```

共用边的连续窗面按面角存储窗格坐标。网页从已经压缩的几何中拆分窗台和窗顶需要不同坐标的顶点，保留三角面、法线与原材质。停车接触阴影在网页中使用车轮位置生成的单通道遮光图，Cycles 用原生环境光遮蔽和实际车身投影。

支持多重绘制的网页设备把大型不透明路面和地标构件按区域分块，分别按主视图、阴影和倒影相机筛选。其余设备仍使用合并模型。法线和颜色在范围允许时以归一化 16 位数据上传，场景编组、原始网格和导出文件不受这一步影响。用 `node --experimental-strip-types --test scripts/test-scene-visibility.mjs` 检查图层切换、相机裁剪和墙后水面。用 `node --experimental-strip-types scripts/verify-landmark-grounds.mjs` 检查已导出的落地高度和接缝。

[blender-look.mjs](../scripts/blender-look.mjs) 传入颜色、灯光和植被模板，Blender 用原生材质、实例、灯光和场景属性重现画面。实时水波、屏幕空间后处理、按距离切换的细节与交互标注保留在网页。Cycles 的玻璃反射、树冠轮廓和阴影会和网页存在差异。
