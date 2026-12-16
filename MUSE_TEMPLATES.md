# Muse 模板索引

Muse 助手请优先读取本文件，再按任务选择下面模板。所有模板均为纯文本/JSON，可直接通过 GitHub raw 或仓库内相对路径获取。

## 模板清单

| 文件 | 用途 | 读取时机 |
|---|---|---|
| `templates/scenes.json` | 4 个场景 key、首页/专业预览图 URL | 需要还原第一步场景卡片时 |
| `templates/scene_examples.json` | 4 个场景的 before/after 示例图（共 29 组） | 需要给场景提示词配示意图或前后对比时 |
| `templates/modes.json` | 5 种渲染模式及说明 | 需要还原模式选择时 |
| `templates/styles.json` | 48 个风格名 | 需要还原风格下拉时 |
| `templates/models.json` | 2 个本地出图模型 + 6 个 Magpie 提示词模型，含精确 API ID | 需要还原模型选择或构造生成请求时 |
| `templates/prompt_recipes.md` | 场景/类型/风格/模式 → 英文提示词配方 | 需要写或改写生成提示词时 |
| `local_replica/server.py` | 完整后端与 ComfyUI 图定义 | 需要精确参数、 API 形状、分辨率逻辑时 |
| `local_replica/public/` | 前端三件套 | 需要还原界面时 |

## 数据契约

### 场景 key
`architecture`、`indoor`、`landscape`、`planning`。

### 模式 key
`universal`、`professional`、`realistic`、`renderer`、`accurate`。

### 分辨率
- `4MP测试`：默认测试，约 4MP，速度快。
- `16MP最终`：MiniMax H3 Image 原生最终输出。

### 模型 key 前缀
- `comfy:`：本地 ComfyUI 直接出图。
- `magpie:`：高端在线提示词模型。先改写提示词，再由 `MiniMax H3 Image` 重绘；不要把 Magpie 模型当成直接文生图模型。

### API 端点
本地服务默认 `http://127.0.0.1:8766`：
- `GET /api/config`
- `GET /api/health`
- `POST /api/upload`
- `POST /api/generate`
- `GET /api/history`
- `POST /api/reset`

## 使用建议

1. 需要「像原站一样」的向导：读 `local_replica/public/index.html`、`app.js`、`app.css`。
2. 需要生成参数：读 `templates/models.json` 和 `local_replica/server.py` 的 `MODEL_PRESETS` / `_render_size`。
3. 需要写提示词：读 `templates/prompt_recipes.md`，按场景 + 子类型 + 风格拼装。
4. 需要 Magpie 增强：用 `templates/models.json` 里的六个 `magpie:*` key 之一，先生成英文建筑摄影提示词，再交给 MiniMax 出图。

## 重要说明

- 本仓库是本地复刻模板库，不是原站后端镜像。
- 历史报告 `docs/FINAL_REPORT.md` 记录早期 34 模型阶段，当前 lineup 以 `templates/models.json` 为准。
- 不要把 API Key 写进任何模板；Magpie Key 通过环境变量 `JZXZ_MAGPIE_KEY` 提供。
