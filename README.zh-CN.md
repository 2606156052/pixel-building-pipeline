<div align="center">

# Pixel Building Pipeline（横版像素风建筑素材生产 Agent Skill）

**面向 2D 横版像素风游戏的模块化建筑素材生产流水线 —— 支持完全自定义像素规格与瓦片网格、彻底告别 AI 糊化与抗锯齿、内置感知色彩和谐度校验闸门，并直接产出分层可编辑的 `.aseprite` 工程文件与模块库。**

[English](./README.md) | **简体中文**

[![Agent Skills Standard](https://img.shields.io/badge/Standard-Agent%20Skills%20(SKILL.md)-blue)](./SKILL.md)
[![Aseprite CLI](https://img.shields.io/badge/Output-Editable%20.aseprite%20%2B%20PNG-purple)](./references/aseprite_layer_spec.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

![使用本工作流产出的三栋原创模块化建筑展示](./docs/showcase_3_buildings.png)

</div>

---

## 为什么需要这套工作流？

直接用文生图模型整张生成像素建筑，往往无法直接用于游戏生产：像素网格不统一、边缘充斥抗锯齿与脏色、暗藏伪 3/4 透视畸变，而且是一张死图，无法拆解复用或放进 Aseprite 里精修。

**`pixel-building-pipeline`** 按照开放的 **Agent Skills（`SKILL.md`）标准** 封装，让任意主流 AI Agent（Antigravity、Claude Code、OpenAI Codex、Cursor、Gemini CLI、OpenCode 等）开箱即具备一套经过实测验证的 **5 阶段模块化像素资产生产能力**：

1. **完全可自定义的像素规格**：不写死任何分辨率。由用户指定主角像素高度（或直接传入人物图自动测绘）与瓦片网格（`1 / 8 / 16 / 32 px`），自动按建筑比例推算全部层高、可通行门高、门窗、雨棚、栏杆与道具尺寸。
2. **真实建筑考据 + 模块化蓝图校验**：将每栋建筑拆分为 `20–30` 个跨 5 大类别（`walls` 墙体、`windows_doors` 门窗、`awnings_roofs` 雨棚屋檐、`railings_balconies` 栏杆阳台、`props` 街边道具）且按 `z = 0..6` 分层的独立部件，绘制前先做无重叠与可通行门高校验。
3. **纯代码零 AI 味绘制（+ 可选用户自定义生图参考）**：主体结构与细节完全在 1:1 整数像素网格上逐像素绘制（零纯黑 `#000000`、零抗锯齿、零模糊）；若需丰富店铺陈设或招牌灵感，可选接入**用户自己配置的任意生图接口**生成正交概念参考，并严禁自动缩图直出，必须用代码干净重绘。
4. **像素质量 + 感知色彩和谐度双重校验闸门**：自动检验 100% 锁色板合规、尺寸精度与 0 抗锯齿，并进一步通过感知色彩指标（Hasler–Süsstrunk 色彩鲜艳度 $M$、CIELAB 彩度 $C^*$、局部微对比度 $\Delta E_{76}$ / $|\Delta L^*|$）对比用户参考图——不搞死板的颜色占比配额，若偏鲜艳或内勾线过硬则触发语义材质柔和化校准。
5. **美术可直接接手的分层 `.aseprite` 工程**：通过 Aseprite CLI 自动拼装 **9 图层组可编辑场景 `.aseprite`**（自带可一键开关的绿幕参考层、独立投影层、比例人物层）与 **5 类别图层组模块库 `.aseprite`**，同时直出游戏引擎透明底 PNG。

---

## 快速安装

本仓库遵循业界通用的 **Agent Skills（`SKILL.md`）开放规范**，直接克隆到技能目录即可被 Agent 自动发现。

### 方式一：安装到当前项目工作区（推荐团队共享）

```bash
git clone https://github.com/2606156052/pixel-building-pipeline.git .agents/skills/pixel-building-pipeline
```

### 方式二：安装到本机全局技能目录（跨所有项目生效）

```bash
# 通用目录 ~/.agents/skills/（Antigravity、Codex、OpenCode 等）
git clone https://github.com/2606156052/pixel-building-pipeline.git ~/.agents/skills/pixel-building-pipeline

# 或 Claude Code 全局技能目录
git clone https://github.com/2606156052/pixel-building-pipeline.git ~/.claude/skills/pixel-building-pipeline
```

### 环境依赖

- **Python 3.9+** 及 `pillow`、`numpy`：
  ```bash
  pip install pillow numpy
  ```
- **Aseprite CLI**（需在 `PATH` 中可直接调用 `aseprite`，或运行时通过 `--aseprite-bin` 指定路径），用于自动拼装并校验 `.aseprite` 文件。
- **可选（生图概念参考）**：支持用户自行接入任意已配置的生图 API / CLI / MCP 工具 / 本地 ComfyUI（凭据仅从用户本地环境变量读取，本仓库不绑定任何厂商，也不含任何 API Key）；若仅使用真实照片参考，可直接跳过生图步骤。

---

## 给 Agent 下达指令示例

安装后，直接用自然语言告诉 Agent 你的像素规格、风格参考图与建筑主题即可：

> 「请按 `pixel-building-pipeline` 技能帮我制作一栋三层街边旧书店+公寓。我的主角高度是 48 px，地图按 16 px 瓦片网格对齐，风格参考 `refs/style_ref.png`，最终交付可编辑的分层 `.aseprite` 文件和透明 PNG。」

也可以直接提供你自己的角色精灵图让 Agent 自动定标：

> 「按 `pixel-building-pipeline` 流程，先测量 `assets/hero.png` 的人物像素尺寸，采用自由 1 px 网格，帮我制作两栋风格统一但造型不同的建筑（复古面包店 + 自助洗衣房）以及独立模块库。」

---

## 自定义像素规格说明

整套流程不锁死任何画布或人物像素尺寸。使用 [`scripts/calc_scale_spec.py`](./scripts/calc_scale_spec.py)（或直接编辑 [`resources/scale_spec.example.json`](./resources/scale_spec.example.json)）即可一键换算任意游戏的建筑像素规范：

```bash
# 示例 A：32 px 复古主角 + 16 px 瓦片网格（二层建筑）
python3 scripts/calc_scale_spec.py --char-height 32 --tile-grid 16 --stories 2 --out scale_spec.json

# 示例 B：64 px 中精度主角 + 16 px 瓦片网格（三层建筑）
python3 scripts/calc_scale_spec.py --char-height 64 --tile-grid 16 --stories 3 --out scale_spec.json

# 示例 C：直接读取你游戏的人物 PNG 自动测量包围盒定标
python3 scripts/calc_scale_spec.py --char-sprite path/to/hero.png --tile-grid 1 --stories 3 --out scale_spec.json
```

### 常见分辨率档位速查表

| 精度档位 | 人物高度（`H_char`） | 瓦片网格 | 1F 层高 | 2F 层高 | 1F 最小门高 | 描边 / 拼缝 |
|---|---:|---:|---:|---:|---:|---|
| **复古紧凑风** | `32 px` | `16 px` | `64 px` | `48 px` | `34 px` | `1 px / 1 px` |
| **经典独立游戏** | `48 px` | `16 px` | `96 px` | `80 px` | `51 px` | `1 px / 1 px` |
| **中精度像素** | `64 px` | `16 px` | `128 px` | `112 px` | `68 px` | `1 px / 1 px` |
| **高精细写实风** *（封面示例）* | `104 px` | `1 px`（自由像素） | `194–196 px` | `172–176 px` | `112 px` | `1–2 px / 1 px` |

---

## 内置脚本与自动化质量闸门

[`scripts/`](./scripts/) 目录下的全部工具均可独立命令行调用，方便 Agent 循环自检或接入自动化构建：

| 脚本 | 作用 | 调用示例 |
|---|---|---|
| [`calc_scale_spec.py`](./scripts/calc_scale_spec.py) | 根据 `--char-height` 或 `--char-sprite` 与 `--tile-grid` 生成自定义 `scale_spec.json` | `python3 scripts/calc_scale_spec.py --char-height 48 --tile-grid 16 --out scale_spec.json` |
| [`validate_blueprint.py`](./scripts/validate_blueprint.py) | 闸门 1：校验画布边界、瓦片网格整除对齐、调色板色阶、同 z 层零碰撞与 1F 门高通行余量 | `python3 scripts/validate_blueprint.py blueprint.json --scale-spec scale_spec.json` |
| [`pixel_engine.py`](./scripts/pixel_engine.py) | 可复用的 Python 像素绘图引擎（`Palette` + `PixelCanvas`），强制锁色板、零抗锯齿，内置多套清晰像素字体 | 由各模块生成脚本直接 `import` |
| [`build_aseprite_pack.py`](./scripts/build_aseprite_pack.py) | 调用 Aseprite CLI 自动组装 9 图层组场景 `.aseprite` 与 5 类别模块库 `.aseprite`，并直出透明底、比例对照与可选 `Nx` 近邻放大预览图 | `python3 scripts/build_aseprite_pack.py --blueprint blueprint.json --modules-dir modules/ --out-dir out/ --export-scales 2 4` |
| [`verify_pixel_pack.py`](./scripts/verify_pixel_pack.py) | 闸门 2A：校验模块尺寸 `W×H`、100% 调色板合规、0 纯黑、0 半透明抗锯齿、孤立像素率及 Aseprite CLI 实测重导出 | `python3 scripts/verify_pixel_pack.py --modules-dir modules/ --blueprint blueprint.json --aseprite out/*.aseprite` |
| [`verify_color_harmony.py`](./scripts/verify_color_harmony.py) | 闸门 2B：对比参考图检验感知鲜艳度（$M$）、彩度（$C^*$）、明度跨度与局部微对比度（$\Delta E$ / $|\Delta L^*|$），防止成品偏鲜艳发硬 | `python3 scripts/verify_color_harmony.py --ref ref1.png ref2.png --check out/scene_*_transparent.png` |

---

## 可编辑 Aseprite 分层结构

每栋成品建筑都会交付两份内置锁定调色板的 `.aseprite` 工程文件：

1. **`scene_<id>.aseprite`（完整组装场景）** —— 从底到顶共 9 个可独立开关的图层组：
   - `00_Ref_ChromaBG` *（参考绿幕层，一键隐藏即可导出引擎透明素材）*
   - `01_BG_Structure` *（退进侧巷墙与背板）*
   - `02_Walls` *（1F–4F 主体墙面，每层独立命名）*
   - `03_Windows_Doors` *（店铺透视橱窗、大门、推拉窗、百叶窗）*
   - `04_Cast_Shadows` *（独立可开关的雨棚/阳台投影与地面接触阴影）*
   - `05_Awnings_Roofs` *（雨棚、挑檐、波纹铁皮屋檐、女儿墙）*
   - `06_Railings_Balconies` *（悬挑阳台、窗护栏、外挂消防梯/楼梯）*
   - `07_Props_Details` *（空调外机、招牌灯箱、贩卖机、电表管道、街边小物）*
   - `08_Ref_Scale_Character` *（可选的人物比例参考层，未提供角色图时自动省略）*
2. **`kit_<id>_modules.aseprite`（模块化部件库）** —— 按 `01_Walls`、`02_Windows_Doors`、`03_Awnings_Roofs`、`04_Railings_Balconies`、`05_Props` 分为 5 大图层组、所有单部件独立成层且互不重叠，方便美术跨建筑自由拖拽拼装新街景。

---

## 仓库目录结构

```text
pixel-building-pipeline/
├── SKILL.md                                # Agent Skills 标准主入口（YAML 头 + 5 阶段执行手册）
├── README.md                               # 英文完整说明文档
├── README.zh-CN.md                         # 中文完整说明文档
├── LICENSE                                 # MIT 开源协议
├── docs/
│   └── showcase_3_buildings.png            # 使用本工作流生成的三栋原创建筑效果展示
├── references/
│   ├── style_and_pixel_laws.md             # 参数化比例系数、多档预设与去 AI 味像素法则
│   ├── blueprint_schema.md                 # 模块化蓝图 JSON 结构与 z 层堆叠规范
│   ├── aseprite_layer_spec.md              # 9 组场景工程与 5 组模块库 Aseprite 规范
│   ├── color_harmony_calibration.md        # 感知色彩鲜艳度诊断与语义材质/内接缝柔化方案
│   └── palette_46.json                     # 默认 46 色暮光街景调色板预设（可随时替换为自定义色盘）
├── scripts/
│   ├── calc_scale_spec.py                  # 自定义像素规格计算器（人物高 / 人物图 -> scale_spec.json）
│   ├── validate_blueprint.py               # 蓝图几何、瓦片对齐与门高通行校验器
│   ├── pixel_engine.py                     # 锁色板、零抗锯齿 1:1 Python 像素绘图引擎
│   ├── build_aseprite_pack.py              # Aseprite CLI 批量分层打包与多倍率 PNG 导出器
│   ├── verify_pixel_pack.py                # 像素合规性与 Aseprite CLI 重导出自动质检脚本
│   └── verify_color_harmony.py             # 对比参考图的感知色彩鲜艳度与微对比度校验脚本
└── resources/
    ├── scale_spec.example.json             # 可手动编辑的自定义像素规格模板
    ├── example_blueprint.json              # 完整的 28 模块校验通过示例蓝图
    └── ref_character_native_103px.png      # 示例 57×104 人物比例剪影
```

---

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
