"""The lettering of the game: capitals of one width of stroke with cut corners, like
what is painted with a stencil on a wall. Written here from nothing.
python3 art/src/letra.py prototype/src/interface -> letra.woff (heavy), letra-fina.woff (small words)"""
import math, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

CAP, UPM = 700, 1000


def face(w, wide, gap, name):
    """@param w stroke, @param wide width of an O, @param gap to the next letter"""
    h, C = w / 2, 74 if w > 120 else 66
    L, R, B, T, M = h, wide - h, h, CAP - h, CAP / 2 + 8  # lines in the middle of the strokes

    def line(points, w=w):
        """Outline of a stroke through the points, its joints mitred."""
        half, closed = w / 2, points[0] == points[-1]
        p = points[:-1] if closed else points
        n, left, right = len(p), [], []
        for i in range(n):
            a = p[i - 1] if i or closed else None
            b = p[(i + 1) % n] if i < n - 1 or closed else None
            unit = lambda q, r: ((r[0] - q[0]) / math.dist(q, r), (r[1] - q[1]) / math.dist(q, r))
            d0 = unit(a, p[i]) if a else unit(p[i], b)
            d1 = unit(p[i], b) if b else d0
            m = (-(d0[1] + d1[1]), d0[0] + d1[0]); s = math.hypot(*m); m = (m[0] / s, m[1] / s)
            k = half / max(0.4, m[0] * -d0[1] + m[1] * d0[0])
            left.append((p[i][0] + m[0] * k, p[i][1] + m[1] * k)); right.append((p[i][0] - m[0] * k, p[i][1] - m[1] * k))
        return [left, right[::-1]] if closed else [left + right[::-1]]

    def slope(x0, y0, x1, y1, w=w):
        """A leaning stroke, cut level at both ends; x is its middle there."""
        half = w / 2 * math.dist((x0, y0), (x1, y1)) / abs(y1 - y0)
        return [[(x0 - half, y0), (x0 + half, y0), (x1 + half, y1), (x1 - half, y1)]]

    def block(x0, y0, x1, y1):
        return [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]

    ring = [(L + C, B), (L, B + C), (L, T - C), (L + C, T), (R - C, T), (R, T - C), (R, B + C), (R - C, B), (L + C, B)]
    bowl = lambda y0, y1, x=R: [(L, y1), (x - C, y1), (x, y1 - C), (x, y0 + C), (x - C, y0), (L, y0)]
    stem = lambda x=L: block(x - h, 0, x + h, CAP)
    e = wide * 0.86
    G = {}  # name: (width, outlines)
    def put(c, width, *parts): G[c] = (width, [o for part in parts for o in part])
    slab = 1.13 * w  # leaning strokes look thinner
    put("A", wide, line([(L, 0), (L, T - C), (L + C, T), (R - C, T), (R, T - C), (R, 0)]), block(L, 190, R, 190 + w * 0.86))
    put("B", wide, stem(), line(bowl(M, T, R - 14)), line(bowl(B, M)))
    put("C", wide, line([(R, CAP * 0.66), (R, T - C), (R - C, T), (L + C, T), (L, T - C), (L, B + C), (L + C, B), (R - C, B), (R, B + C), (R, CAP * 0.34)]))
    put("D", wide, stem(), line(bowl(B, T)))
    put("E", e, stem(), block(L, CAP - w, e, CAP), block(L, M - h, e - 34, M + h), block(L, 0, e, w))
    put("F", e - 8, stem(), block(L, CAP - w, e - 8, CAP), block(L, M - h - 20, e - 40, M + h - 20))
    put("G", wide, line([(R, CAP * 0.7), (R, T - C), (R - C, T), (L + C, T), (L, T - C), (L, B + C), (L + C, B), (R - C, B), (R, B + C), (R, M - 10)]), block(wide * 0.52, M - 10 - w * 0.45, R + h, M - 10 + w * 0.45))
    put("H", wide, stem(), stem(R), block(L, M - h, R, M + h))
    put("I", w, stem())
    put("J", wide - 16, line([(R - 16, CAP), (R - 16, B + C), (R - 16 - C, B), (L + C, B), (L, B + C), (L, 215)]))
    put("K", wide + 8, stem(), slope(L + w * 0.5, CAP * 0.36, R + 4, CAP, slab), slope(R + 8, 0, L + w * 0.95, CAP * 0.56, slab))
    put("L", e - 14, stem(), block(L, 0, e - 14, w))
    m = wide * 1.32
    put("M", m, stem(), stem(m - h), slope(m / 2, CAP * 0.2, L + w * 0.1, CAP, slab * 0.9), slope(m / 2, CAP * 0.2, m - h - w * 0.1, CAP, slab * 0.9))
    put("N", wide + 14, stem(), stem(R + 14), slope(R + 14 - w * 0.12, 0, L + w * 0.12, CAP, slab * 0.92))
    put("O", wide, line(ring))
    put("P", wide, stem(), line(bowl(CAP * 0.38, T)))
    put("Q", wide, line(ring), slope(R + 34, -70, R - 74, 150, slab * 0.86))
    put("R", wide + 4, stem(), line(bowl(CAP * 0.4, T)), slope(R + 4, 0, R - 72, CAP * 0.42, slab))
    put("S", wide, line([(R, CAP * 0.7), (R, T - C), (R - C, T), (L + C, T), (L, T - C), (L, M + C * 0.8), (L + C, M), (R - C, M), (R, M - C * 0.8), (R, B + C), (R - C, B), (L + C, B), (L, B + C), (L, CAP * 0.3)]))
    t = wide * 0.96
    put("T", t, block(0, CAP - w, t, CAP), stem(t / 2))
    put("U", wide, line([(L, CAP), (L, B + C), (L + C, B), (R - C, B), (R, B + C), (R, CAP)]))
    put("V", wide + 10, slope(wide / 2 + 5, 0, L + 2, CAP, slab), slope(wide / 2 + 5, 0, R + 8, CAP, slab))
    q = wide * 1.44
    put("W", q, slope(q * 0.29, 0, L, CAP, slab * 0.92), slope(q * 0.29, 0, q / 2, CAP * 0.86, slab * 0.8), slope(q * 0.71, 0, q / 2, CAP * 0.86, slab * 0.8), slope(q * 0.71, 0, q - h, CAP, slab * 0.92))
    put("X", wide + 10, slope(L + 2, 0, R + 8, CAP, slab), slope(R + 8, 0, L + 2, CAP, slab))
    put("Y", wide + 10, slope(wide / 2 + 5, CAP * 0.34, L + 2, CAP, slab), slope(wide / 2 + 5, CAP * 0.34, R + 8, CAP, slab), block(wide / 2 + 5 - h, 0, wide / 2 + 5 + h, CAP * 0.42))
    put("Z", e + 10, block(0, CAP - w, e + 10, CAP), block(0, 0, e + 10, w), slope(h + 10, w * 0.4, e + 10 - h - 10, CAP - w * 0.4, slab))
    # Figures, all as wide as each other.
    f = wide - 6; r = f - h
    put("0", f, line([(L + C, B), (L, B + C), (L, T - C), (L + C, T), (r - C, T), (r, T - C), (r, B + C), (r - C, B), (L + C, B)]))
    put("1", f, block(f / 2 - h + 26, 0, f / 2 + h + 26, CAP), [[(f / 2 - h - 74, CAP - w * 1.25), (f / 2 - h + 26, CAP - w * 1.25), (f / 2 + 26, CAP), (f / 2 - h + 26, CAP), (f / 2 - h - 74, CAP - 74)]])
    put("2", f, line([(L, CAP * 0.72), (L, T - C), (L + C, T), (r - C, T), (r, T - C), (r, CAP * 0.56)]), slope(h + 12, w * 0.5, r, CAP * 0.57, slab), block(0, 0, f, w))
    put("3", f, line([(L, CAP * 0.74), (L, T - C), (L + C, T), (r - C, T), (r, T - C), (r, M + C * 0.8), (r - C * 0.8, M), (r, M - C * 0.8), (r, B + C), (r - C, B), (L + C, B), (L, B + C), (L, CAP * 0.26)]), block(f * 0.32, M - h, r - C * 0.6, M + h))
    put("4", f, block(r - h - 22, 0, r + h - 22, CAP), slope(L - 4, 150 + w * 0.4, r - 50, CAP, slab * 0.9), block(0, 140, f, 140 + w))
    put("5", f, block(L - h, M - 6, L + h, CAP), block(0, CAP - w, f - 14, CAP), line([(L, M + 34), (r - C, M + 34), (r, M + 34 - C), (r, B + C), (r - C, B), (L + C, B), (L, B + C), (L, CAP * 0.27)]))
    put("6", f, line([(r, CAP * 0.74), (r, T - C), (r - C, T), (L + C, T), (L, T - C), (L, B + C), (L + C, B), (r - C, B), (r, B + C), (r, M + 24 - C), (r - C, M + 24), (L, M + 24)]))
    put("7", f, block(0, CAP - w, f, CAP), slope(f * 0.36, 0, r - 4, CAP - w * 0.4, slab))
    put("8", f, line([(L + C, B), (L, B + C), (L, M - C * 0.8), (L + C * 0.8, M), (r - C * 0.8, M), (r, M - C * 0.8), (r, B + C), (r - C, B), (L + C, B)]), line([(L + C, M), (L + 8, M + C * 0.8), (L + 8, T - C), (L + C, T), (r - C, T), (r - 8, T - C), (r - 8, M + C * 0.8), (r - C, M), (L + C, M)]))
    put("9", f, line([(L, CAP * 0.26), (L, B + C), (L + C, B), (r - C, B), (r, B + C), (r, T - C), (r - C, T), (L + C, T), (L, T - C), (L, M - 24 + C), (L + C, M - 24), (r, M - 24)]))
    d = w * 0.96
    dot = lambda x, y=0: block(x, y, x + d, y + d)
    put(".", d, dot(0)); put(",", d, dot(0), [[(0, 0), (d, 0), (d * 0.35, -110), (-d * 0.1, -110)]])
    put(":", d, dot(0, 70), dot(0, 400)); put(";", d, dot(0, 400), dot(0, 0), [[(0, 0), (d, 0), (d * 0.35, -110), (-d * 0.1, -110)]])
    put("·", d, dot(0, M - d / 2)); put("-", 230, block(0, M - h * 0.8, 230, M + h * 0.8)); put("–", 330, block(0, M - h * 0.8, 330, M + h * 0.8)); put("—", 480, block(0, M - h * 0.8, 480, M + h * 0.8))
    put("/", 300, slope(h, -40, 300 - h, CAP + 40, w * 0.82)); put("+", 340, block(0, M - h, 340, M + h), block(170 - h, M - 170, 170 + h, M + 170))
    par = lambda s: [(110 + h if s else h, CAP + 50), (h if s else 110 + h, CAP - 90), (h if s else 110 + h, 90), (110 + h if s else h, -50)]
    put("(", 130 + w, line(par(True), w * 0.86)); put(")", 130 + w, line(par(False), w * 0.86))
    put("!", d, dot(0), block(0, 210, d, CAP)); put("¡", d, dot(0, CAP - d), block(0, 0, d, CAP - 210))
    ask = [(L, CAP * 0.72), (L, T - C), (L + C, T), (r - 20 - C, T), (r - 20, T - C), (r - 20, CAP * 0.56), (f / 2, CAP * 0.4), (f / 2, 210)]
    put("?", f - 20, line(ask), dot(f / 2 - d / 2)); put("¿", f - 20, line([(f - 20 - x, CAP - y) for x, y in ask]), dot(f - 20 - f / 2 - d / 2, CAP - d))
    put("'", d * 0.8, block(0, CAP - 230, d * 0.8, CAP)); put('"', d * 2.1, block(0, CAP - 230, d * 0.8, CAP), block(d * 1.3, CAP - 230, d * 2.1, CAP))
    chev = lambda x, s: line([(x + (120 if s else 0), M + 170), (x + (0 if s else 120), M), (x + (120 if s else 0), M - 170)], w * 0.7)
    put("«", 330, chev(50, True), chev(190, True)); put("»", 330, chev(20, False), chev(160, False)); put("‹", 190, chev(40, True)); put("›", 190, chev(30, False))
    put("%", 620, slope(180, 0, 440, CAP, w * 0.7), line([(h * 0.8, 440), (h * 0.8, CAP - h * 0.8), (200, CAP - h * 0.8), (200, 440), (h * 0.8, 440)], w * 0.7), line([(420, h * 0.8), (420, 260), (620 - h * 0.8, 260), (620 - h * 0.8, h * 0.8), (420, h * 0.8)], w * 0.7))
    arrow = [(0, M), (240, M + 240), (240, M + h * 0.9), (520, M + h * 0.9), (520, M - h * 0.9), (240, M - h * 0.9), (240, M - 240)]
    put("←", 520, [arrow]); put("→", 520, [[(520 - x, y) for x, y in arrow]])
    put("↑", 480, [[(240 + (y - M), 610 - x) for x, y in arrow]]); put("↓", 480, [[(240 + (y - M), 90 + x) for x, y in arrow]])
    lean = lambda x: [[(x - 60, CAP + 50), (x + 40, CAP + 50), (x + 110, CAP + 190), (x - 20, CAP + 190)]]
    wave = lambda x: line([(x - 130, CAP + 70), (x - 60, CAP + 140), (x + 50, CAP + 75), (x + 130, CAP + 145)], w * 0.56)
    for c, base in {"Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U"}.items(): put(c, G[base][0], G[base][1], lean(G[base][0] / 2))
    put("Ñ", G["N"][0], G["N"][1], wave(G["N"][0] / 2))
    put("Ü", wide, G["U"][1], block(wide / 2 - 130, CAP + 50, wide / 2 - 130 + d * 0.9, CAP + 50 + d * 0.9), block(wide / 2 + 130 - d * 0.9, CAP + 50, wide / 2 + 130, CAP + 50 + d * 0.9))

    names, cmap, glyphs, metrics = [".notdef", "space"], {32: "space", 160: "space"}, {}, {}
    side = gap / 2
    def draw(outlines):
        pen = TTGlyphPen(None)
        for o in outlines:
            # Every outline the same way round, so that they add up; the hole of a ring stays as it came.
            pts = [(round(x + side), round(y)) for x, y in o]
            pen.moveTo(pts[0]); [pen.lineTo(q) for q in pts[1:]]; pen.closePath()
        return pen.glyph()
    area = lambda o: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1]))
    for c, (width, outlines) in G.items():
        n = "u%04X" % ord(c); names.append(n); cmap[ord(c)] = n
        if c.lower() != c: cmap[ord(c.lower())] = n
        fixed = []
        i = 0
        while i < len(outlines):
            o = outlines[i]
            nested = i + 1 < len(outlines) and len(outlines[i + 1]) == len(o) and area(o) * area(outlines[i + 1]) < 0 and len(o) > 3 and _inside(outlines[i + 1], o)
            if nested:
                a, b = (o, outlines[i + 1]) if abs(area(o)) > abs(area(outlines[i + 1])) else (outlines[i + 1], o)
                fixed += [a if area(a) < 0 else a[::-1], b if area(b) > 0 else b[::-1]]; i += 2
            else: fixed.append(o if area(o) < 0 else o[::-1]); i += 1
        g = draw(fixed)
        if g.numberOfContours > 0: g.flags[0] |= 0x40
        glyphs[n] = g; metrics[n] = (round(width + gap), 0)
    empty = TTGlyphPen(None).glyph()
    glyphs[".notdef"] = glyphs["space"] = empty
    metrics[".notdef"] = metrics["space"] = (round(wide * 0.5 + gap * 0.4), 0)
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(names); fb.setupCharacterMap(cmap); fb.setupGlyf(glyphs)
    glyf = fb.font["glyf"]
    fb.setupHorizontalMetrics({n: (metrics[n][0], getattr(glyf[n], "xMin", 0) or 0) for n in names})
    fb.setupHorizontalHeader(ascent=900, descent=-200)
    fb.setupNameTable({"familyName": "Toque " + name, "styleName": "Regular"}); fb.setupOS2(sTypoAscender=900, sTypoDescender=-200, sTypoLineGap=0, usWinAscent=900, usWinDescent=200, sCapHeight=CAP); fb.setupPost()
    fb.font.flavor = "woff"
    return fb.font, G


def _inside(a, b):
    big, small = (a, b) if (max(x for x, _ in a) - min(x for x, _ in a)) > (max(x for x, _ in b) - min(x for x, _ in b)) else (b, a)
    return min(x for x, _ in small) >= min(x for x, _ in big) and max(x for x, _ in small) <= max(x for x, _ in big) and min(y for _, y in small) >= min(y for _, y in big) and max(y for _, y in small) <= max(y for _, y in big)


if __name__ == "__main__":
    out = sys.argv[1]
    heavy, G = face(128, 392, 46, "gruesa"); heavy.save(f"{out}/letra.woff")
    fine, _ = face(82, 372, 80, "fina"); fine.save(f"{out}/letra-fina.woff")
