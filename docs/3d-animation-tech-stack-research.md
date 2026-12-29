# 3D 动画技术栈调研

> 调研日期：2026-12-28　范围：个人／小团队从零开始制作 3D 动画长片、短片、番剧或动态设计。
> 说明：软件版本、授权与价格会变，采购前请以官网为准。
> **项目决策（2026-12-28）：统一使用 Blender 5.3.0。** 已确认本机安装路径为 `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`，无头模式与 Cycles OptiX/CUDA GPU 设备探测均已验证通过。

## 1. 结论先行

- **首选默认栈：Blender 全流程 + Cycles/EEVEE + Blender Compositor/VSE + FFmpeg + Python 自动化。** 建模、绑定、动画、模拟、渲染、合成、剪辑都能在 Blender 内完成；不依赖 DaVinci Resolve，学习成本最低、许可风险最小，也最适合当前这台机器。
- **项目版本已确定：统一使用 Blender 5.3.0。** 本机已安装 5.3.0（5.3 系列于 2026-11-10 发布），后续工程、脚本和插件均以该版本为基准，不再并行引入 5.2 LTS；升级补丁版前先在副本工程测试。
- **Blender 5.3 相关事实来源：** [Blender 5.3 发布说明](https://www.blender.org/press/blender-5-3-release/)、[Blender 5.3 Release Notes](https://developer.blender.org/docs/release_notes/5.3/)。
- **本机瓶颈只有一个：磁盘。** 机器是 16GB 显存 + 48GB 内存，非常适合 Blender Cycles GPU 离线渲染；但系统盘只剩约 173GB，若以后加装 Unreal Engine + 项目缓存会明显吃紧，建议预留或加硬盘。
- **本机现状：** Windows 11，i7-13700KF（16 核 24 线程），47.8GB 可用内存，RTX 4070 Ti Super 16GB（驱动 621.47），已装 FFmpeg 7.0、Python 3.13.14、Node v24.14.0、Git、**Blender 5.3.0**（不在 PATH 中，需用完整路径调用）；PATH 中未发现 Unreal、Houdini、Godot、Unity（不排除装在未加入 PATH 的目录）。
- **不推荐一开始就上全套商业管线。** Maya/Houdini/UE 都是好工具，但只有在团队分工、特定特效、实时制片或游戏资产交付成为真需求时再加，否则会把时间花在工具切换而非作品上。

## 2. 先分清四种目标，它们对应四条不同的栈

| 目标 | 典型交付 | 核心工具 | 相对强弱 |
|---|---|---|---|
| 离线渲染 3D 短片／动画长片（写实或卡通） | MP4/ProRes 成片、EXR 帧序列 | Blender（Cycles/EEVEE）、Maya、Houdini、Nuke/Resolve | 质量上限最高；渲染和迭代较慢，但结果最可控 |
| 实时／虚拟制片／引擎内过场 | 引擎内实时画面、影片渲染或 Game Build | Unreal Engine 5.8 + MetaHuman + Sequencer；Unity | 迭代快、大场景强；美术资产和显卡门槛高，跟片更费心 |
| 动态设计／广告／产品展示／社交媒体短片 | 10–60 秒成片 | Cinema 4D + Redshift + After Effects，或 Blender 替代 | 出片快、MoGraph 生态成熟；C4D 为商业授权 |
| Web／互动 3D／游戏 | 浏览器内可交互场景或游戏 | Three.js + React Three Fiber、Babylon.js；游戏可用 Godot 4.6 / Unity | 交互与传播强；不等于离线电影管线，复杂角色和模拟能力有限 |

补充一条常见分支：

- **“三渲二”/日式动画风格**：Blender EEVEE + Shader to RGB / Line Art / Grease Pencil 可以做出强风格化的赛璐璐效果；UE 5 也能做 Toon Shader，但需要自行搭建。若目标是写实大片，则优先 Cycles。
- **广为人知的现状（供横向对比）：** UE 5.8（2026-06 发布）把 MegaLights、Movie Render Graph、MetaHuman Devkit、无标记动作捕捉插件等推到更可用/生产就绪的位置（[Unreal Engine: State of Unreal 2026](https://www.unrealengine.com/news/state-of-unreal-2026-top-news-from-the-show?lang=en-US)）；Houdini 22（2026-07）继续强化程序化、USD/Solaris 和 Karma 渲染（[Digital Production: Houdini 22](https://digitalproduction.com/2026/07/16/houdini-22-how-right-were-we/)）；Godot 4.6 stable 已发布（[Godot 4.6](https://godotengine.org/download/archive/4.6-stable/)）。

## 3. 分层技术栈（按制作流程）

```
剧本/分镜 → 预演 Previz → 建模/材质 → 绑定/动画 → 特效/模拟 → 灯光/渲染 → 合成/调色 → 剪辑/声音 → 交付
                                                       └→ 自动化脚本：资产校验、批量渲染、转码、命名规范
```

| 环节 | 首选（开源/低成本） | 商业/团队替代 | 备注 |
|---|---|---|---|
| 剧本、分镜、预演 | 文字脚本 + Blender 3D 预演 / Grease Pencil；Blender VSE（视频序列编辑器）剪辑 animatic | Storyboard Pro、Maya、C4D；免费 NLE 可用 Shotcut / Kdenlive | 先锁定镜头长度、机位和节奏，再进入资产制作 |
| 建模 | Blender（建模/雕刻/UV/重拓扑） | Maya、ZBrush、3ds Max | 优先使用资产库降低首片门槛；第三方资产须逐个核对 license |
| 材质/贴图 | Blender 着色器、Principled BSDF；Material Maker | Substance 3D Painter/Designer、Quixel、Mari | 贴图尽量 PBR 工作流，便于以后迁移 |
| 绑定 | Blender Rigify（内置）；Auto-Rig Pro（付费插件）；Mixamo 自动绑定（限人形） | Maya Advanced Skeleton / 商用绑定 | Rigify 适合学习和自定义；Auto-Rig Pro 适合快速出活 |
| 动作/表演 | Blender 关键帧动画、动作编辑器、Mixamo 动作库重定向 | Maya、MotionBuilder、动捕棚 | 角色表演是动画片的灵魂，工具只占一半 |
| 物理辅助/关键帧 | Blender 曲线编辑、Cascadeur 2026.2（AI 物理辅助、动画层） | MotionBuilder、自研工具 | Cascadeur Indie 约 $96/年、Pro 约 $396/年，有免费非商用版（[CG Channel](https://www.cgchannel.com/2026/08/nekki-releases-cascadeur-2026-2-with-animation-layers/)） |
| 特效/模拟 | Blender Geometry Nodes、粒子/流体/布料/刚体；FLIP Fluids 插件 | Houdini 22（Indie 约 $299/年起，官网为准）、Bifrost | 90% 的小片可用 Blender 原生模拟；大场景、复杂破碎/群集再考虑 Houdini（[SideFX 产品对比](https://www.sidefx.com/products/compare/)、[Digital Production](https://digitalproduction.com/2026/07/16/houdini-22-how-right-were-we/)） |
| 灯光/渲染 | **Cycles（路径追踪，GPU 用 OptiX）**；EEVEE 做实时预览和风格化 | Arnold、RenderMan、Redshift、V-Ray、UE Lumen + Movie Render Graph | Cycles 质量高且免费；EEVEE 出片快但 GI/反射上限低；商业渲染器生态好但加成本 |
| 合成/调色/剪辑/音频 | **Blender Compositor（节点合成）+ Blender VSE（剪辑/转场/标题/音轨）+ FFmpeg**；需要独立 NLE 时用 Shotcut 26.x 或 Kdenlive 26.x（均免费开源）；音频精修可用 Audacity | Nuke、After Effects、Premiere、Pro Tools、DaVinci Resolve | Blender Compositor 负责节点合成、校色、抠像、遮罩等，并可作为 compositor strip 接入 VSE（[Blender 手册](https://docs.blender.org/manual/en/latest/compositing/usage.html)）；VSE 适合简单剪辑与成片输出，复杂的音频混音/专业调色再考虑独立软件（[Shotcut](https://shotcut.org/download/)、[Kdenlive](https://kdenlive.org/)） |
| 交付/转码 | FFmpeg（本机已有）；Blender VSE 导出 | Adobe Media Encoder、专用编码器 | 主交付 H.264/H.265 MP4；保留 ProRes 母版和 EXR 帧序列 |
| 版本管理 | Git + Git LFS；本地脚本和 `.blend` 均入库/备份 | SVN、Perforce、Unity VCS | 二进制大文件不要直接塞普通 Git；渲染缓存和临时文件加 `.gitignore` |

## 4. 备选栈对比（含成本与适用场景）

### 方案 A｜Blender 全家桶（推荐）
- **组成：** Blender 5.3.0（项目锁定版本）、Rigify、Auto-Rig Pro（可选）、Cycles/EEVEE、Blender Compositor + VSE、Python、FFmpeg；需要独立剪辑软件时再加免费的 Shotcut/Kdenlive，DaVinci Resolve 不是必需项。
- **成本：** 软件 0 元（Blender 内置的合成与剪辑不额外收费）；可选插件 Auto-Rig Pro 约 $25–50、Cascadeur 约 $96/年起。
- **优点：** 一体化、无授权风险、社区教程丰富；Python API 成熟，适合本仓库以代码驱动的工作方式；RTX 4070 Ti Super 可用 OptiX GPU 加速 Cycles。
- **缺点：** 大型工作室管线协作弱于 Maya/UE；超复杂 FX 与群集不如 Houdini；部分商业资产和第三方插件默认先支持 Maya/C4D。

### 方案 B｜UE 5.8 实时影视路线
- **组成：** Unreal Engine 5.8、MetaHuman、Sequencer、Lumen/Nanite、Movie Render Graph、MetaHuman Animator（无标记动捕插件）；可在 Blender/Maya 做资产再导入。
- **成本：** 引擎免费下载但受 Epic 商业条款约束（按营收分档，采购前核对官网）；学习成本与硬件成本是主要投入。
- **优点：** 实时反馈、场景规模大、写实灯光高效、虚拟制片和动捕生态完整；5.8 的 Movie Render Graph 已生产就绪（[Unreal 5.8](https://www.unrealengine.com/news/state-of-unreal-2026-top-news-from-the-show?lang=en-US)）。
- **缺点：** 16GB 显存做超写实高模大场景需要克制；安装包 + DDC 缓存 + 项目可能压爆剩余 173GB 系统盘；角色动作/美术流程比 Blender 重。
- **适用：** 明确要做实时、游戏过场、虚拟制片，或者已有引擎经验时再上。

### 方案 C｜行业标准／商业工作室管线
- **组成：** Maya 2026.3（绑定/动画）+ Houdini 22（FX）+ ZBrush + Substance 3D + Arnold/RenderMan 或 Redshift + Nuke/Resolve。
- **成本：** 高。Maya Indie 对符合条件的独立创作者有约 $330/年档位（[Autodesk](https://www.autodesk.com/blogs/media-and-entertainment/autodesk-maya-vs-maya-creative-vs-maya-indie-which-one-is-best-for-you/)、[Maya 2026.3 发行说明](https://help.autodesk.com/view/MAYAUL/2026/CHS/?guid=MAYA_RELEASENOTES_2026_3_RELEASE_NOTES_HTML)）；Maya 完整订阅、Houdini、Nuke 需按官网核算。
- **优点：** 招人和外包衔接顺畅，复杂角色绑定、动捕、超大 FX 和大团队协作成熟。
- **缺点：** 个人和小团队性价比低、工具切换成本高；不适合作为零基础第一部片子的起点。
- **适用：** 有预算、要接外部工作室/外包、或需要复杂写实角色表演与大规模破坏/流体时。

### 方案 D｜Web／互动 3D
- **组成：** Three.js + React Three Fiber（或原生 Three.js）、Babylon.js；互动游戏用 Godot 4.6 / Unity。
- **优点：** 浏览器即传播、交互性强、适合产品展示/数据可视化/网页动画。
- **缺点：** 不是离线影视渲染路线，复杂角色表演、布料、模拟与离线渲染质量有限；性能受用户设备影响。
- **适用：** 作品最终要在网页或移动端互动播放时；不是当前“3D 动画片”默认选项。

## 5. 面向代码／AI 驱动的工作流（与本仓库的契合点）

本仓库叫 `kiva-film`，是空仓库。如果把流程设计成“脚本 + 版本管理 + 可重复构建”，会让后续自动化顺畅很多：

1. **Blender 无头渲染**：`blender -b shot010.blend -o //renders/raw/shot010/frame_#### -a` 即可在没有界面的节点上批量渲染（[Blender 命令行参数文档](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)）。适合本机批处理，也方便日后上渲染农场。
2. **Python / `bpy` 驱动**：用脚本批量建镜头、设置关键帧、切换相机、校验命名、导出转码；把镜头配置放在 JSON/YAML，脚本读配置生成 `.blend` 并渲染。避免把业务逻辑点在鼠标里无法复现。
3. **Geometry Nodes 做程序化**：重复场景元素（建筑立面、植被、人群占位、粒子）节点化，改参数即可复用；Blender 5.3 还原生支持 3D Gaussian Splats，可作为实拍场景重建到动画场景原型的补充。
4. **格式与交接**：小团队内部 `.blend` 为唯一事实来源，跨工具用 FBX/glTF/Alembic；一旦需要多部门、多软件并行，再上 **OpenUSD**（UE 5.8、Houdini 22、Maya 等均支持）。
5. **命名与目录约定** 建议先立规矩：
   ```text
   kiva-film/
     docs/                    # 调研、分镜、设定
     storyboards/             # 分镜图、animatic
     assets/models|textures|rigs
     scenes/shots/shot010.blend
     scripts/build_shot.py    # 生成/更新镜头
     scripts/render_shot.py   # 渲染 + 转码 + 校验
     renders/raw|comp/
     audio/
     deliverables/
   ```
6. **AI 的合理位置**：剧本拆解、分镜草案、镜头清单、命名检查、批量脚本、概念图/情绪板、占位资产、临时配音与配乐原型。3D 生成模型可快速做原型，但一致的角色、绑定、表演和最终交付仍需人工返工，且要核对商业授权。把 AI 产出当“加速器”，不要当“最终资产的事实来源”。

## 6. 首片落地建议（2 周内可验证）

**目标：做出一支 10–20 秒、1080p、24fps 的完整镜头，跑通整条管线，而不是先学完所有软件。**

1. 直接使用本机已安装的 **Blender 5.3.0**（`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`，已通过无头模式验证，Cycles 可识别 OptiX/CUDA 的 RTX 4070 Ti Super）；无需安装 DaVinci Resolve。可选：把 Blender 安装目录加入 PATH，之后即可直接执行 `blender -b ...`；插件版本以 5.3.0 为准。
2. 用 Blender 做 1 个场景、1 个角色（或 1 个道具+1 个替代人形）、3 个镜头：预演 → 关键帧动画 → 简单灯光 → Cycles 试渲 1 帧估算耗时 → 选 EEVEE 或 Cycles 决定全片设置。
3. 常规建议先用 **EEVEE 出预览版** 锁定节奏，再用 **Cycles 渲染成片镜头**；因为 16GB 显存对 1080p/1440p 的中等场景很充裕，但 4K 重场景、体积雾和大量毛发要降采样或分帧渲染。
4. 用 **Blender Compositor** 做合成、校色与遮罩，用 **Blender VSE** 完成剪辑、转场、字幕和基础混音；最后用本机 FFmpeg 统一产出横屏/竖屏版本。只有遇到 VSE 明显不擅长的专业调色或多轨混音时，再考虑免费替代品（Shotcut/Kdenlive/Audacity）或后续加 Resolve。
5. 把 Blender 工程、脚本、分镜、资产清单纳入 Git；渲染缓存/临时目录写进 `.gitignore`；大二进制用 Git LFS 或云盘备份。
6. 只有当验证片暴露出明确短板时再采购：
   - 绑定/动画效率低 → Auto-Rig Pro 或 Cascadeur；
   - 需要大场景实时预演/过场 → 清理磁盘并安装 UE 5.8；
   - 需要复杂流体/破碎/群集 → 再评估 Houdini Indie。

**硬性优先级判断：** 在目标未变前，不要同时装 Blender + UE + Houdini + Maya；每次引入一个新工具前，先写下它要解决的、当前工具解决不了的具体问题。

## 7. 主要风险与注意事项

| 风险 | 说明 | 应对 |
|---|---|---|
| 磁盘不足 | C 盘约 173GB 剩余；UE 引擎 + DDC + 项目、Blender 缓存、渲染帧序列都很吃盘 | 先清理/加硬盘；渲染输出放独立盘或外置盘并定期归档；项目内设置 `renders/` 不提交 Git |
| 显存/内存上限 | RTX 4070 Ti Super 16GB 显存、约 48GB RAM：写实高模、超高分辨率贴图、复杂模拟可能爆显存/内存 | 减面、延迟加载、分通道渲染、降低采样；必要时渲染农场或升到 24GB+ 显卡 |
| 版本漂移 | 插件可能只支持某个 Blender 版本，补丁/次版本升级也可能带来兼容性问题 | 锁定 Blender 5.3.0 + 插件版本；升级 5.3.x/5.4 前先备份 `.blend` 并在副本工程测试 |
| 授权风险 | Houdini Apprentice 水印且不可商用；Mixamo 人形自动绑定/动作库免费但需遵守 Adobe 条款；第三方模型/贴图各有 license；UE 有营收条款 | 建立资产台账记录来源与许可；商用采购前核对官方条款 |
| AI 内容合规 | 生成式工具的训练/版权条款和输出归属因平台而异 | 只用授权清晰的素材交付，关键角色/品牌元素保留人工原创与审计记录 |
| 管线返工 | 先做高精度资产再改剧本，或先用 UE 做实时镜头又发现要离线重渲 | 先用低模预演锁定剧情与镜头；确定最终交付方式后再投入细化 |

## 8. 参考来源（2026-12-28 访问）

- Blender 官方：[Blender 5.3 Release](https://www.blender.org/press/blender-5-3-release/)、[Blender 5.3 Release Notes](https://developer.blender.org/docs/release_notes/5.3/)
- Blender 文档：[Command Line Arguments](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html)
- Unreal Engine：[State of Unreal 2026（UE 5.8）](https://www.unrealengine.com/news/state-of-unreal-2026-top-news-from-the-show?lang=en-US)、[虚幻引擎影视制片](https://www.unrealengine.com/uses/film-television)
- SideFX / 行业：[Houdini 22: How Right Were We?](https://digitalproduction.com/2026/07/16/houdini-22-how-right-were-we/)、[Houdini 产品对比](https://www.sidefx.com/products/compare/)
- Autodesk：[Maya 2026.3 发行说明](https://help.autodesk.com/view/MAYAUL/2026/CHS/?guid=MAYA_RELEASENOTES_2026_3_RELEASE_NOTES_HTML)、[Maya vs Maya Creative vs Maya Indie](https://www.autodesk.com/blogs/media-and-entertainment/autodesk-maya-vs-maya-creative-vs-maya-indie-which-one-is-best-for-you/)
- Blackmagic Design：[DaVinci Resolve 21.1 发布](https://www.blackmagicdesign.com/cn/media/release/20260908-03)
- Godot：[Godot 4.6 stable 下载页](https://godotengine.org/download/archive/4.6-stable/)
- CG Channel：[Cascadeur 2026.2](https://www.cgchannel.com/2026/08/nekki-releases-cascadeur-2026-2-with-animation-layers/)
- Blender 手册：[Using The Compositor](https://docs.blender.org/manual/en/latest/compositing/usage.html)
- 免费剪辑替代：[Shotcut 下载](https://shotcut.org/download/)、[Kdenlive](https://kdenlive.org/)
- Three.js / React Three Fiber 官方入口：[three.js](https://threejs.org/)、[React Three Fiber](https://r3f.docs.pmnd.rs/)
