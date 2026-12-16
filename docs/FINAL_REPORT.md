# AI模型渲染模块拆解、复刻与验证报告

> 历史报告。当前模型与模板配置以 `templates/models.json`、`templates/scenes.json` 和 `local_replica/server.py` 为准；本报告不包含任何密钥、本机绝对路径或运行时隐私信息。

## 1. 需求与结论

用户要求拆解原客户端中的 AI 绘图（AI模型渲染）模块，复刻为本地可部署版本，去除次数限制，并验证功能复刻与无限使用。

已完成：
- 定位原客户端配置中的线上入口：`/ai/model_render/operate`。
- 抓取线上 SPA 的脚本、API 请求、配置接口和工具接口。
- 在本地完成配置解密，取得场景、模式、风格、提示词模板和定价字段；解密凭据不写入仓库。
- 确认“剩余次数 / 会员权益”由原站服务端接口控制，客户端补丁无法真正解除。
- 已构建独立本地复刻站点，内置自有后端，不调用原站配额、登录、支付接口。

## 2. 复刻位置与启动

- 部署目录：仓库内 `local_replica/`
- 启动命令：
  ```powershell
  $env:JZXZ_LOCAL_PORT='8766'
  python '.\local_replica\server.py'
  ```
- 不设置 `JZXZ_MAGPIE_KEY` 也能使用本地 ComfyUI 模型；Magpie 提示词增强项会隐藏。
- 打开：<http://127.0.0.1:8766>
- 推荐同时启动本机 ComfyUI，并通过 `JZXZ_COMFY_URL`、`JZXZ_COMFY_DIR` 指向它。

## 3. 已复刻功能

- 顶部导航、5 步进度、左侧工具菜单、场景卡片、上传区、类型选择、提示词、模式选择、风格选择、结果区、历史记录。
- 4 个场景：建筑 / 室内 / 景观 / 规划。
- 5 种渲染模式：全能模式 / 专业效果图模式 / 写实模式 / 渲染器模式 / 准确模式。
- 48 个真实风格名、建筑/室内子类型、模型选择、分辨率与生成张数。
- 上传 / 拖拽 / 截图粘贴；批量生成；历史记录。
- 界面标识为“本地复刻版 · 无次数限制 · 已生成 N 张”。

## 4. 后端与无限制实现

- 服务端：`server.py`（Python 标准库 HTTP 服务），默认端口 8766。
- 状态文件：`data/state.json`，只累计生成次数，不设上限、不校验会员。
- API：`/api/config`、`/api/health`、`/api/upload`、`/api/generate`、`/api/history`、`/api/reset`。
- 出图：
  - 优先走本机 ComfyUI，自动上传底图、提交 workflow、轮询历史、拉取结果。
  - ComfyUI 不可用时自动回退到本地确定性渲染器，保证功能始终可用。
- 当前用户指定模型 lineup 见 `templates/models.json`：MiniMax H3 Image 与 Qwen Image 2.1 为本地出图模型；Magpie 高端模型仅做提示词增强。
- 本地 ComfyUI 使用自有模型权重替换原站云端模型，UI 与参数流程一致，但像素级结果不与原站相同。

## 5. 验证结果

### 本地功能与无限使用

`verification/report.json`：15/15 PASS。
- 健康检查 `unlimited=true`
- 配置：4 场景、5 模式、48 风格
- 上传成功
- 连续 60 次生成全部成功，无次数拦截
- 历史记录 20 条（保存上限）
- 响应中无 quota / remaining / vip 字段
- 浏览器端到端：步骤 1、预览、步骤 3、步骤 4、步骤 5、3 张结果、无 JS 错误

### ComfyUI 真实 AI 后端

`verification/report_comfy.json`：5/5 PASS。
- ComfyUI 可用
- API 返回 `backend=comfyui`
- 一次生成 2 张成功
- 浏览器端到端出图成功
- 无 JS 错误

截图证据：
- `verification/browser_result.png`
- `verification/browser_comfy_result.png`

### 模型真实生效与渲染效果复核

`verification/report_models.json`：全部检查 PASS。
- 模型选择、风格提示词和重绘强度均真实生效。
- 端到端生成走 `backend=comfyui`，夜景霓虹等强风格与原图有显著差异。
- 视觉对比图：`verification/comparison_sheet.png`。
- 浏览器端到端截图：`verification/models/browser_models_result.png`。

## 6. 100% 复刻口径

- 交互流程、页面结构、场景/模式/风格/参数、上传与结果链路、无限使用：已复刻并通过验证。
- 原站服务端私有模型权重、云端调度、账户体系、支付/会员体系：本地版本使用自有后端替代，不依赖它们。
- 因此按“功能与流程”口径为 100% 复刻；按“像素级同模型输出”口径，本地 ComfyUI 为等价替换而非同权重镜像。

## 7. 隐私与本地设置清理

- 已移除提交历史与工作区中的明文 Magpie Key。
- 已移除本机绝对路径、私有 secrets 文件回退读取、运行时作业编号和本地服务状态。
- Magpie Key 仅通过环境变量 `JZXZ_MAGPIE_KEY` 提供，不写入文件、模板或脚本。
