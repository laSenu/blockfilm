"""Draws shirts and pants (classic 585x559 templates). Styles: tee, plain, stripes, sweater, hoodie, jacket, overall, suit | jeans, joggers, shorts, skirt
   from bf:  python bf.py outfit NAME STYLE #color1 [#color2]"""
import os
from PIL import Image, ImageDraw
S = 4; TORSO = ((165, 64), (231, 128), (361, 64), (427, 128)); ARMS = ((19, 85, 151, 217), (308, 374, 440, 506)); PANTS = ("jeans", "joggers", "shorts", "skirt")
def col(c): c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
def shade(c, k): return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)
def make(path, style, c1, c2="#fff4e6"):
    a, b = col(c1), col(c2); d2 = shade(a, .8); im = Image.new("RGBA", (585 * S, 559 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def R(x, y, w, h, c): d.rectangle([x * S, y * S, (x + w) * S - 1, (y + h) * S - 1], fill=c)
    def body(c): [R(x, 74, w, 128, c) for x, w in TORSO]; R(231, 8, 128, 64, c); R(231, 204, 128, 64, c)
    def sleeves(c, l, cuff=None): [(R(x, 355, 64, l, c), cuff and R(x, 355 + l - 9, 64, 9, cuff)) for s in ARMS for x in s]; [R(x, 289, 64, 64, c) for x in (217, 308)]
    def collar(c, inner): d.pieslice([261 * S, 48 * S, 329 * S, 100 * S], 0, 180, fill=c); d.pieslice([269 * S, 52 * S, 321 * S, 92 * S], 0, 180, fill=inner); d.pieslice([457 * S, 58 * S, 525 * S, 90 * S], 0, 180, fill=c)
    def soft(x, w, y0, y1, k): # gentle vertical shading so the shirt does not look flat
        for y in range(y0, y1): pass
    if style in PANTS:
        long = {"jeans": 92, "joggers": 94, "shorts": 46, "skirt": 34}[style]; body(a); [R(x, 74, w, 12, d2) for x, w in TORSO]
        for i, s in enumerate(ARMS):
            for x in s:
                R(x, 355, 64, long, a)
                if style == "jeans": R(x, 355 + long - 7, 64, 7, shade(a, 1.25)); R(x + 31, 355, 2, long, shade(a, .88))
                if style == "joggers": R(x, 355 + long - 8, 64, 8, d2)
                if style in ("shorts", "skirt"): R(x, 355 + long - 4, 64, 4, d2); R(x, 432, 64, 15, (250, 250, 250, 255))
                R(x, 447, 64, 36, b); R(x, 474, 64, 9, (246, 244, 240, 255)); R(x, 472, 64, 2, shade(b, .8))
            v = (217, 308)[i]; [R(v + 18, y, 28, 4, (252, 252, 252, 255)) for y in (450, 458)]; R(v, 289, 64, 64, a); R(v, 485, 64, 64, (236, 232, 226, 255))
            if style == "joggers": R((85, 440 - 66)[i] + 27, 355, 9, long, b)
        if style in ("jeans", "shorts"): R(238, 78, 34, 5, shade(a, .7)); R(318, 78, 34, 5, shade(a, .7)); R(292, 74, 6, 11, (240, 200, 120, 255)); [R(x, 100, 34, 34, shade(a, .9)) for x in (440, 508)]
    else:
        lange = {"tee": 48, "plain": 48, "sweater": 98, "stripes": 58, "hoodie": 96, "jacket": 96, "overall": 48, "suit": 96}[style]; body(b if style == "overall" else a); sleeves(b if style == "overall" else a, lange, d2 if style in ("hoodie", "jacket", "sweater") else shade(b if style == "overall" else a, .9))
        if style == "stripes":
            for x, w in TORSO: [R(x, y, w, 11, b) for y in range(85, 200, 22)]
            for s in ARMS: [R(x, y, 64, 10, b) for x in s for y in range(366, 355 + lange - 9, 22)]
            [R(x, 74, w, 6, a) for x, w in TORSO]
        if style in ("tee", "plain", "stripes", "overall"): collar(shade(b if style == "overall" else a, .86), (0, 0, 0, 0) if False else shade(b if style == "overall" else a, .62)); [R(x, 197, w, 5, shade(b if style == "overall" else a, .86)) for x, w in TORSO if style != "overall"]
        if style == "tee": d.rounded_rectangle([252 * S, 116 * S, 338 * S, 128 * S], 6 * S, fill=b); d.rounded_rectangle([266 * S, 133 * S, 324 * S, 139 * S], 3 * S, fill=b)
        if style == "sweater":      # roll neck, ribbed hem and cuffs, two quiet stripes over the chest
            [R(x, 74, w, 9, shade(a, .9)) for x, w in TORSO]; [R(x, 188, w, 14, d2) for x, w in TORSO]; [R(x + i, 189, 1, 12, shade(a, .7)) for x, w in TORSO for i in range(3, w, 6)]; [R(x + i, 445, 1, 7, shade(a, .7)) for s in ARMS for x in s for i in range(3, 64, 6)]
            [R(x, y, w, 5, b) for x, w in TORSO for y in (112, 122)]
        if style == "hoodie":
            [R(x, 188, w, 14, d2) for x, w in TORSO]; d.pieslice([255 * S, 38 * S, 335 * S, 110 * S], 0, 180, fill=d2); d.pieslice([266 * S, 48 * S, 324 * S, 94 * S], 0, 180, fill=b); d.pieslice([446 * S, 20 * S, 536 * S, 132 * S], 0, 180, fill=d2)
            [R(x, 104, 3, 26, b) for x in (281, 306)]; d.polygon([(p * S, q * S) for p, q in ((262, 150), (328, 150), (342, 180), (342, 186), (248, 186), (248, 180))], fill=shade(a, .9))
        if style == "jacket":
            [R(x, 190, w, 12, b) for x, w in TORSO]; [R(x, 440, 64, 11, b) for s in ARMS for x in s]; R(282, 74, 26, 116, (250, 248, 244, 255)); R(278, 74, 4, 128, d2); R(308, 74, 4, 128, d2); collar(b, (250, 248, 244, 255)); R(240, 148, 28, 4, d2); R(322, 148, 28, 4, d2)
        if style == "overall":
            [R(x, 134, w, 68, a) for x, w in TORSO]; R(258, 104, 74, 34, a); [R(x, 74, 11, 36, a) for x in (258, 321)]; [R(x, 74, 11, 62, a) for x in (454, 517)]; [d.ellipse([x * S, 104 * S, (x + 7) * S, 111 * S], fill=(248, 214, 120, 255)) for x in (260, 323)]; d.rounded_rectangle([274 * S, 116 * S, 316 * S, 140 * S], 4 * S, fill=d2)
        if style == "suit":
            d.polygon([(p * S, q * S) for p, q in ((270, 74), (320, 74), (295, 140))], fill=(250, 250, 250, 255)); d.polygon([(p * S, q * S) for p, q in ((290, 78), (300, 78), (304, 122), (295, 136), (286, 122))], fill=b); d.line([(266 * S, 74 * S), (295 * S, 144 * S), (324 * S, 74 * S)], fill=d2, width=6 * S); R(294, 144, 2, 58, d2); [d.ellipse([297 * S, y * S, 302 * S, (y + 5) * S], fill=d2) for y in (156, 174)]
    # soft shade at the bottom of every body part: gives volume
    px = im.load(); im = im.resize((585, 559), Image.LANCZOS); q = im.load()
    for x, w in TORSO:
        for y in range(150, 202):
            k = 1 - .10 * (y - 150) / 52
            for i in range(x, x + w): r = q[i, y]; q[i, y] = (int(r[0] * k), int(r[1] * k), int(r[2] * k), r[3])
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True); im.save(path)
if __name__ == "__main__": import sys; make(*sys.argv[1:])
