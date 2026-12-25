"""Buat ikon PWA (assets/icons/*.png): 練 tinta sumi di kertas latihan berkotak.

Sekali jalan, hasil PNG di-commit (build tidak butuh Pillow).
Butuh Pillow + font Klee One SemiBold di tools/cache/KleeOne-SemiBold.ttf
(https://github.com/google/fonts/raw/main/ofl/kleeone/KleeOne-SemiBold.ttf, SIL OFL).
Pemakaian: python3 tools/make_icons.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT = os.path.join(HERE, 'cache', 'KleeOne-SemiBold.ttf')
OUT = os.path.join(ROOT, 'assets', 'icons')
PAPER, INK, GUIDE, CELL = (247, 244, 238), (31, 27, 22), (217, 207, 191), (253, 251, 247)


def dashed(d, a, b, w, dash, gap):
    (x0, y0), (x1, y1) = a, b
    length = max(abs(x1 - x0), abs(y1 - y0))
    t = 0
    while t < length:
        e = min(t + dash, length)
        if x0 == x1:
            d.line([(x0, y0 + t), (x0, y0 + e)], fill=GUIDE, width=w)
        else:
            d.line([(x0 + t, y0), (x0 + e, y0)], fill=GUIDE, width=w)
        t += dash + gap


def icon(size, cell_frac, glyph_frac):
    s = 4  # supersampling
    S = size * s
    im = Image.new('RGB', (S, S), PAPER)
    d = ImageDraw.Draw(im)
    c = S * cell_frac
    x0 = (S - c) / 2
    x1 = x0 + c
    lw = max(1, round(S * 0.008))
    d.rounded_rectangle([x0, x0, x1, x1], radius=S * 0.04, fill=CELL, outline=GUIDE, width=lw)
    mid = S / 2
    dashed(d, (mid, x0 + lw * 2), (mid, x1 - lw * 2), lw, S * 0.03, S * 0.025)
    dashed(d, (x0 + lw * 2, mid), (x1 - lw * 2, mid), lw, S * 0.03, S * 0.025)
    font = ImageFont.truetype(FONT, int(S * glyph_frac))
    l, t, r, b = d.textbbox((0, 0), '練', font=font)
    d.text(((S - (r - l)) / 2 - l, (S - (b - t)) / 2 - t), '練', font=font, fill=INK)
    return im.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = {
        'icon-192.png': (192, 0.84, 0.62),
        'icon-512.png': (512, 0.84, 0.62),
        # maskable: isi di dalam zona aman 80 persen
        'icon-maskable-512.png': (512, 0.70, 0.50),
        'apple-touch-icon-180.png': (180, 0.80, 0.58),
        'favicon-32.png': (32, 0.94, 0.80),
    }
    for name, (size, cf, gf) in jobs.items():
        icon(size, cf, gf).save(os.path.join(OUT, name), optimize=True)
        print(name, size)


if __name__ == '__main__':
    main()
