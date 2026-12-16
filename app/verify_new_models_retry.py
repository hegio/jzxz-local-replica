#!/usr/bin/env python3
"""Verify MiniMax H3 Image, Qwen Image 2.1 and a Magpie prompt-assist combo."""
from __future__ import annotations

import io
import json
import mimetypes
import time
import urllib.request
import uuid
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "public" / "assets" / "architecture_pro.webp"
OUT = ROOT / "verification" / "new_models"
OUT.mkdir(parents=True, exist_ok=True)
BASE_URL = "http://127.0.0.1:8766"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

MODEL_KEYS = [
    "comfy:qwen_image_2.1_int8_convrot.safetensors",
    "magpie:agentrouter/gpt-6.1-sol",
]


def get_json(path: str, timeout: int = 30):
    with urllib.request.urlopen(BASE_URL + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def post_json(path: str, payload: dict, timeout: int = 1800):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(BASE_URL + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def upload(path: Path) -> str:
    boundary = "----airender" + uuid.uuid4().hex
    name = path.name
    ctype = mimetypes.guess_type(name)[0] or "image/webp"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n"
    ).encode("utf-8") + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        BASE_URL + "/api/upload", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))["url"]


def diff_metrics(a: Image.Image, b: Image.Image) -> dict:
    b = b.convert("RGB").resize(a.size)
    d = ImageChops.difference(a.convert("RGB"), b)
    stat = ImageStat.Stat(d)
    hist = d.convert("L").histogram()
    total = sum(hist)
    changed = sum(hist[13:]) / total if total else 0
    return {
        "mean_abs_diff": round(sum(stat.mean) / 3, 2),
        "rms_diff": round(sum(stat.rms) / 3, 2),
        "changed_pixel_ratio": round(changed, 4),
    }


def fetch_image(url: str, dest: Path) -> Image.Image:
    with urllib.request.urlopen(BASE_URL + url, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    return Image.open(io.BytesIO(data)).convert("RGB")


def main():
    report: dict = {"checks": {}, "models": [], "errors": []}
    try:
        health = get_json("/api/health")
        config = get_json("/api/config")
        report["checks"]["health"] = health
        report["checks"]["model_keys"] = [m["key"] for m in config.get("models", [])]
        report["checks"]["model_count"] = len(report["checks"]["model_keys"])

        image_url = upload(BASE)
        with Image.open(BASE) as im:
            base = im.convert("RGB")
        base.save(OUT / "base.png")

        for key in MODEL_KEYS:
            if key not in report["checks"]["model_keys"]:
                raise RuntimeError(f"model missing in config: {key}")
            payload = {
                "imageUrl": image_url, "scene": "architecture", "buildingType": "办公建筑",
                "mode": "realistic", "style": "夜景霓虹", "prompt": "cinematic architectural visualization, premium glass facade, dramatic lighting",
                "resolution": "1.5K", "count": 1, "model": key,
            }
            started = time.time()
            result = post_json("/api/generate", payload, timeout=1800)
            elapsed = round(time.time() - started, 2)
            first = result["results"][0]
            name = key.split(":", 1)[1].replace("/", "_").replace(".", "_")
            out_img = fetch_image(first["url"], OUT / f"{name}.png")
            item = {
                "key": key, "backend": result.get("backend"), "model": result.get("model"),
                "enhancedBy": result.get("enhancedBy"), "seconds": elapsed,
                "size": [out_img.width, out_img.height],
                "metrics": diff_metrics(base, out_img),
            }
            report["models"].append(item)
            print("MODEL_DONE", key, item["metrics"], elapsed, flush=True)

        report["checks"]["all_comfyui_backend"] = all(m["backend"] == "comfyui" for m in report["models"])
        report["checks"]["visible_effect"] = all(m["metrics"]["mean_abs_diff"] > 10 for m in report["models"])

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=CHROME, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1600, "height": 1400})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE_URL, wait_until="networkidle", timeout=60000)
            page.wait_for_selector("#modelSelect optgroup", state="attached", timeout=60000)
            groups = page.eval_on_selector_all("#modelSelect optgroup", "els => els.map(e => e.label)")
            options = page.eval_on_selector_all("#modelSelect option", "els => els.length")
            page.eval_on_selector(
                "#modelSelect",
                "(el, value) => { el.value = value; el.dispatchEvent(new Event('change', {bubbles: true})); }",
                "comfy:MiniMax-H3-Image-Pruned-Q3_K_M.gguf",
            )
            hint = page.locator("#modelHint").inner_text()
            page.screenshot(path=str(OUT / "browser_new_models_retry.png"), full_page=True)
            browser.close()
            report["checks"]["browser_groups"] = groups
            report["checks"]["browser_options"] = options
            report["checks"]["browser_hint"] = hint
            report["checks"]["browser_errors"] = errors
            report["checks"]["browser_ok"] = bool(groups) and options == 8 and not errors

        report["all_pass"] = all([
            report["checks"]["health"].get("unlimited"),
            report["checks"]["health"].get("comfyAvailable"),
            report["checks"]["health"].get("magpieAvailable"),
            report["checks"]["model_count"] == 8,
            report["checks"]["all_comfyui_backend"],
            report["checks"]["visible_effect"],
            report["checks"]["browser_ok"],
        ])
    except Exception as e:
        report["errors"].append(repr(e))
        report["all_pass"] = False
    (OUT / "report_new_models_retry.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL_PASS", report.get("all_pass"), report.get("errors"), flush=True)
    return 0 if report.get("all_pass") else 1


if __name__ == "__main__":
    raise SystemExit(main())
