# AI 模型渲染工作台

一个自包含的 AI 模型渲染五步向导：选择场景 → 上传底图 → 选择类型并输入提示词 → 选择模式 → 风格/模型/尺寸/张数并渲染。

仓库自带全部界面图片和示例图片，统一存放在 `app/public/assets/`。所有引用均指向本仓库自身路径，不引用外部图床或第三方站点。仓库不包含账号体系、会员校验、配额接口、模型权重或大型安装包。

## 给 Muse 助手的入口

可直接复用的模板、模型 ID、场景/模式/风格清单和提示词配方位于 `templates/` 与 `app/public/scenes.json`。

## 模板库

- `templates/template_library.json`：1376 条完整 template 数据，每条含 `id`、`title`、`catalogs`、`prompt`、分辨率/比例、宽高、浏览量、更新时间与仓库内图片路径。
- `templates/template_library_summary.json`：条目数、分类统计、室内相关统计、图片数量与逐条核对结果。
- `templates/template_library_audit.json`：源页面与导出数据的一一对应审计结果（题目、提示词、图片均 0 差异）。
- `template_library/index.html`：自带搜索和分类筛选的模板查看器；直接打开即可，图片与 JSON 均来自本仓库。
- `template_library/images/`：2099 张优化后的 WebP 图片，最大边 1280px，质量 78。

分类中的 `室内装修` 为 53 条；标题或分类含 `室内` 为 491 条；标题、分类或提示词任一含 `室内` 为 625 条。

## 启动

```powershell
# 可选：先启动你自己的 ComfyUI，并告诉本服务位置
#    $env:AIRENDER_COMFY_URL = 'http://127.0.0.1:8188'
#    $env:AIRENDER_COMFY_DIR = '<ComfyUI 安装目录>'

$env:AIRENDER_PORT = '8766'
python '.\app\server.py'
```

打开 `http://127.0.0.1:8766`。未启动 ComfyUI 时使用内置确定性渲染器；启动 ComfyUI 后优先走真实 AI 出图。

## 模型

- 出图：`MiniMax H3 Image · 12GB稳定版`（ComfyUI GGUF Q3_K_M，6 步蒸馏，默认）。
- 重绘：`Qwen Image 2.1 · 真重绘`（int8 convrot，20 步，denoise 0.86）。
- 6 个 Magpie 提示词模型：先把风格与描述改写成高质量英文渲染提示词，再交给 MiniMax 重绘。

分辨率默认 `4MP测试`，最终出图选 `16MP最终`。

## 目录结构

- `app/`：服务端、前端、验证脚本与仓库内图片资源。
- `templates/`：Muse 可读取的 JSON/Markdown 模板与 1376 条模板库数据。
- `template_library/`：模板查看器与仓库内图片资源。
- `docs/TECHNICAL_REPORT.md`：实现与验证报告。

## 环境变量

- `AIRENDER_PORT`：默认 8766
- `AIRENDER_COMFY_URL`：默认 `http://127.0.0.1:8188`
- `AIRENDER_COMFY_DIR`：ComfyUI 安装目录
- `AIRENDER_COMFY_CKPT`：可选 checkpoint
- `AIRENDER_MAGPIE_URL`：默认 `http://127.0.0.1:3425/v1`
- `AIRENDER_MAGPIE_KEY`：Magpie API Key；不填则隐藏 Magpie 模型项，不写入任何文件

生成次数只由自身状态文件累计，不设上限，不校验会员。
