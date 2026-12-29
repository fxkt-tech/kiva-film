# kiva-film

一个使用 **Blender 5.3.0** 从零搭建的 3D 动画短片项目。

- 风格目标：**写实二次元（《明日方舟：终末地》气质）**——写实 PBR 光照/材质 + 二次元角色造型 + 工业科幻场景。
- 目标时长：**约 30 秒**，默认 1920×1080 / 24fps / 720 帧。
- 技术路线：Blender 5.3.0 全流程（EEVEE 预览、Cycles GPU 成片渲染、Compositor 合成、VSE + FFmpeg 剪辑封装），不依赖 DaVinci Resolve。

## 文档

- [3D 动画技术栈调研](docs/3d-animation-tech-stack-research.md)
- [制作简报 Production Brief](docs/production-brief.md)
- [KESTREL 07 角色三视图](deliverables/kestrel_07_turnaround.png) · [SH030 风格帧](deliverables/sh030_signal_v2.png) · [扫描仪特写](deliverables/s07_scanner_v2.png)
- [3D 头肩环绕](deliverables/kestrel_07_orbit.mp4) · [四角度对照](deliverables/kestrel_07_views.png) · [棚拍近景](deliverables/kestrel_07_portrait.png) · [SH030 三维角色试光](deliverables/sh030_signal_v3.png)
- [《回讯》5 秒表演测试](deliverables/sh030_listen_5s.mp4) · [四个动作节点](deliverables/sh030_listen_beats.png) · [含声音的 Blender 镜头](scenes/shots/sh030_listen.blend)

## 目录结构

```text
kiva-film/
  assets/                 角色、环境、道具、贴图、HDRI、绑定等源资产
  audio/                  占位/成品音频
  config/project.json     项目规格（分辨率、帧率、时长、渲染设置）
  deliverables/           最终交付文件
  docs/                   调研、制作简报、设定
  renders/
    raw/                  引擎直出帧序列（已 gitignore）
    comp/                 合成输出（已 gitignore）
    preview/              低清预演（已 gitignore）
  scenes/shots/           .blend 镜头文件
  scripts/                Blender 无头构建/渲染脚本与包装命令
  storyboards/            分镜与 animatic
```

## 环境

- Blender 5.3.0：`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`（不在 PATH，可用 `scripts/blender.cmd` 包装）
- GPU：NVIDIA GeForce RTX 4070 Ti Super 16GB（Cycles 已确认可用 OptiX / CUDA）
- 本机已有 FFmpeg 7.0、Python 3.13、Node 24、Git + Git LFS

## 快速开始

```powershell
# 1) 生成首帧测试场景（保存 scenes/shots/test_lookdev.blend）
.\scripts\blender.cmd -b --factory-startup --python scripts/build_test_scene.py

# 2) 渲染第一张测试帧（1920x1080，Cycles GPU）
.\scripts\blender.cmd -b scenes/shots/test_lookdev.blend --python scripts/render_shot.py -- --frame 1 --engine cycles --samples 64 --out renders/raw/test_lookdev/test_frame_0001.png

# 3) 快速 EEVEE 预览
.\scripts\blender.cmd -b scenes/shots/test_lookdev.blend --python scripts/render_shot.py -- --frame 1 --engine eevee --res-pct 50 --out renders/raw/test_lookdev/preview_0001.png

# 4) 一键重建并渲染 30 秒预演（约 45 秒渲染 + ffmpeg 编码）
.\scripts\make_previz.ps1
```

> 说明：渲染结果默认不提交到 Git；脚本与 `.blend` 工程可重复生成结果。

## 当前状态

- [x] 技术栈调研与制作简报
- [x] 目录骨架 / 配置
- [x] `test_lookdev` 首帧测试（已完成管线验证；角色为占位模型，不是最终美术）
- [x] 30 秒预演 v1（4 镜头、720 帧、EEVEE 480×270；见 `deliverables/previz_30s_480p.mp4`）
- [x] KESTREL 07 三视图、头部与扫描仪设计稿
- [x] SH030 风格帧 v2（单帧 2.5D 合成）和 S07 扫描仪 3D 道具
- [x] 3D 头肩模型、360° 摄影机测试和 SH030 静态试光 v3
- [x] SH030 独立 5 秒近景：左手按住耳机、抬头、眼神、风动与同步音效
- [ ] 完整身体、双手可动手指、变形拓扑、全身绑定和步态
- [ ] 全片声音设计（已试做 SH030 环境声及设备反馈，无对白和音乐）
- [ ] 正式镜头制作与成片

## 首帧测试结果（2026-12-28）

- 场景：`scenes/shots/test_lookdev.blend`，202 个对象、26 个材质，1920×1080、24fps、帧范围 1–720。
- **Cycles GPU（OptiX，RTX 4070 Ti Super）**：48 samples + OIDN，1920×1080 成片测试帧渲染耗时约 **5.3 秒**。
  - 输出：`renders/raw/test_lookdev/test_frame_0001.png`
- **EEVEE 无头预览**：960×540、16 TAA，耗时约 **4.5 秒**。
  - 输出：`renders/raw/test_lookdev/preview_eevee_0001.png`
  - 备注：EEVEE 预览里湿地面反射明显弱于 Cycles；EEVEE 只用于预演/构图/节奏，成片以 Cycles 为准。
- 首帧是“工业黄昏平台 + 白色夹克头盔占位角色 + 巨型设施远景”的**管线与构图测试**，不是最终角色和场景品质基准。`renders/` 已被 Git 忽略，可由脚本重新生成。

### 首帧观察（下一轮要改的）

- 角色目前偏“机器人/宇航员占位”，不是足够二次元的角色；正式资产需要明确的二次元头身比、发型/脸部/服装轮廓与材质设计。
- 建筑体块偏方盒、细节密度不足；天空偏紫粉，比“终末地”的冷灰工业+暖光源气质更偏 synthwave。
- 角色在画面中占比约 1/3，正式风格帧应把角色推到更重要的位置（中近景或更大比例），并强化轮廓光与空气透视。

## 30 秒预演 v1（2026-12-29）

- 镜头表与实现说明：`storyboards/previz_30s_shotlist.md`
- 场景：`scenes/shots/previz_30s.blend`（由 `scripts/build_previz.py` 基于 `test_lookdev.blend` 生成）
- 预览：`deliverables/previz_30s_480p.mp4`（H.264、480×270、24fps、720 帧、30.000 秒）；抽样接触表：`deliverables/previz_contact_sheet.jpg`
- 4 个镜头：SH010 空镜推进 6s → SH020 角色入画侧向跟拍 7s → SH030 低角度弧线环绕推近 9s → SH040 升镜拉远揭示大景 8s。
- 全量 720 帧 EEVEE（8 TAA）渲染耗时约 44 秒。
- 仍为**占位角色 + 程序化刚体走位**，没有步态 IK/表情/布料；用于确认镜头节奏与运镜，不代表最终美术。

## SH030 风格帧 v2｜回讯

打开 [独立 Blender 场景](scenes/shots/sh030_signal_v2.blend) 按 F12 即可看主镜头。项目固定在第 420 帧，镜头名为 `SH030_listen`，第二机位 `INSERT_S07` 用于查看扫描仪。两张贴图已打包；直接看工程不需要运行脚本。

这是一张为第 3 镜头设计的新构图，不是从 v1 视频截取的画面。`01` 集合是用生成式图像工具制作的两张平面素材：[人物 RGBA](assets/characters/kestrel_07_signal.png) 与 [远景绘景](assets/environments/relay_valley.png)。人物没有绑定、不能直接用于大幅环绕；`02` 集合为可独立移动的扫描仪，选择 `S07 | grab here` 父对象操作。护栏、线缆、支架、微粒、灯光及摄影机为 Blender 场景元素。

在仓库根目录运行以下命令可复现出图。**第一条会重建并覆盖 v2 工程**，手工修改前请另存副本；如果只需要渲染已有工程，跳过第一条。相机参数不写回文件。

```powershell
.\scripts\blender.cmd -b --factory-startup --python-exit-code 1 -P scripts/build_styleframe.py
.\scripts\blender.cmd -b --factory-startup scenes/shots/sh030_signal_v2.blend --python-exit-code 1 -P scripts/render_shot.py -- --frame 420 --engine cycles --out deliverables/sh030_signal_v2.png
.\scripts\blender.cmd -b --factory-startup scenes/shots/sh030_signal_v2.blend --python-exit-code 1 -P scripts/render_shot.py -- --frame 420 --engine cycles --camera INSERT_S07 --out deliverables/s07_scanner_v2.png
```

本场景用 Standard 显示变换保留 sRGB 设定图的色调，未更改全局 AgX 配置。人物和远景的光照已画入贴图；本轮可判断构图、色调和道具材质，不代表正式角色着色器已验证。

## KESTREL 07｜三维头肩与环绕测试

打开 [角色工程](assets/characters/kestrel_07_bust.blend)，在摄影机视图播放 1–192 帧。`K07_orbit` 为 74 mm 环绕机位，`K07_portrait` 为 86 mm 棚拍特写。轨迹在第 193 帧闭合，导出时不重复首帧。环绕视频为 8 秒、24 fps、1440×810、H.264，无声；不是 30 秒预演的替代版本。

角色不依赖人物贴图。面部和眼睛使用曲面与顶点颜色，主体发束为独立网格，细发丝为曲线。`00` 集合的总父级缩放为 0.01，模型局部坐标单位为厘米，原点在下巴，正面朝 -Y。`K07 | head` 和 `K07 | chest` 是分组用空物体，不是骨骼。`01` 至 `05` 依次为头颈、五官、头发、发夹耳机、服装；`06` 为摄影棚。保留 `Tint` 属性以免丢失眼睛、皮肤和发束的颜色。

```powershell
# 渲染环绕、编码并验证 MP4、输出四角度对照和棚拍图；加 -Rebuild 会先覆盖角色工程
.\scripts\make_kestrel.ps1

# 只从源代码重新生成角色工程（会覆盖手工修改，不会重新渲染）
.\scripts\blender.cmd -b --factory-startup --python-exit-code 1 -P scripts/build_kestrel.py
```

## SH030 v3｜原镜头中的三维角色

[镜头工程](scenes/shots/sh030_signal_v3.blend) 内已包含角色副本和打包的山谷绘景。沿用 v2 的 `SH030_listen` 机位，调整了对焦、光圈和灯光。`08` 集合是独立的三维角色，已移除 v2 的人物卡片；发梢迎风、略微抬头的姿态仅用于第 420 帧，不包含抬手、眨眼或动态毛发。修改角色源文件不会自动更新镜头，需重新执行第一条导入命令（覆盖 v3，不改 v2）。只渲染现有镜头可直接运行第二条。

```powershell
.\scripts\blender.cmd -b --factory-startup scenes/shots/sh030_signal_v2.blend --python-exit-code 1 -P scripts/stage_kestrel.py
.\scripts\blender.cmd -b --factory-startup scenes/shots/sh030_signal_v3.blend --python-exit-code 1 -P scripts/render_shot.py -- --frame 420 --engine cycles --out deliverables/sh030_signal_v3.png
```

## SH030｜5 秒表演测试《回讯》

先看 [带声音的单镜头](deliverables/sh030_listen_5s.mp4)，或对照 [分帧图](deliverables/sh030_listen_beats.png) 和 [第 106 帧原图](deliverables/sh030_listen.png)。这是独立的 1–120 帧，未替换预演 v1 中 9 秒的 SH030。打开 [Blender 工程](scenes/shots/sh030_listen.blend)，在时间轴上按 `Shift + ←` 回到第 1 帧，空格播放。视口若有跳帧，以视频节奏为准。

- **表演**：`09` 集合的 `K07 | Performance` 含胸、头、左上臂、前臂、手五根骨骼。两段式手臂 IK 已烘焙为 24 fps 姿势关键帧，调头部姿势时手不会自动跟随。要保持接触，先改 [rig_transforms](scripts/kestrel_arm.py) 的姿态和动作时间，再重建。手套用固定的双指手形，手腕通过 Hook 和渐变权重衔接。
- **眼神与风**：`Blink` 控制两侧眼睑、睫毛和眼线，`Listen` 控制眉形；虹膜材质中的 `Gaze | X Z (cm)` 节点控制视线。`Wind • drift` 与 `Wind • lag` 让发梢和细发丝先后飘动。山谷为远景绘画，不适合大幅绕到人物身后。
- **声音**：工程内已打包 48 kHz 立体声[拟音原轨](audio/sh030_listen_fx.wav)，音量可在视频序列编辑器里调整。工具用 Blender 自带的 NumPy 合成风、机组、布料和收发器音效，不需要外部采样。混音从工程导出，画面由三维摄影机渲染。

```powershell
# 默认保留手工修改：从现有表演工程验收、混音、渲染、编码及核对音视频时长
.\scripts\make_listen.ps1

# 仅在 120 张 PNG 齐备、画面未改时使用：重新导出混音并压制
.\scripts\make_listen.ps1 -EncodeOnly

# 从 v3 静帧重建并渲染。会覆盖五秒表演工程、拟音原轨与成片，不改 v3
.\scripts\make_listen.ps1 -Rebuild

# 只检查，不渲染：打包资源、构图边界、眨眼、指尖与按键、手套与衣领
.\scripts\blender.cmd -b --factory-startup scenes/shots/sh030_listen.blend --python-exit-code 1 -P scripts/verify_listen.py
```

重建或手工改动动作时，注意 [几何验收脚本](scripts/verify_listen.py) 采用本次表演的关键时间：22–23 帧与 72–73 帧全闭眼，56–120 帧维持两个指尖距按键小于 0.1 mm。若改了表演节拍，也需相应修改验收条件。影片输出为 1920×1080，Cycles 24 样本，H.264 / AAC，24 fps。
