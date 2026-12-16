# 建筑学长 AI模型渲染 — 本地无限版

## 启动

1. 启动你自己的 ComfyUI（推荐，真实 AI 出图），然后设置 `JZXZ_COMFY_URL` 与 `JZXZ_COMFY_DIR`。不要把本机绝对路径写进仓库或文档。
2. 启动本地复刻服务。如需 Magpie 提示词增强，请在终端、系统环境变量或部署平台中提供 `JZXZ_MAGPIE_KEY`；不要把 Key 写入文件、脚本或提交历史：
   ```powershell
   python '.\server.py'
   ```
3. 浏览器打开：<http://127.0.0.1:8766>

端口可用环境变量覆盖：`JZXZ_LOCAL_PORT`（默认 8766）、`JZXZ_COMFY_URL`、`JZXZ_COMFY_DIR`、`JZXZ_COMFY_CKPT`、`JZXZ_MAGPIE_URL`、`JZXZ_MAGPIE_KEY`。

## 功能
- 5 步向导：选择模型场景 → 上传模型底图 → 选择建筑/室内类型并输入提示词 → 选择渲染模式 → 设计风格/模型/尺寸/张数并渲染。
- 4 个场景：建筑、室内、景观、规划。
- 5 种模式：全能模式、专业效果图模式、写实模式、渲染器模式、准确模式。
- 48 种界面风格（从线上真实页面抓取）。
- 图片上传、拖拽、截图粘贴；历史记录；批量出图。
- 无次数限制、无会员校验、无登录、无远程配额接口。

## 出图后端
- 第 5 步“模型选择”现按用户指定精简为 2 个本地核心出图模型 + 6 个 Magpie 高端提示词模型，共 8 项。
- **MiniMax H3 Image · 12GB稳定版（默认推荐）**：`MiniMax-H3-Image-Pruned-Q3_K_M.gguf` + `qwen3vl-32B-MiniMax-H3-Q2_K.gguf`（CLIP 固定跑 CPU，避免 12GB 显存 OOM）+ `minimax_h3_image_vae_fp16.safetensors`。6 步蒸馏、cfg 1.0、SamplerLCM、s_noise 1.1→0.9、VAE 分块解码；画质与构图保持最好，是当前默认模型。MiniMax H3 Image 原生输出约 16MP；第 5 步尺寸现提供 `4MP测试`（约 400 万像素，适合快速试风格）和 `16MP最终`（4096×4096 附近，约 1677 万像素，最终出图）两档，默认 `4MP测试`。
- **Qwen Image 2.1 · 真重绘**：`qwen_image_2.1_int8_convrot.safetensors` + `qwen3.5_9b_qwen_image_2.1_pe_i2i.int8_convrot.safetensors` + `qwen_image_2.1_vae_bf16.safetensors`，QwenImage21Cache + TextEncodeQwenImage21（参考图 latent 对齐）+ 20 步 euler/simple，cfg 1.0，denoise 0.86。材质/光影重绘更强，速度比 MiniMax 更快。
- **Magpie 高端提示词模型（6 项，用户指定）**：`workbuddy/deepseek-v4.1-flash`、`agentrouter/gpt-6.1-sol`、`书生科研/deepseek-v4.1-flash`（API ID `discovery-api-intern-ai-org/deepseek-v4.1-flash-1017`）、`商汤小浣熊/sn-qwen4-max`（`custom/sn-qwen4-max`）、`商汤小浣熊/sn-kimi-k3-1-pro`（`custom/sn-kimi-k3-1-pro`）、`agentrouter/GPT-6 Astra`（`agentrouter/gpt-6-astra`）。这些 Magpie 模型都是文本/视觉语言模型，不能直接出图，因此先把风格与提示词改写成更强的英文建筑渲染提示词，再交给 MiniMax H3 Image 重绘。
- 不同模型使用不同 UNET/CLIP/VAE、steps、cfg、sampler、scheduler、denoise，并叠加 48 种风格提示词与场景约束；夜景/雨天等强风格会明显改变画面。
- ComfyUI 不可用时自动回退到本地确定性图片渲染器，仍可无限使用。
- 本地 ComfyUI 替换原站云端模型权重，UI 与参数流程一致，但像素级结果不与原站相同。

## 验证
- `python verify_replica.py` → 15/15 PASS，60 次连续生成无配额拦截。
- `python verify_comfy.py` → 5/5 PASS，ComfyUI 后端与浏览器端到端通过。
- `python verify_new_models.py` → MiniMax H3 Image、Qwen Image 2.1、Magpie 高端提示词组合逐一出图，计算像素差异，并验证浏览器下拉只有 8 项且无报错。MiniMax 与 Qwen 已实测通过；Magpie 单模型复核在用户要求暂停时中止，待恢复后运行 `verify_magpie_final.py`。
- 报告目录：`verification/report.json`、`verification/report_comfy.json`、`verification/report_models.json`、`verification/new_models/report_new_models.json`、`verification/new_models/browser_new_models.png`、`verification/new_models/comparison_new_models.png`。
