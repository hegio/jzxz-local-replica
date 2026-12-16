from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "verification" / "models"
DEST = ROOT / "verification" / "comparison_sheet.png"

FILES = [
    ("Base / source", OUT / "base.png"),
    ("Render V1 - SDXL + Canny ControlNet", OUT / "comfy_IL-perfectionRealisticILXL_33.safetensors.png"),
    ("Realistic V2 - z-image (recommended)", OUT / "comfy_z-image-turbo-bf16-aio.safetensors.png"),
    ("All-round - Qwen-Image", OUT / "comfy_Rebalance_v1.safetensors.png"),
    ("Magpie prompt enhancer + z-image", OUT / "magpie_auto_hy4flash-free.png"),
]

W = 760
H = 455
PAD = 14
LABEL = 30
COLS = 2
rows = (len(FILES) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * (W + PAD) + PAD, rows * (H + LABEL + PAD) + PAD), "white")
draw = ImageDraw.Draw(sheet)

for i, (label, path) in enumerate(FILES):
    if not path.exists():
        continue
    with Image.open(path) as im:
        im = im.convert("RGB")
        ratio = min(W / im.width, H / im.height)
        im = im.resize((int(im.width * ratio), int(im.height * ratio)))
    x = PAD + (i % COLS) * (W + PAD)
    y = PAD + (i // COLS) * (H + LABEL + PAD)
    sheet.paste(im, (x + (W - im.width) // 2, y + LABEL + (H - im.height) // 2))
    draw.text((x + 4, y + 6), label, fill="black")

sheet.save(DEST)
print(DEST)
