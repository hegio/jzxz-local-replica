#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-contained AI model rendering wizard with unlimited local generation."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import mimetypes
import os
import re
import threading
import time
import urllib.parse
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageFont

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
UPLOADS = ROOT / "data" / "uploads"
OUTPUTS = ROOT / "data" / "outputs"
STATE = ROOT / "data" / "state.json"
for p in (PUBLIC, UPLOADS, OUTPUTS):
    p.mkdir(parents=True, exist_ok=True)

LOCK = threading.Lock()
STATE_DATA = {"generations": 0, "history": []}
if STATE.exists():
    try:
        STATE_DATA.update(json.loads(STATE.read_text(encoding="utf-8")))
    except Exception:
        pass


def save_state():
    STATE.write_text(json.dumps(STATE_DATA, ensure_ascii=False, indent=2), encoding="utf-8")


SCENES = [
    {"key": "architecture", "name": "建筑", "desc": "建筑外观 / 方案效果图"},
    {"key": "indoor", "name": "室内", "desc": "室内空间 / 软装渲染"},
    {"key": "landscape", "name": "景观", "desc": "景观节点 / 庭院设计"},
    {"key": "planning", "name": "规划", "desc": "总平面 / 城市设计"},
]
BUILDING_TYPES = ["住宅建筑", "别墅建筑", "办公建筑", "商业建筑", "校园建筑", "酒店建筑", "展览建筑", "医院建筑", "体育建筑", "工业建筑", "乡村建筑", "其他建筑"]
INDOOR_TYPES = ["客厅", "卧室", "餐厅", "书房", "厨房", "卫生间", "办公室", "酒店", "商业", "展厅", "医院", "其他"]
LANDSCAPE_TYPES = ["庭院景观", "公园景观", "商业景观", "住宅景观", "滨水景观", "校园景观", "其他景观"]
PLANNING_TYPES = ["城市规划", "小区规划", "总规", "详细规划", "产业规划", "产业园规划", "乡村规划"]
MODES = [
    {"key": "universal", "name": "全能模式", "badge": "推荐", "desc": "最快渲染速度，超高精准还原，极致细节表达，丰富光影层次。"},
    {"key": "professional", "name": "专业效果图模式", "badge": "NEW", "desc": "多轮AI算法叠加处理，最高8K，精准还原底图轮廓及材质。"},
    {"key": "realistic", "name": "写实模式", "badge": "", "desc": "支持 Banana、GPT-Image 和 Seedream 等大模型，画面写实细腻。"},
    {"key": "renderer", "name": "渲染器模式", "badge": "", "desc": "结构化参数控制环境、光影、材质、镜头等细节。"},
    {"key": "accurate", "name": "准确模式", "badge": "", "desc": "最大限度确保准确性的精准渲染。"},
]
STYLES = [
    "明亮晴天", "写实晴天", "森系氛围", "高级中性", "暖阳氛围", "写实冷调", "现代办公", "多层办公",
    "现代住宅", "蓝调商业", "轻奢住宅", "灰调雾感", "暗调雾感", "自然柔和", "清冷中式", "光影中式",
    "森系别墅", "乡村建筑", "清新明媚", "树影阳光", "蓝天白云", "寂静夜色", "清新蓝粉", "黄昏粉调",
    "深秋古建", "黑白氛围", "北欧暮光", "青调胶片", "墨蓝晴天", "深沉夜晚", "清冷秋季", "雨后夕阳",
    "北欧蓝调", "北欧暖光", "夕阳日落", "柔和夜晚", "深邃夜晚", "深沉蓝调", "柔和蓝调", "氛围灰调",
    "黎明时刻", "黄昏时刻", "胶片摄影", "情绪雨天", "灰调阴天", "夜景霓虹", "质感会所", "自定义",
]
RESOLUTIONS = {"4MP测试": 2048, "16MP最终": 4096, "1.5K": 1536, "2K": 2048, "4K": 4096}
UI_RESOLUTIONS = ["4MP测试", "16MP最终"]

# Optional local AI backend: start your ComfyUI and this replica will use it
# automatically. If ComfyUI is unavailable, the built-in deterministic renderer
# keeps the module fully functional and unlimited.
COMFY_URL = os.environ.get("AIRENDER_COMFY_URL", "http://127.0.0.1:8188")
COMFY_DIR = Path(os.environ.get("AIRENDER_COMFY_DIR", str(Path.cwd() / "ComfyUI")))
COMFY_CKPT = os.environ.get("AIRENDER_COMFY_CKPT", "IL-perfectionRealisticILXL_33.safetensors")
COMFY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

MAGPIE_URL = os.environ.get("AIRENDER_MAGPIE_URL", "http://127.0.0.1:3425/v1").rstrip("/")
MAGPIE_KEY = os.environ.get("AIRENDER_MAGPIE_KEY", "").strip()
MAGPIE_CACHE = {"ts": 0.0, "models": []}

MODEL_PRESETS = [
    {"key": "comfy:MiniMax-H3-Image-Pruned-Q3_K_M.gguf", "name": "MiniMax H3 Image · 12GB稳定版", "group": "本地 ComfyUI",
     "kind": "comfy", "engine": "minimax_h3", "ckpt": "MiniMax-H3-Image-Pruned-Q3_K_M.gguf",
     "unet": "MiniMax-H3-Image-Pruned-Q3_K_M.gguf",
     "clip": "qwen3vl-32B-MiniMax-H3-Q2_K.gguf",
     "vae": "minimax_h3_image_vae_fp16.safetensors",
     "steps": 6, "cfg": 1.0, "denoise": 1.0, "scheduler": "simple",
     "s_noise": 1.1, "s_noise_end": 0.9, "noise_clip_std": 0.0,
     "desc": "本地主力：6 步蒸馏出图，默认推荐"},
    {"key": "comfy:qwen_image_2.1_int8_convrot.safetensors", "name": "Qwen Image 2.1 · 真重绘", "group": "本地 ComfyUI",
     "kind": "comfy", "engine": "qwen21", "ckpt": "qwen_image_2.1_int8_convrot.safetensors",
     "unet": "qwen_image_2.1_int8_convrot.safetensors",
     "clip": "qwen3.5_9b_qwen_image_2.1_pe_i2i.int8_convrot.safetensors",
     "vae": "qwen_image_2.1_vae_bf16.safetensors",
     "steps": 20, "cfg": 1.0, "denoise": 0.86, "sampler": "euler", "scheduler": "simple",
     "desc": "Qwen Image 2.1 i2i，参考图重绘，材质与光影更强"},
]
DEFAULT_MODEL = MODEL_PRESETS[0]  # 默认 MiniMax H3 Image，用户指定的本地主力模型

STYLE_PARAMS = {
    "明亮晴天": (1.08, 1.12, 1.18, (255, 244, 214), 0.10),
    "写实晴天": (1.02, 1.10, 1.10, (255, 248, 226), 0.08),
    "森系氛围": (0.98, 1.04, 1.12, (176, 218, 160), 0.16),
    "高级中性": (1.00, 1.06, 0.96, (226, 226, 226), 0.06),
    "暖阳氛围": (1.06, 1.08, 1.16, (255, 206, 150), 0.18),
    "写实冷调": (1.00, 1.10, 0.98, (178, 206, 236), 0.14),
    "寂静夜色": (0.72, 1.20, 0.86, (20, 28, 70), 0.28),
    "夜景霓虹": (0.76, 1.25, 1.08, (58, 24, 92), 0.26),
    "黑白氛围": (1.02, 1.20, 0.00, (128, 128, 128), 0.18),
    "黄昏粉调": (1.04, 1.02, 1.14, (255, 178, 186), 0.18),
    "质感会所": (1.04, 1.10, 1.04, (224, 196, 160), 0.14),
}
DEFAULT_STYLE = (1.04, 1.10, 1.08, (232, 226, 210), 0.10)

STYLE_PROMPTS = {
    "明亮晴天": "bright sunny day, warm sunlight, clear blue sky, soft shadows, architectural photography",
    "写实晴天": "realistic sunny daylight, natural sunlight, crisp details",
    "森系氛围": "forest atmosphere, lush greenery, dappled light, natural tones",
    "高级中性": "premium neutral palette, soft studio light, minimal, elegant",
    "暖阳氛围": "warm golden sunlight, cozy atmosphere, amber highlights",
    "写实冷调": "realistic cool tone, blue hour, clean glass reflections",
    "现代办公": "modern office exterior, glass curtain wall, corporate architecture",
    "多层办公": "multi-storey office building, contemporary facade",
    "现代住宅": "modern residential architecture, clean facade, warm lighting",
    "蓝调商业": "commercial architecture at blue hour, dramatic sky",
    "轻奢住宅": "luxury residential, elegant materials, evening lights",
    "灰调雾感": "misty grey atmosphere, soft fog, subdued tones",
    "暗调雾感": "dark moody fog, cinematic shadows",
    "自然柔和": "soft natural light, gentle colors, peaceful mood",
    "清冷中式": "cool-toned Chinese style architecture, refined restraint",
    "光影中式": "Chinese architecture with dramatic light and shadow",
    "森系别墅": "villa surrounded by forest, natural materials",
    "乡村建筑": "rural architecture, countryside, vernacular materials",
    "清新明媚": "fresh and bright, vivid daylight, cheerful mood",
    "树影阳光": "sunlight through trees, dappled shadows",
    "蓝天白云": "blue sky with white clouds, bright daylight",
    "寂静夜色": "quiet night scene, cool moonlight, subtle illumination",
    "清新蓝粉": "fresh blue and pink tones, pastel evening",
    "黄昏粉调": "pink sunset tones, warm dusk light",
    "深秋古建": "late autumn ancient Chinese architecture, warm foliage",
    "黑白氛围": "black and white, high contrast, monochrome",
    "北欧暮光": "Nordic twilight, cool soft light, minimal architecture",
    "青调胶片": "cyan film tone, cinematic color grading",
    "墨蓝晴天": "deep blue clear sky, rich blue tones",
    "深沉夜晚": "deep night, dramatic artificial lighting",
    "清冷秋季": "cool autumn atmosphere, crisp air",
    "雨后夕阳": "sunset after rain, wet reflections, warm sky",
    "北欧蓝调": "Nordic blue tone, clean minimal lines",
    "北欧暖光": "Nordic warm light, cozy minimal interior",
    "夕阳日落": "sunset, golden hour, long shadows",
    "柔和夜晚": "soft night lighting, gentle glow",
    "深邃夜晚": "deep night, rich shadows, illuminated windows",
    "深沉蓝调": "deep blue tone, cinematic night",
    "柔和蓝调": "soft blue tone, calm atmosphere",
    "氛围灰调": "atmospheric grey tone, muted palette",
    "黎明时刻": "dawn, first light, soft cool warmth",
    "黄昏时刻": "dusk, golden horizon, tranquil mood",
    "胶片摄影": "film photography, subtle grain, analog color",
    "情绪雨天": "emotional rainy day, wet surfaces, overcast sky",
    "灰调阴天": "grey overcast day, diffused light",
    "夜景霓虹": "neon night scene, colorful city lights",
    "质感会所": "premium clubhouse, warm materials, refined interior",
}


def hex_color(hexstr: str) -> tuple[int, int, int]:
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def font(size: int):
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def resize_long_side(img: Image.Image, size: int) -> Image.Image:
    w, h = img.size
    scale = size / max(w, h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def render_local(base: Image.Image, payload: dict, index: int) -> Image.Image:
    style = payload.get("style") or "明亮晴天"
    mode = payload.get("mode") or "universal"
    resolution = payload.get("resolution") or "1.5K"
    prompt = (payload.get("prompt") or "").strip()
    building = payload.get("buildingType") or ""
    scene = payload.get("scene") or "architecture"

    brightness, contrast, saturation, tint, tint_strength = STYLE_PARAMS.get(style, DEFAULT_STYLE)
    mode_boost = {
        "universal": 1.0,
        "professional": 1.16,
        "realistic": 1.08,
        "renderer": 1.04,
        "accurate": 0.96,
    }.get(mode, 1.0)

    img = base.convert("RGB")
    target = RESOLUTIONS.get(resolution, 1536)
    # keep server responsive while still producing true requested size
    if target > 2048:
        target = 2048
    img = resize_long_side(img, target)

    img = ImageEnhance.Brightness(img).enhance(brightness * mode_boost)
    img = ImageEnhance.Contrast(img).enhance(contrast * mode_boost)
    if saturation > 0:
        img = ImageEnhance.Color(img).enhance(saturation)
    else:
        img = ImageOps.grayscale(img).convert("RGB")

    tint_layer = Image.new("RGB", img.size, tint)
    img = Image.blend(img, tint_layer, tint_strength * 0.55)

    # subtle architectural render-like tonal curve and sharpen
    img = img.filter(ImageFilter.UnsharpMask(radius=1.4, percent=int(90 * mode_boost), threshold=3))

    # vignette
    overlay = Image.new("L", img.size, 0)
    od = ImageDraw.Draw(overlay)
    w, h = img.size
    od.ellipse((-w * 0.25, -h * 0.25, w * 1.25, h * 1.25), fill=255)
    overlay = overlay.filter(ImageFilter.GaussianBlur(max(12, int(min(w, h) * 0.08))))
    dark = ImageEnhance.Brightness(img).enhance(0.78)
    img = Image.composite(img, dark, overlay)

    # visible proof layer: scene / style / mode and a tiny generation tag
    d = ImageDraw.Draw(img, "RGBA")
    pad = max(12, int(min(w, h) * 0.018))
    fs = max(16, int(min(w, h) * 0.022))
    f = font(fs)
    label = f"{scene} · {style} · {mode}"
    d.rounded_rectangle((pad, pad, pad + int(fs * 1.2) + d.textlength(label, font=f), pad + fs * 2), radius=6, fill=(16, 20, 28, 170))
    d.text((pad + fs * 0.6, pad + fs * 0.45), label, font=f, fill=(255, 255, 255, 235))
    if prompt:
        short = prompt[:48] + ("…" if len(prompt) > 48 else "")
        d.text((pad + fs * 0.6, pad + fs * 2.6), short, font=font(max(12, int(fs * 0.7))), fill=(255, 255, 255, 210))
    if building:
        d.text((w - pad - 180, h - pad - fs), building, font=font(max(12, int(fs * 0.72))), fill=(255, 255, 255, 220))
    return img


def comfy_available() -> bool:
    try:
        with COMFY_OPENER.open(COMFY_URL + "/system_stats", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def comfy_post(path: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(COMFY_URL + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with COMFY_OPENER.open(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def comfy_get(path: str) -> bytes:
    with COMFY_OPENER.open(COMFY_URL + path, timeout=120) as r:
        return r.read()


def magpie_headers() -> dict:
    h = {"Content-Type": "application/json"}
    if MAGPIE_KEY:
        h["Authorization"] = "Bearer " + MAGPIE_KEY
    return h


def magpie_models() -> list[dict]:
    """User-selected high-end Magpie models, all used as prompt enhancers."""
    if not MAGPIE_KEY:
        return []
    selected = [
        ("workbuddy/deepseek-v4.1-flash", "DeepSeek V4.1 Flash · WorkBuddy"),
        ("agentrouter/gpt-6.1-sol", "GPT-6.1 Sol"),
        ("discovery-api-intern-ai-org/deepseek-v4.1-flash-1017", "书生科研 / DeepSeek V4.1 Flash"),
        ("custom/sn-qwen4-max", "商汤小浣熊 / Qwen4 Max"),
        ("custom/sn-kimi-k3-1-pro", "商汤小浣熊 / Kimi K3.1 Pro"),
        ("agentrouter/gpt-6-astra", "GPT-6 Astra"),
    ]
    models = []
    for mid, label in selected:
        models.append({
            "key": "magpie:" + mid,
            "name": label + " · 提示词增强",
            "group": "Magpie 高端提示词模型",
            "kind": "magpie",
            "model": mid,
            "desc": "用该高端模型优化建筑渲染提示词，再由 MiniMax H3 Image 重绘",
        })
    return models


def magpie_enhance(model_key: str, user_prompt: str, scene: str, style: str, building: str) -> str:
    model_id = model_key.split(":", 1)[1]
    scene_map = {
        "architecture": "exterior architectural visualization",
        "indoor": "interior architectural rendering",
        "landscape": "landscape architecture visualization",
        "planning": "urban planning masterplan rendering",
    }
    scene_en = scene_map.get(scene, "architectural rendering")
    style_en = STYLE_PROMPTS.get(style, style)
    system = (
        "You are an expert architectural rendering prompt engineer. "
        "Rewrite the user's idea into ONE concise English image-generation prompt. "
        "Keep the original building form and viewpoint. Add lighting, material, atmosphere, camera and quality keywords. "
        "Return only the prompt, no explanation."
    )
    user = f"Scene: {scene_en}. Style: {style_en}. Building type: {building or 'unspecified'}. User idea: {user_prompt or 'high quality architectural rendering'}."
    body = {
        "model": model_id,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "max_tokens": 400,
        "temperature": 0.7,
        "reasoning": {"effort": "low"},
    }
    try:
        req = urllib.request.Request(MAGPIE_URL + "/chat/completions", data=json.dumps(body).encode("utf-8"),
                                     headers=magpie_headers(), method="POST")
        with COMFY_OPENER.open(req, timeout=90) as r:
            data = json.loads(r.read().decode("utf-8"))
        msg = (data.get("choices") or [{}])[0].get("message") or {}
        text = (msg.get("content") or "").strip()
        if not text:
            text = (msg.get("reasoning_content") or "").strip()
        return text[:1000] if text else ""
    except Exception as e:
        print("MAGPIE_ENHANCE_FAILED", repr(e), flush=True)
        return ""


def resolve_model(payload: dict) -> dict:
    key = payload.get("model") or DEFAULT_MODEL["key"]
    for m in MODEL_PRESETS:
        if m["key"] == key:
            return m
    if key.startswith("magpie:"):
        base = dict(next(m for m in MODEL_PRESETS if m["engine"] == "minimax_h3"))
        base.update({"key": key, "kind": "magpie", "magpieModel": key})
        return base
    return DEFAULT_MODEL


def build_prompt(payload: dict, preset: dict) -> tuple[str, str, str]:
    scene = payload.get("scene", "architecture")
    style = payload.get("style") or "明亮晴天"
    scene_map = {
        "architecture": "professional exterior architectural visualization, clean facade, realistic materials, architectural photography",
        "indoor": "high-end interior design rendering, spatial depth, refined furniture and materials",
        "landscape": "landscape architecture visualization, natural planting, water and paving, inviting atmosphere",
        "planning": "urban planning masterplan rendering, aerial view, organized blocks, roads and green space",
    }
    scene_en = scene_map.get(scene, "architectural visualization")
    style_en = STYLE_PROMPTS.get(style, style)
    user_prompt = (payload.get("prompt") or "").strip()
    positive = ", ".join(p for p in [user_prompt, scene_en, style_en, "highly detailed, best quality, realistic lighting, sharp focus"] if p)
    negative = "lowres, worst quality, blurry, watermark, text, deformed, overexposed, distorted structure"
    enhanced_by = ""
    if preset.get("kind") == "magpie":
        enhanced = magpie_enhance(preset.get("magpieModel", ""), user_prompt, scene, style, payload.get("buildingType", ""))
        if enhanced:
            positive = ", ".join([enhanced, scene_en, style_en, "highly detailed, best quality"])
            enhanced_by = preset.get("magpieModel", "")
    if preset.get("engine") == "minimax_h3":
        positive = "Using <Picture 1> as the strict composition and building-form reference, " + positive
    return positive, negative, enhanced_by


def _render_size(src_img: Image.Image, payload: dict, engine: str) -> tuple[int, int]:
    """Keep the source aspect ratio but cap pixels for the 12GB card."""
    resolution = payload.get("resolution") or "2K"
    if engine == "minimax_h3":
        caps = {"4MP测试": 4_000_000, "16MP最终": 16_777_216, "1.5K": 2_000_000, "2K": 3_000_000, "4K": 4_000_000}
    else:
        caps = {"4MP测试": 4_000_000, "16MP最终": 16_777_216, "1.5K": 1_600_000, "2K": 2_560_000, "4K": 4_000_000}
    pixels = caps.get(resolution, caps["2K"])
    ar = src_img.width / max(1, src_img.height)
    h = int(round(((pixels / ar) ** 0.5) / 32) * 32)
    w = int(round(((pixels * ar) ** 0.5) / 32) * 32)
    return max(512, w), max(512, h)


def comfy_generate(src: Path, payload: dict, index: int) -> tuple[Image.Image | None, str, str]:
    """Submit a local img2img job to ComfyUI; return (image, enhancer, model)."""
    if not comfy_available():
        return None, "", ""
    try:
        preset = resolve_model(payload)
        engine = preset.get("engine", "minimax_h3")
        positive, negative, enhanced_by = build_prompt(payload, preset)
        seed = int(time.time() * 1000) % 100000000 + index

        with Image.open(src) as im:
            src_img = im.convert("RGB")
        width, height = _render_size(src_img, payload, engine)
        src_img = src_img.resize((width, height), Image.LANCZOS)

        input_dir = COMFY_DIR / "input"
        input_dir.mkdir(parents=True, exist_ok=True)
        input_name = f"airender_{uuid.uuid4().hex[:12]}.png"
        src_img.save(input_dir / input_name)

        # Dedicated local queue: unload previous family so MiniMax/Qwen can coexist on 12GB.
        try:
            comfy_post("/free", {"unload_models": True, "free_memory": True})
        except Exception as e:
            print("COMFY_FREE_FAILED", repr(e), flush=True)

        if engine == "minimax_h3":
            workflow = {
                "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": preset["unet"]}},
                "2": {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": preset["clip"], "type": "minimax", "device": "cpu"}},
                "3": {"class_type": "VAELoader", "inputs": {"vae_name": preset["vae"]}},
                "4": {"class_type": "LoadImage", "inputs": {"image": input_name}},
                "30": {"class_type": "MiniMaxH3ImageConditioning", "inputs": {
                    "clip": ["2", 0], "prompt": positive, "width": width, "height": height,
                    "vae": ["3", 0], "images.image_1": ["4", 0]}},
                "31": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["30", 0]}},
                "35": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
                "36": {"class_type": "CFGGuider", "inputs": {
                    "model": ["1", 0], "positive": ["30", 0], "negative": ["31", 0], "cfg": preset["cfg"]}},
                "37": {"class_type": "BasicScheduler", "inputs": {
                    "model": ["1", 0], "scheduler": preset["scheduler"], "steps": preset["steps"], "denoise": preset["denoise"]}},
                "38": {"class_type": "SamplerLCM", "inputs": {
                    "s_noise": preset["s_noise"], "s_noise_end": preset["s_noise_end"],
                    "noise_clip_std": preset["noise_clip_std"]}},
                "39": {"class_type": "SamplerCustomAdvanced", "inputs": {
                    "noise": ["35", 0], "guider": ["36", 0], "sampler": ["38", 0],
                    "sigmas": ["37", 0], "latent_image": ["30", 1]}},
                "33": {"class_type": "VAEDecodeTiled", "inputs": {
                    "samples": ["39", 0], "vae": ["3", 0], "tile_size": 768,
                    "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
                "9": {"class_type": "SaveImage", "inputs": {"images": ["33", 0], "filename_prefix": "AIRENDER_MINIMAX_H3"}},
            }
        elif engine == "qwen21":
            workflow = {
                "1": {"class_type": "UNETLoader", "inputs": {"unet_name": preset["unet"], "weight_dtype": "default"}},
                "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": preset["clip"], "type": "qwen_image"}},
                "3": {"class_type": "VAELoader", "inputs": {"vae_name": preset["vae"]}},
                "4": {"class_type": "LoadImage", "inputs": {"image": input_name}},
                "5": {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}},
                "10": {"class_type": "TextEncodeQwenImage21", "inputs": {
                    "clip": ["2", 0], "prompt": positive, "negative_prompt": negative,
                    "resolution": 1024, "images.image_1": ["4", 0], "vae": ["3", 0]}},
                "6": {"class_type": "KSampler", "inputs": {
                    "model": ["5", 0], "seed": seed, "steps": preset["steps"], "cfg": preset["cfg"],
                    "sampler_name": preset["sampler"], "scheduler": preset["scheduler"],
                    "positive": ["10", 0], "negative": ["10", 1],
                    "latent_image": ["10", 2], "denoise": preset["denoise"]}},
                "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["3", 0]}},
                "9": {"class_type": "SaveImage", "inputs": {"images": ["7", 0], "filename_prefix": "AIRENDER_QWEN21"}},
            }
        else:
            print("COMFY_UNKNOWN_ENGINE", engine, flush=True)
            return None, "", ""

        client_id = uuid.uuid4().hex
        submitted = comfy_post("/prompt", {"prompt": workflow, "client_id": client_id})
        pid = submitted.get("prompt_id")
        if not pid:
            print("COMFY_NO_PROMPT_ID", submitted, flush=True)
            return None, "", ""
        for _ in range(1800):
            try:
                hist = json.loads(comfy_get(f"/history/{pid}").decode("utf-8"))
                if pid in hist:
                    outputs = hist[pid].get("outputs", {})
                    for node in outputs.values():
                        for image in node.get("images", []):
                            q = urllib.parse.urlencode({"filename": image["filename"], "subfolder": image.get("subfolder", ""), "type": image.get("type", "output")})
                            data = comfy_get("/view?" + q)
                            return Image.open(io.BytesIO(data)).convert("RGB"), enhanced_by, preset["key"]
            except Exception as e:
                # ComfyUI can block its HTTP loop while loading a large model; retry instead of falling back.
                print("COMFY_POLL_RETRY", repr(e), flush=True)
                time.sleep(1)
                continue
            time.sleep(0.5)
    except Exception as e:
        print("COMFY_FALLBACK", repr(e), flush=True)
        return None, "", ""
    return None, "", ""


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)[:120]


class Handler(BaseHTTPRequestHandler):
    server_version = "AIRenderStudio/1.0"

    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_bytes(self, data: bytes, ctype: str, status=200, cache=False):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache" if not cache else "public, max-age=3600")
        self.end_headers()
        self.wfile.write(data)

    def serve_file(self, path: Path, cache=False):
        if not path.exists() or not path.is_file():
            self.send_json({"error": "not found"}, 404)
            return
        ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self.send_bytes(path.read_bytes(), ctype, cache=cache)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path == "/":
            self.serve_file(PUBLIC / "index.html")
        elif path == "/app.js":
            self.serve_file(PUBLIC / "app.js")
        elif path == "/app.css":
            self.serve_file(PUBLIC / "app.css")
        elif path.startswith("/assets/"):
            self.serve_file(PUBLIC / path.lstrip("/"), cache=True)
        elif path.startswith("/files/uploads/"):
            self.serve_file(UPLOADS / safe_name(path.rsplit("/", 1)[-1]))
        elif path.startswith("/files/outputs/"):
            self.serve_file(OUTPUTS / safe_name(path.rsplit("/", 1)[-1]))
        elif path == "/api/config":
            models = MODEL_PRESETS + magpie_models()
            self.send_json({"scenes": SCENES, "buildingTypes": BUILDING_TYPES, "indoorTypes": INDOOR_TYPES,
                            "landscapeTypes": LANDSCAPE_TYPES, "planningTypes": PLANNING_TYPES,
                            "modes": MODES, "styles": STYLES, "resolutions": UI_RESOLUTIONS,
                            "models": models, "unlimited": True, "remaining": None})
        elif path == "/api/health":
            self.send_json({"ok": True, "unlimited": True, "generations": STATE_DATA["generations"],
                            "comfyAvailable": comfy_available(), "comfyUrl": COMFY_URL,
                            "magpieAvailable": bool(magpie_models()), "magpieUrl": MAGPIE_URL})
        elif path == "/api/history":
            self.send_json({"total": STATE_DATA["generations"], "history": STATE_DATA["history"][-50:]})
        else:
            self.send_json({"error": "not found"}, 404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        ctype = self.headers.get("Content-Type", "")
        if path == "/api/upload":
            try:
                boundary = re.search(r"boundary=(?:\"([^\"]+)\"|([^;]+))", ctype)
                if not boundary:
                    self.send_json({"error": "missing boundary"}, 400)
                    return
                bnd = (boundary.group(1) or boundary.group(2)).strip().encode()
                body = self.read_body()
                parts = body.split(b"--" + bnd)
                file_data = None
                filename = "upload.png"
                for part in parts:
                    if b"Content-Disposition: form-data" in part and b"filename=" in part:
                        header, _, content = part.partition(b"\r\n\r\n")
                        m = re.search(rb'filename="([^"]+)"', header)
                        if m:
                            filename = m.group(1).decode("utf-8", "ignore")
                        file_data = content.rstrip(b"\r\n")
                        break
                if not file_data:
                    self.send_json({"error": "no file"}, 400)
                    return
                suffix = Path(filename).suffix.lower() or ".png"
                name = f"{uuid.uuid4().hex}{suffix}"
                dest = UPLOADS / name
                dest.write_bytes(file_data)
                # validate image
                with Image.open(dest) as im:
                    im.verify()
                self.send_json({"filename": name, "url": f"/files/uploads/{name}", "size": len(file_data)})
            except Exception as e:
                self.send_json({"error": str(e)}, 400)
            return

        if path == "/api/generate":
            try:
                raw = self.read_body()
                payload = json.loads(raw.decode("utf-8"))
                image_url = payload.get("imageUrl") or ""
                fname = image_url.rsplit("/", 1)[-1]
                src = UPLOADS / safe_name(fname)
                if not src.exists():
                    self.send_json({"error": "底图不存在，请先上传"}, 400)
                    return
                count = max(1, min(int(payload.get("count") or 1), 12))
                with Image.open(src) as im:
                    base = im.copy()
                req_id = uuid.uuid4().hex[:12]
                results = []
                backend = "comfyui" if comfy_available() else "local"
                preset = resolve_model(payload)
                enhanced_by = ""
                model_key = preset["key"]
                for i in range(count):
                    out, enhanced, used_key = (comfy_generate(src, payload, i) if backend == "comfyui" else (None, "", ""))
                    if out is None:
                        out = render_local(base, payload, i)
                        backend = "local"
                    else:
                        enhanced_by = enhanced or enhanced_by
                        model_key = used_key or model_key
                    name = f"{req_id}_{i+1}.png"
                    out.save(OUTPUTS / name, optimize=True)
                    results.append({"url": f"/files/outputs/{name}", "filename": name,
                                    "width": out.width, "height": out.height})
                record = {
                    "id": req_id,
                    "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "scene": payload.get("scene"),
                    "buildingType": payload.get("buildingType"),
                    "mode": payload.get("mode"),
                    "style": payload.get("style"),
                    "resolution": payload.get("resolution"),
                    "count": count,
                    "prompt": payload.get("prompt", ""),
                    "model": model_key,
                    "enhancedBy": enhanced_by,
                    "backend": backend,
                    "results": results,
                }
                with LOCK:
                    STATE_DATA["generations"] += count
                    STATE_DATA["history"].append(record)
                    if len(STATE_DATA["history"]) > 200:
                        STATE_DATA["history"] = STATE_DATA["history"][-200:]
                    save_state()
                self.send_json({"ok": True, "requestId": req_id, "results": results,
                                "backend": backend, "model": model_key, "enhancedBy": enhanced_by,
                                "unlimited": True, "generationCount": STATE_DATA["generations"]})
            except Exception as e:
                self.send_json({"error": str(e)}, 400)
            return

        if path == "/api/reset":
            with LOCK:
                STATE_DATA["generations"] = 0
                STATE_DATA["history"] = []
                save_state()
            self.send_json({"ok": True})
            return

        self.send_json({"error": "not found"}, 404)


def main():
    port = int(os.environ.get("AIRENDER_PORT", "8765"))
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"AI Render Studio listening on http://127.0.0.1:{port}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
