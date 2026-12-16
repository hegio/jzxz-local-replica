# 本地启动脚本（可选）
# 不启动 ComfyUI 时服务端会自动回退到内置确定性渲染器。

if (-not $env:AIRENDER_PORT) { $env:AIRENDER_PORT = '8766' }
if (-not $env:AIRENDER_COMFY_URL) { $env:AIRENDER_COMFY_URL = 'http://127.0.0.1:8188' }

$server = Join-Path $PSScriptRoot 'app\server.py'
python $server
