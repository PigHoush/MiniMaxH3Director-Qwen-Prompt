# MiniMax H3 Director (Qwen Prompt) — 更新日志

> 基于 MiniMax H3 Director 导演台 fork，整合本地 Qwen3.8-27B-VL GGUF 提示词优化器。

---

## docs — 2026-12-23（README 补徽章、补 LICENSE、补版本段）

- 徽章 4 个（ComfyUI Director fork · Qwen3.8-27B-VL · minimax-h3 · MIT）。
- 新增 MIT `LICENSE`（`Copyright (c) 2026 PigHoush`，覆盖本仓新增的 Qwen 优化部分；上游导演台按其自身声明执行）——本仓此前没有 LICENSE 文件。
- README 补版本段（v1.1.5 当前能力）与许可段。
- About 简介补「多段分镜、素材面板、T2I/IMG_EDIT 图片模式」；补 topics（comfyui / comfyui-node / minimax-h3 / qwen / video-generation / storyboard / local-llm）。
- 界面截图暂缺：clone 下来的仓不含 `python/` 与 `ComfyUI/main.py`，起不来就拍不了；仓内那张 `docs/screenshot.png` 画的是上游导演台本体、看不到本 fork 的优化入口，不采用。代码与版本号不动。
## v1.1.5 — 2026-11-25（从源工程 v2.2.0 最小后端补缺：接入 T2I / IMG_EDIT 图片模式与 H3-Image 出图节点）

### 背景
- 源工程 `E:\MiniMaxH3-Prompt-Optimizer`（v2.2.0）相对本工程多出两类组件：图片任务写作规则（T2I 纯文生图 / IMG_EDIT 图片编辑）与 `ComfyUI_H3ImageRenderer` 云端出图节点。
- 本工程持有源版没有、且不可回退的本轮定制：mmproj 同目录优先匹配、相对目录锚定 ROOT 并 resolve 绝对路径、llama_cpp 0.4.6 handler 参数名适配、ABL 默认档、导演台 fork 前端。本轮按最小侵入（方案 A，方向 源→目标）只补缺后端/引擎/节点，不整目录覆盖、不替换前端面板。

### 处理
- **图片规则模块**：从源拷贝 `engine/image_prompts.py`（6.60KB，MiniMax-H3-Image 官方提示词写作规则，纯标准库 `re`，无第三方依赖）。
- **引擎 `engine/h3_prompt_optimizer.py`**：
  - `TASKS` 增补 `T2I`、`IMG_EDIT`；`TASK_ALIASES` 增补图片别名（`T2IMG/TEXT2IMAGE/T2IMAGE→T2I`，`EDIT/IMGEDIT/I2I/IMAGE_EDIT/EDIT_IMAGE→IMG_EDIT`）；新增 `IMAGE_TASKS = {"T2I", "IMG_EDIT"}`。
  - 新增 `_patch_image_system_prompt(mod)`：包裹 vendor 原 `_system_prompt`，`T2I` 走 `build_t2i_system_prompt`、`IMG_EDIT` 走 `build_edit_system_prompt`，其余任务回退原视频六段式；`load_optimizer` 在 junction 安全扫描后调用该补丁。
  - 保留本轮既有修复：`_matching` 同目录 mmproj 优先、ROOT 锚定 resolve、mmproj 保留逻辑均未改动。改前备份 `h3_prompt_optimizer.py.bak-20261125-1810`。
- **后端节点 `ComfyUI_H3PromptOptimizer/nodes.py`**：`TASKS` 白名单同步图片两项（节点下拉、任务选择节点、HTTP 校验共用此常量）；HTTP `/h3_optimize` 别名映射补图片任务；`H3TaskPicker.HINTS` 补 T2I / IMG_EDIT 提示文案。改前备份 `nodes.py.bak-20261125-1820`。
- **出图节点**：整目录拷贝源 `ComfyUI_H3ImageRenderer/`（`__init__.py` + `nodes.py`，6.0KB）到本工程 `ComfyUI/custom_nodes/`；依赖仅 torch / PIL / numpy（本环境齐全），注册键 `MiniMaxH3ImageRenderer`（显示名「MiniMax H3 出图」），与现有 `H3PromptOptimizer` / `H3ModelPicker` / `H3TaskPicker` 键名不冲突。

### 校验
- **静态编译（通过）**：便携 Python 3.12.10 `py_compile` 引擎、`image_prompts.py`、出图节点 `nodes.py`、后端节点 `nodes.py`，全部 `rc=0`。
- **CLI 系统提示词路由（通过）**：`--show-system` 下 T2I 输出 MiniMax-H3-Image text-to-image 规则、IMG_EDIT 输出 editing 规则；回归 I2VA 仍走原视频六段式（三段式字段、`<d>` 对话格式不变），证明补丁只作用于图片任务、视频分支隔离正确。
- **重启探活（通过）**：以 `ComfyUI/` 为工作目录、便携 `python\python.exe main.py --listen 127.0.0.1 --port 8200 --use-sage-attention` 重启；8200 正常监听，`GET /h3_models` 返回 3 个主模型（27B-ABL + UD Q2/Q3）；启动 err 日志无 `Error` / `Traceback` / `ImportError`，新出图节点被 ComfyUI 识别加载。
- **HTTP T2I 端到端（通过）**：`POST /h3_optimize` 传 `task=T2I`、`max_tokens=512`，返回 503 字符简体中文提示词，含整体布局、主体姿态、材质光线与负空间描述，结尾为无文字声明，未套视频三段式，无 500。

### 遗留与备注
- **前端入口未补**：导演台前端权威模式清单为视频 7 项（t2v/i2v/fl2v/r2v/v2v/mixed 等），无 T2I / IMG_EDIT 入口；本轮仅在引擎/后端/节点层支持图片模式，前端是否补入口待确认。
- **IMG_EDIT 出词未在 HTTP 实测**：CLI 仅验证 system prompt 路由到编辑规则；真实改图出词需带参考图，本轮未跑。出图节点直连 MiniMax 云端 API（`/v1/images/generations`、`/v1/images/edits`），鉴权优先节点填写、其次环境变量 `MINIMAX_API_KEY`；本轮未跑真实云端出图。
- **源面板优化器节点未搬**：源 `ComfyUI_MiniMaxH3PromptOptimizer`（含独立素材面板 `web/js/h3_prompt_optimizer.js`）本轮未同步；两侧 MAPPINGS 键名不同，将来并存不冲突。

### 改动文件
| 文件 | 改动 |
|------|------|
| `engine/image_prompts.py` | 新增，T2I / IMG_EDIT 官方写作规则（纯标准库） |
| `engine/h3_prompt_optimizer.py` | TASKS/别名/IMAGE_TASKS 增补；`_patch_image_system_prompt` 与 `load_optimizer` 接入 |
| `ComfyUI/custom_nodes/ComfyUI_H3PromptOptimizer/nodes.py` | 白名单同步图片两项；HTTP 别名映射；任务提示文案 |
| `ComfyUI/custom_nodes/ComfyUI_H3ImageRenderer/` | 新增出图节点目录（`__init__.py` + `nodes.py`） |

---

## v1.1.4 — 2026-11-25（27B-Abliterated 整对落地独立目录；修复通用名 mmproj 被错配到 UD 投影）

### 背景
- 前序 Chat 27B-Abliterated 仅临时指向 D 盘 Chat Studio 目录测试，跨工程绝对路径，未独立。
- 复制进 `engine/models/Q38-27B-ABL/` 后，配套投影文件名是通用名 `mmproj-model-bf16.gguf`，引擎按家族/尺寸身份解析不出，自动匹配落空后兜底错配成 UD 档 `mmproj-Qwen3.8-27B-F16.gguf`；跨版本 mmproj 与版权重不能互换。

### 处理
- **整对复制**：主模型 `Qwen3.8-27B-abliterated-Q3_K_XL.gguf`（12.41GB）+ 投影 `mmproj-model-bf16.gguf`（0.87GB）从 Chat Studio 复制到 `engine/models/Q38-27B-ABL/`，robocopy 0 失败；gguf 头部校验主模型 866 张量（arch=qwen35）、投影 334 张量（arch=clip），文件未损坏。
- **匹配修复**：`engine/h3_prompt_optimizer.py` 覆写层 `_matching` 增加同目录优先——与主模型同一父目录存在 mmproj 时直接采用，不再走家族/尺寸打分；改前备份 `h3_prompt_optimizer.py.bak-20261125-1740`。UD 两档同目录投影配对行为不变。

### 校验
- 引擎扫描 `--models`：新档命中 `Q38-27B-ABL/mmproj-model-bf16.gguf`；UD Q2/Q3 仍命中 `Q38-27B-G-UD/mmproj-Qwen3.8-27B-F16.gguf`，未误伤。
- **CLI 新档（通过）**：I2VA 江南庭院样张，38.6s / 754 字符三段式，简体中文正常，描述与参考图一致；加载路径均为本工程本地副本。
- **HTTP 新档端到端（通过）**：`POST /h3_optimize` 传新档完整相对路径，I2VA 683 字符三段式，中文正常、画面描述与参考图一致，无 500、无 mtmd 失败。
- **HTTP 默认 UD 回归（通过）**：T2VA 纯文本 789 字符三段式，无 500；`GET /h3_models` 返回 3 个主模型，启动 err 日志为空。
- **HTTP 默认档（通过，已切 ABL）**：请求不带 model 字段（模拟导演台面板），T2VA 779 字符三段式，走 config 默认 ABL 整对，中文正常、无 500；末尾在 `max_tokens=512` 下截断（长度限制，config 默认 4096）。

### 遗留与备注
- 默认档已由 UD Q3 切到 27B-ABL：`config.json` 的 `local_model`/`local_mmproj` 指向 `Q38-27B-ABL` 整对；UD 两档仍可在优化器/选模型节点下拉手动选用。导演台面板不带 model 字段时即走此默认档。
- 9B-Abliterated 英文漂移结论不变，未接入；`find_slot: non-consecutive token position` 提示仍在，不影响出词。
- 0.3.40 回滚备份目录与 0.4.6 wheel 已按确认删除；当前仅保留 site-packages 内 0.4.6+cu130 运行时，`engine/备份`、`engine/下载` 暂存目录已一并清除。如需回滚 0.3.40，需从 JamePeng release 重新取 cp312 wheel 安装（v1.1.3 段所述备份/README 已不存在）。

### 改动文件
| 文件 | 改动 |
|------|------|
| `engine/models/Q38-27B-ABL/` | 新增 27B-Abliterated 整对（主模型 + bf16 投影），独立目录 |
| `engine/h3_prompt_optimizer.py` | `_matching` 同目录 mmproj 优先 |
| `engine/config.json` | 默认 `local_model`/`local_mmproj` 由 UD Q3 整对切到 27B-ABL 整对 |

---

## v1.1.3 — 2026-11-25（llama_cpp 0.3.40 → 0.4.6+cu130，打通 Chat 视觉档接入）

### 背景
- **现象**：Chat Studio 两份视觉档（`Qwen3.5-9B-Abliterated`、`Qwen3.8-27B-Abliterated`）在本工程 llama_cpp 0.3.40 下 `mtmd_init_from_file` 加载失败（`Failed to load mtmd context`），同文件在 Chat 侧 0.4.6+cu130 可跑；本工程现有 `3.8-27B-UD` 旧格式 mmproj 在 0.3.40 下可正常读图。
- **根因**：mmproj 投影格式代际与 0.3.40 底层 mtmd 不兼容；0.4.x 将 handler 构造参数由 `clip_model_path` 改为 `mmproj_path`，并把 CUDA 后端打包进 `llama_cpp/lib/ggml-cuda.dll`。

### 处理
- **备份回滚素材**：0.3.40 的 `llama_cpp` 目录与 dist-info 打包到 `engine/备份/llama-cpp-0.3.40-20261125/`，附回滚说明与 0.3.40 cp312 wheel 直链；记录当时 numpy 1.26.4 / torch 2.9.1+cu130 / gguf 0.17.1 版本。
- **隔离安装**：从 JamePeng release 下载 `0.4.6+cu130-cp312-cp312-win_amd64.whl`（178.7MB），`pip install --no-deps --force-reinstall` 安装，未连带改动 numpy/torch/gguf。
- **代码适配**：`vendor/.../prompt_optimizer.py` handler 构造参数 `clip_model_path` → `mmproj_path`（0.4.6 基类签名）；改前备份 `prompt_optimizer.py.bak-20261125-1710`。

### 校验
- 导入冒烟：`llama_cpp 0.4.6+cu130`，lib 路径正确；numpy 1.26.4 / torch 2.9.1 / gguf 0.17.1 均未变；`py_compile` 三个后端文件 rc=0。
- **UD 旧档回归（通过）**：CLI t2v 25.8s 出 487 字符三段式；HTTP `POST /h3_optimize` t2v 37.3s 出 764 字符三段式，简体中文 + 固定字段英文，无 500、无崩溃。
- **Chat 9B-Abliterated（加载通过，不建议用于中文）**：mtmd 加载成功、读图出词 21.8s，但自然语言整体英文漂移，中文遵循度不足。
- **Chat 27B-Abliterated（通过，可接入）**：mtmd 加载成功、读图出词 40.6s 746 字符三段式，简体中文正常，画面描述与参考图一致。
- 启动日志：两套路由注册成功，`GET /h3_models` 返回 2 个 UD 主模型，无模型路径/llama 报错。

### 遗留与备注
- 9B 英文漂移未解决；27B 末尾音乐段在 `max_tokens=512` 下被截断（属长度限制，非崩溃）。
- 两档均出现 `find_slot: non-consecutive token position` 提示，暂不影响出词，后续观察。
- Chat 档本次为临时指向测试；若长期使用，建议整对复制进 `engine/models/` 独立目录，不锁跨工程绝对路径。
- 回滚方式与素材见 `engine/备份/llama-cpp-0.3.40-20261125/README-回滚说明.txt`。

### 改动文件
| 文件 | 改动 |
|------|------|
| `engine/vendor/Goohai-MiniMax-H3_Integration/prompt_optimizer.py` | handler 参数名 `clip_model_path` → `mmproj_path` |
| `python/Lib/site-packages/llama_cpp*` | 0.3.40 → 0.4.6+cu130（--no-deps，依赖未变） |

---

## v1.1.2 — 2026-11-25（ComfyUI 模型 junction 由失效 D 盘切到 E 盘实际目录）

### 变更
- **现象**：`ComfyUI\models` 为目录联接，原指向 `D:\ComfyUI-MiniMaxH3Director\ComfyUI\models`，该 D 盘目录已不存在（空挂）；扩散模型实际靠 `extra_model_paths.yaml` 的 E 盘路径生效。
- **处理**：停用旧联接（rmdir 仅移除链接、不删除目标内容），重建 junction 指向 `E:\ComfyUI-MiniMaxH3Director\ComfyUI\models`（27 个子目录，diffusion_models 3、vae 3、loras 17）。`extra_model_paths.yaml` 本就指向 E 盘，未改动。
- **校验**：通过本工程 `ComfyUI\models` 路径可列出 E 盘 27 个子目录并抽查模型文件；8200 实例重启无模型路径报错、两套路由注册成功；`GET /h3_models` 返回 2 个 Qwen 主模型。

### 改动
| 项 | 说明 |
|---|---|
| `ComfyUI\models` junction | 目标 `D:\ComfyUI-MiniMaxH3Director\ComfyUI\models` → `E:\ComfyUI-MiniMaxH3Director\ComfyUI\models` |
| `extra_model_paths.yaml` | 未改动（原即 E 盘路径） |

---

## v1.1.1 — 2026-11-25（修复 Qwen 优化按钮无反应，任务下拉对齐导演台 i2v/t2v 口径）

### 缺陷修复
- **现象**：提示词框上方「✨ 优化」按钮点击后出不来结果；任务下拉含导演台不识别的 `l2v`、`hybrid`，缺 `v2v`/`rv2v`/`mixed`。
- **根因**：
  1. 引擎扫描模型目录时把相对路径直接入记录，而 mmproj 映射按绝对路径查键，键类型不一致导致 `mmproj_candidates=[]`，`_selected_mmproj` 抛「未找到匹配 mmproj」，`/h3_optimize` 返回 500。
  2. `/h3_models` 模型根目录 `parents[2]` 少一级，指向不存在的 `ComfyUI\engine\models`，模型下拉拉空。
  3. `_scan_models` 的相对模型目录锚定进程 cwd（ComfyUI 启动目录），未锚定 `engine` 目录；引擎 `run()` 在未显式传 mmproj 时把 config 已配的 `local_mmproj` 清空。
- **处理**：
  - `engine/h3_prompt_optimizer.py`：相对模型目录锚定 `ROOT` 并 resolve 为绝对路径，保证扫描记录 path 与映射键一致；未显式传 mmproj 时保留 config 配置，不再清空。
  - `ComfyUI_H3PromptOptimizer/nodes.py`：`/h3_models` 路径改 `parents[3]`；`_scan_models` 相对目录锚定 `ENGINE_DIR`；HTTP 任务映射补全 `V2V/RV2V→REF2VA`、`MIXED→T2VA`。
  - 前端三处下拉（全局/分段/batch）改为导演台 7 项：`t2v/i2v/fl2v/r2v/v2v/rv2v/mixed`，标签格式对齐 `key — 中文(英文)`；batch 模式同步映射剔除旧 `hybrid/l2v` 归类，空文本引导提示同步更新。
- **校验**：`py_compile` 两个后端文件 rc=0；`node --check` 两个 JS rc=0；8200 实例启动无节点报错、两套路由注册成功；`GET /h3_models` 返回 2 个主模型；`POST /h3_optimize` 实测 t2v 返回三段式规范提示词、rv2v 返回 REF2VA 六段式，均不再 500。

### 改动文件
| 文件 | 改动 |
|------|------|
| `engine/h3_prompt_optimizer.py` | 模型目录 resolve 绝对路径；保留 config mmproj |
| `ComfyUI/custom_nodes/ComfyUI_H3PromptOptimizer/nodes.py` | 模型根目录层级修正；扫描锚定 ENGINE_DIR；任务映射补全 |
| `web/js/minimax_timeline.js` | 全局/分段任务下拉对齐导演台 7 项 |
| `web/js/minimax_image_batch.js` | batch 任务下拉、模式同步映射、空文本提示对齐 7 项 |

---

## v1.1.0 — 2026-11-09

### 修复

**时长控制**
之前用导演台做短剧，每段提示词要自己判断写多少字、动作描述多长，经常出现提示词写多了结果视频时长不够、或者写少了画面空。Qwen 优化器虽然能把提示词润色成 H3 规范格式，但生成出来的内容跟导演台设定的秒数完全没关系——前端三处调用（全局/分段/batch）都漏传了 duration 参数，Qwen 不知道这段要几秒，自然写出来的节奏不对。现在三处都自动取当前片段的秒数传给引擎，Qwen 在 system prompt 里拿到 `duration=X.Xs`，生成的提示词会严格控制在这个时长内能演完的信息量。

**实时预览**
导演台本身有实时采样预览功能，但之前 `needsLiveSamplePanel()` 方法里写死了只对 fl2v、v2v、mv2v 等少数模式显示预览面板。平时做短剧主要用 t2v 和 i2v，结果点了"实时预览"按钮后后端一直在推帧数据（websocket 事件都发出来了），前端面板却不渲染，白等半天看不到画面。改成只要开了开关就显示面板，所有视频模式都能看到采样过程。

### 改动文件
| 文件 | 改动 |
|------|------|
| `web/js/minimax_timeline.js` | 两处 fetch 加 duration（分段取 `selectedSegIndex.durationSec`，全局取 `timeline.durationSec`）；`needsLiveSamplePanel()` 改为开了开关就返回 true（image batch 除外） |
| `web/js/minimax_image_batch.js` | batch fetch 加 duration（取 `seg.durationSec`） |
| `__init__.py` | 节点显示名统一为 `MiniMaxH3Director-Qwen-Prompt` |
| `启动.bat` | 加 `--auto-launch`，启动完自动开浏览器 |
| 文件夹 | `ComfyUI_MiniMaxH3_Director_Pro` → `ComfyUI_MiniMaxH3Director_QwenPrompt`，节点底部标签同步 |

---

## v1.0.0 — 2026-11-09

### 目录结构
```
D:\MiniMaxH3Director-Qwen-Prompt\
├── ComfyUI\
│   ├── main.py
│   ├── models\                    ← junction → D:\ComfyUI-MiniMaxH3Director\ComfyUI\models
│   └── custom_nodes\
│       ├── ComfyUI_MiniMaxH3Director_QwenPrompt\   ← 导演台 fork
│       │   ├── __init__.py
│       │   └── web\js\
│       │       ├── minimax_timeline.js
│       │       └── minimax_image_batch.js
│       └── ComfyUI_H3PromptOptimizer\       ← Qwen 优化节点
│           └── nodes.py
├── engine\
│   ├── h3_prompt_optimizer.py     ← Qwen 引擎（子进程）
│   ├── config.json
│   └── models\Q38-27B-G-UD\
│       ├── Qwen3.8-27B-UD-Q2_K_XL.gguf   (9.9G, 快)
│       ├── Qwen3.8-27B-UD-Q3_K_XL.gguf   (12.5G, 准)
│       └── mmproj-Qwen3.8-27B-F16.gguf   (0.9G, 视觉投影)
├── python\
└── 启动MiniMaxH3Director-Qwen-Prompto.bat
```

### 为什么做这个 fork

原来写提示词要在导演台和外部 LLM 之间来回复制粘贴，参考图还要手动描述，做一段分镜切好几个窗口。导演台自带的 LLM 增强又依赖外部 API 不好用。所以 fork 出来直接把本地 Qwen3.8-27B-VL 整合进去：本地跑不花钱、子进程跑完释放显存不抢 GPU、参考图直接喂给视觉模型真的看得懂、任务模式自动跟随导演台。

### 新增功能

**Qwen 优化控件栏**
加在三处提示词框正上方——全局提示词、每个分段的提示词、batch 面板。横排一排控件，不占额外高度：
- 模型下拉：自动扫描 `engine\models\` 下所有 .gguf 文件，以后加新模型直接丢文件夹里就行，不用改代码
- 任务下拉：自动跟随导演台当前模式填好，也可以手动改成别的
- ✨优化：一键调用，把当前提示词润色成 H3 规范格式
- ↩复原：不满意一键退回原文
- ✕取消：生成到一半不想等了直接中断

**参考素材感知**
- 导演台挂的参考图自动截出来转 base64 喂给 Qwen 的视觉模块，优化时会参考图里的人物/场景/构图
- 参考视频和音频虽然不能直接"看"，但文件名会作为上下文传给 Qwen，让它知道这段参考的是什么
- 空提示词也能优化——根据任务模式自动生成一段，不用先写个开头

### 改动文件
| 文件 | 改动 |
|------|------|
| `__init__.py` | 注册 `/h3_optimize` 和 `/h3_models` 路由；节点显示名 |
| `web/js/minimax_timeline.js` | 全局+每段提示词框上方插入 Qwen 控件栏；收集参考图转 base64 |
| `web/js/minimax_image_batch.js` | batch 面板同样插入控件栏；参考图传递 |
| `custom_nodes/ComfyUI_H3PromptOptimizer/nodes.py` | `/h3_optimize` 接收 prompt/task/model/duration/images，调引擎子进程；`/h3_models` 扫描模型目录 |
| `engine/h3_prompt_optimizer.py` | Qwen 推理引擎，子进程启动 llama.cpp 加载 GGUF，生成完退出 |
