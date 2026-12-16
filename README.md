# AI 模型渲染工作台

一个自包含的 AI 模型渲染五步向导：选择场景 → 上传底图 → 选择类型并输入提示词 → 选择模式 → 风格/模型/尺寸/张数并渲染。

仓库自带全部界面图片和示例图片，统一存放在 `app/public/assets/`。所有引用均指向本仓库自身路径，不引用外部图床或第三方站点。仓库不包含账号体系、会员校验、配额接口、模型权重或大型安装包。

## 给 Muse 助手的入口

请先读取 [`MUSE_TEMPLATES.md`](MUSE_TEMPLATES.md)。该文件列出所有可直接复用的模板、模型 ID、场景/模式/风格清单和调用约定。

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
- `templates/`：Muse 可读取的 JSON/Markdown 模板。
- `docs/TECHNICAL_REPORT.md`：实现与验证报告。

## 环境变量

- `AIRENDER_PORT`：默认 8766
- `AIRENDER_COMFY_URL`：默认 `http://127.0.0.1:8188`
- `AIRENDER_COMFY_DIR`：ComfyUI 安装目录
- `AIRENDER_COMFY_CKPT`：可选 checkpoint
- `AIRENDER_MAGPIE_URL`：默认 `http://127.0.0.1:3425/v1`
- `AIRENDER_MAGPIE_KEY`：Magpie API Key；不填则隐藏 Magpie 模型项，不写入任何文件

生成次数只由自身状态文件累计，不设上限，不校验会员。
