# AI 模型渲染 · 本地复刻版

这是 `建筑学长` 网站「AI模型渲染」五步向导的本地可运行复刻版，面向本地无限次使用和模板复用。仓库只保留源码、配置模板和文档；不包含原站抓包数据、会员/配额接口、模型权重、历史生成图和大型安装包。

## 给 Muse 助手的入口

请先读取 [`MUSE_TEMPLATES.md`](MUSE_TEMPLATES.md)。该文件列出所有可直接复用的模板、模型 ID、场景/模式/风格清单和调用约定。

## 本地启动

```powershell
# 1. 可选：先启动你自己的 ComfyUI，并通过环境变量告诉本服务位置
#    $env:JZXZ_COMFY_URL = 'http://127.0.0.1:8188'
#    $env:JZXZ_COMFY_DIR = '<你的 ComfyUI 安装目录>'

# 2. 启动复刻服务
$env:JZXZ_LOCAL_PORT = '8766'
python '.\local_replica\server.py'
```

打开 `http://127.0.0.1:8766`。不启动 ComfyUI 时，内置确定性渲染器仍可工作；启动 ComfyUI 后优先走真实 AI 出图。

## 当前模型 lineup

- 本地主力：`MiniMax H3 Image · 12GB稳定版`（ComfyUI GGUF Q3_K_M，6 步蒸馏，默认）
- 本地重绘：`Qwen Image 2.1 · 真重绘`（int8 convrot，20 步，denoise 0.86）
- 6 个 Magpie 高端提示词模型：不直接出图，先把风格/提示词改写成高质量英文建筑渲染提示词，再交给 MiniMax 重绘。

分辨率默认 `4MP测试`，最终出图选 `16MP最终`。MiniMax H3 Image 原生输出 16MP；测试阶段用 4MP 更快。

## 目录结构

- `local_replica/`：服务端、前端、验证脚本
- `templates/`：Muse 可读取的 JSON/Markdown 模板
- `docs/FINAL_REPORT.md`：早期完整拆解与验证报告（历史记录，当前配置以 templates 和 server.py 为准）

## 环境变量

- `JZXZ_LOCAL_PORT`：默认 8766
- `JZXZ_COMFY_URL`：默认 `http://127.0.0.1:8188`
- `JZXZ_COMFY_DIR`：ComfyUI 安装目录
- `JZXZ_MAGPIE_URL`：默认 `http://127.0.0.1:3425/v1`
- `JZXZ_MAGPIE_KEY`：Magpie API Key；不填则隐藏 Magpie 模型项

无次数限制通过自有后端实现，不调用原站配额、登录、支付接口。
