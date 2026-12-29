"""Draws the plan of a zone to scale, out of the same numbers that build it:
python3 plano.py universidad file.png"""
import importlib
import os
import sys

SHADE = dict(R="#8e8d94", W="#d8cfbd", Q="#ece3cf", G="#a8cf8c", P="#c79a66", A="#a9a49c", X="#ffffff")
FONT = "/System/Library/Fonts/Supplemental/Arial{}.ttf"


def draw(plan, path, scale=14, margin=60):
    from PIL import Image, ImageDraw, ImageFont
    x0, z0, x1, z1 = plan.SIZE
    x0, z0, x1, z1 = x0 - 4, z0 - 4, x1 + 4, z1 + 4
    to = lambda x, z: (margin + (x - x0) * scale, margin + (z - z0) * scale)
    im = Image.new("RGB", (round(2 * margin + (x1 - x0) * scale), round(2 * margin + (z1 - z0) * scale)), "#f4efe4")
    d = ImageDraw.Draw(im)
    font = lambda size, bold=False: ImageFont.truetype(FONT.format(" Bold" if bold else ""), size)
    for kind, form, *rest in plan.GROUND:
        if form == "rect":
            d.rectangle([*to(rest[0], rest[1]), *to(rest[2], rest[3])], fill=SHADE[kind])
        elif form == "way":
            d.line([to(*p) for p in rest[0]], fill=SHADE[kind], width=round(rest[1] * scale), joint="curve")
        else:
            (a, b), r = to(rest[0], rest[1]), rest[2] * scale
            d.ellipse([a - r, b - r, a + r, b + r], fill=SHADE[kind])
    for box in ((0, 0, margin, im.height), (im.width - margin, 0, im.width, im.height), (0, 0, im.width, margin), (0, im.height - margin, im.width, im.height)):
        d.rectangle(box, fill="#f4efe4")
    for x, z in plan.TREES:
        a, b = to(x, z)
        d.ellipse([a - 17, b - 17, a + 17, b + 17], fill="#6da052", outline="#4c7a37")
    for form, color, *rest in plan.DRAWN:
        if form == "box":
            d.rectangle([*to(*rest[:2]), *to(*rest[2:4])], fill=color, outline=rest[4] if len(rest) > 4 else None, width=5)
        else:
            d.line([to(*p) for p in rest[0]], fill=color, width=5)
    for storey, dx, dz in plan.DRAW_ROOMS:
        for name, a, b, c, e in plan.ROOMS[storey]:
            d.rectangle([*to(a + dx, b + dz), *to(c + dx, e + dz)], fill="#fff7ea", outline="#c4553f", width=2)
            text = name.replace(" ", "\n") if c - a < 9 else name
            d.multiline_text(to((a + c) / 2 + dx, (b + e) / 2 + dz), text, font=font(12 if c - a < 4 else 14), fill="#5a2c20", anchor="mm", align="center")
    for text, x, z, size in plan.LABELS:
        d.text(to(x, z), text, font=font(size, True), fill="#26221e", anchor="mm")
    for text, x, z in plan.BLOCKED:
        d.text(to(x, z), text, font=font(15, True), fill="#b01f18", anchor="lm" if x < 56 else "rm")
    for x, z in plan.WANDER:
        a, b = to(x, z)
        d.line([a - 7, b - 7, a + 7, b + 7], fill="#8a2be2", width=3)
        d.line([a - 7, b + 7, a + 7, b - 7], fill="#8a2be2", width=3)
    a, b = to(*plan.START)
    d.ellipse([a - 11, b - 11, a + 11, b + 11], fill="#1f62c9")
    d.text((a + 18, b), "start / from_26 / to_26", font=font(16, True), fill="#1f62c9", anchor="lm")
    d.line([margin, im.height - 28, margin + 20 * scale, im.height - 28], fill="black", width=6)
    d.text((margin + 20 * scale + 12, im.height - 28), "20 m", font=font(18), fill="black", anchor="lm")
    d.text((im.width / 2, 28), plan.TITLE, font=font(19), fill="black", anchor="mm")
    im.save(path)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    draw(importlib.import_module(f"{sys.argv[1]}_plan"), sys.argv[2])
