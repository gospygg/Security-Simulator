"""Takes every picture in the manual from the running app and draws the numbered markers onto it.

Needs Playwright + Pillow (used on the build machine, not by players). Start the app first (python app.py), then:
    python tools/manual/shots.py            all figures
    python tools/manual/shots.py gs-home     one figure
Each figure in the content says which recipe (screen) to open and which elements to number. A marker whose element
can't be found stops the run - so a picture can never silently point at nothing.
"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import recipes  # noqa: E402

BASE = "http://127.0.0.1:8766"
W, H = 1600, 940
PINK = (255, 61, 110)


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def annotate(png, boxes, clip):
    im = Image.open(io.BytesIO(png)).convert("RGB")
    ox, oy = (clip["x"], clip["y"]) if clip else (0, 0)
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    f = font(17)
    placed = []
    for n, b in boxes:
        x0, y0, x1, y1 = b["x"] - ox, b["y"] - oy, b["x"] - ox + b["width"], b["y"] - oy + b["height"]
        d.rounded_rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], radius=6, outline=PINK + (255,), width=3)
        r = 14
        cx = min(max(x0 - 6, r + 2), im.width - r - 2)
        cy = min(max(y0 - 6, r + 2), im.height - r - 2)
        for _ in range(8):                               # don't let two numbers sit on top of each other
            if all((cx - px) ** 2 + (cy - py) ** 2 >= (2 * r + 4) ** 2 for px, py in placed):
                break
            cx = min(cx + 2 * r + 4, im.width - r - 2)
        placed.append((cx, cy))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PINK + (255,), outline=(255, 255, 255, 255), width=2)
        t = str(n)
        tw = d.textlength(t, font=f)
        d.text((cx - tw / 2, cy - 11), t, fill=(255, 255, 255, 255), font=f)
    im = Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")
    return im


def take(page, spec):
    rec = recipes.RECIPES.get(spec["shot"])
    if not rec:
        raise SystemExit(f"figure {spec['id']}: unknown recipe '{spec['shot']}'")
    rec(page)
    page.wait_for_timeout(500)
    boxes = []
    for mk in spec["marks"]:
        loc = page.locator(mk["sel"]).first
        try:
            loc.wait_for(state="visible", timeout=4000)
        except Exception:
            raise SystemExit(f"figure {spec['id']}: marker {mk['n']} - nothing visible matches {mk['sel']!r}")
        b = loc.bounding_box()
        if not b or b["width"] < 2:
            raise SystemExit(f"figure {spec['id']}: marker {mk['n']} has no size ({mk['sel']})")
        boxes.append((mk["n"], b))
    clip = None
    if spec.get("crop"):
        c = page.locator(spec["crop"]).first
        c.wait_for(state="visible", timeout=4000)
        b = c.bounding_box()
        pad = 10
        clip = {"x": max(0, b["x"] - pad), "y": max(0, b["y"] - pad)}
        clip["width"] = min(W - clip["x"], b["width"] + 2 * pad)
        clip["height"] = min(H - clip["y"], b["height"] + 2 * pad)
    png = page.screenshot(clip=clip) if clip else page.screenshot()
    im = annotate(png, boxes, clip)
    os.makedirs(build.IMG, exist_ok=True)
    out = os.path.join(build.IMG, spec["id"] + ".webp")
    im.save(out, "WEBP", quality=84, method=6)
    return out


def main(only=None):
    specs = build.figure_specs()
    todo = [s for s in specs.values() if not only or s["id"] in only]
    with sync_playwright() as p:
        br = p.chromium.launch()
        for spec in todo:
            ctx = br.new_context(viewport={"width": W, "height": H})
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            out = take(page, spec)
            if errs:
                raise SystemExit(f"figure {spec['id']}: page error {errs[0]}")
            print("  ", spec["id"], "->", os.path.relpath(out, build.APP))
            ctx.close()
        br.close()


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
