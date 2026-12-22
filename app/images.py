"""Thumbnail: title over an AI background (optional) or a plain colour."""
import base64, io, textwrap
import httpx
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
from .core import *
from .video import FONT

def background(prompt):
    key, model = env("IMAGE_API_KEY"), env("IMAGE_MODEL")
    if not (key and model): raise Rejected("IMAGE_API_KEY / IMAGE_MODEL সেট করা নেই")
    r = httpx.post(env("IMAGE_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/images/generations",
        headers={"Authorization": f"Bearer {key}"}, timeout=180,
        json={"model": model, "prompt": f"Background illustration, no text: {prompt[:500]}"})
    r.raise_for_status()
    item = r.json()["data"][0]
    raw = base64.b64decode(item["b64_json"]) if item.get("b64_json") else httpx.get(item["url"], timeout=60).content
    return Image.open(io.BytesIO(raw)).convert("RGB")

def thumbnail(title, ai=False):
    size = (1280, 720)
    if ai: im = ImageEnhance.Brightness(ImageOps.fit(background(title), size)).enhance(0.45)
    else: im = Image.new("RGB", size, "#0f3d3a")
    draw, font = ImageDraw.Draw(im), ImageFont.truetype(FONT, 76)
    lines = textwrap.wrap(title.strip(" #*"), 26)[:4]
    y = (720 - len(lines) * 110) // 2
    for line in lines:
        draw.text((640, y), line, font=font, fill="#fff6e0", anchor="ma", stroke_width=2, stroke_fill="#000"); y += 110
    out = io.BytesIO(); im.save(out, "JPEG", quality=88)
    return out.getvalue()
