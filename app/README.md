# AI 模型渲染工作台 · 应用目录

## 启动

```powershell
$env:AIRENDER_PORT = '8766'
python '.\server.py'
```

如需真实 AI 出图，先启动自己的 ComfyUI，再设置 `AIRENDER_COMFY_URL` 与 `AIRENDER_COMFY_DIR`。不要把本机绝对路径写进仓库或文档。

如需 Magpie 提示词增强，请在终端、系统环境变量或部署平台中提供 `AIRENDER_MAGPIE_KEY`；不要把 Key 写入文件、脚本或提交历史。

浏览器打开：<http://127.0.0.1:8766>

端口可用环境变量覆盖：`AIRENDER_PORT`（默认 8766）、`AIRENDER_COMFY_URL`、`AIRENDER_COMFY_DIR`、`AIRENDER_COMFY_CKPT`、`AIRENDER_MAGPIE_URL`、`AIRENDER_MAGPIE_KEY`。

## 功能

- 5 步向导：选择模型场景 → 上传模型底图 → 选择建筑/室内类型并输入提示词 → 选择渲染模式 → 设计风格/模型/尺寸/张数并渲染。
- 4 个场景：建筑、室内、景观、规划。
- 5 种模式：全能模式、专业效果图模式、写实模式、渲染器模式、准确模式。
- 48 种界面风格。
- 图片上传、拖拽、截图粘贴；历史记录；批量出图。
- 无次数限制、无会员校验、无登录、无远程配额接口。
- 所有界面与示例图片均来自 `public/assets/`，不引用外部图床。

## 出图后端

- `MiniMax H3 Image · 12GB稳定版`：6 步蒸馏、cfg 1.0、SamplerLCM、s_noise 1.1→0.9、VAE 分块解码。尺寸提供 `4MP测试` 与 `16MP最终`，默认 `4MP测试`。
- `Qwen Image 2.1 · 真重绘`：QwenImage21Cache + TextEncodeQwenImage21，20 步 euler/simple，cfg 1.0，denoise 0.86。
- `Magpie 高端提示词模型（6 项）`：均为文本/视觉语言模型，先把风格与描述改写成英文渲染提示词，再交给 MiniMax H3 Image 重绘。
- 不同模型使用不同 UNET/CLIP/VAE、steps、cfg、sampler、scheduler、denoise，并叠加 48 种风格提示词与场景约束。
- ComfyUI 不可用时自动回退到内置确定性图片渲染器，仍可无限使用。

## 验证

- `python verify_replica.py` → 15/15 PASS，60 次连续生成无配额拦截。
- `python verify_comfy.py` → 5/5 PASS，ComfyUI 后端与浏览器端到端通过。
- `python verify_new_models.py` → MiniMax H3 Image、Qwen Image 2.1、Magpie 提示词组合逐一出图并计算像素差异。
- 报告目录：`verification/`。
