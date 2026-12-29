"""Generates assets/hero.svg and assets/hero-static.svg.

Usage: pip install fonttools && python scripts/hero.py path/to/Archivo[wdth,wght].ttf
"""
import math
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

W, H = 1200, 440
ROWS, COLS, FRAMES = 30, 101, 8
SECONDS = 16
HORIZON = 205
BG = "#07090f"
BLUE, RED = "#4da3ff", "#ff4d5e"

# x, depth (0 back, 1 front), radius, height, orbit in x, orbit in depth, phase
BLUE_HILLS = [
    (0.47, 0.42, 0.090, 150, 0.050, 0.10, 0.0),
    (0.20, 0.80, 0.110, 70, 0.040, 0.08, 2.1),
    (0.66, 0.88, 0.070, 80, 0.060, 0.06, 4.0),
]
RED_HILLS = [
    (0.80, 0.40, 0.100, 185, 0.045, 0.10, 3.1),
    (0.44, 0.86, 0.080, 75, 0.060, 0.07, 5.2),
    (0.95, 0.80, 0.080, 85, 0.030, 0.09, 1.2),
]


def pressure(hills, x, depth, t):
    total = 0
    for cx, cd, r, height, ox, od, phase in hills:
        a = 2 * math.pi * t + phase
        dx = (x - cx - ox * math.cos(a)) / r
        dd = (depth - cd - od * math.sin(a)) / (r * 2.4)
        total += height * (0.78 + 0.22 * math.sin(a + 1)) * math.exp(-(dx * dx + dd * dd))
    return total


def row_path(side, row, t):
    depth = row / (ROWS - 1)
    base = HORIZON + (H - HORIZON + 12) * depth**1.35
    scale = 0.72 + 0.5 * depth
    zoom = 1.25 - 0.25 * depth
    ys = []
    for i in range(COLS + 1):
        x = 0.5 + (i / COLS - 0.5) * zoom
        blue = pressure(BLUE_HILLS, x, depth, t)
        red = pressure(RED_HILLS, x, depth, t)
        lead = blue - red if side == "blue" else red - blue
        # Smooth max(lead, 0), so the two surfaces meet without a crease.
        lift = (lead + math.sqrt(lead * lead + 60)) / 2
        ripple = 1.3 * math.sin(i * 0.55 + row * 1.7)
        ys.append(round(base - scale * lift + ripple))
    step = (W + 20) // COLS
    d = f"M-10 {ys[0]}l"
    d += " ".join(f"{step} {b - a}" for a, b in zip(ys, ys[1:])).replace(" -", "-")
    return d + f"V{H + 20}H-10z", base, scale


def lettering(font_path, text, size, x, y):
    font = instantiateVariableFont(TTFont(font_path), {"wdth": 125, "wght": 800})
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    k = size / font["head"].unitsPerEm
    out = []
    for ch in text:
        pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v)))
        glyphs[cmap[ord(ch)]].draw(pen)
        out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.4f} {-k:.4f})" d="{pen.getCommands()}"/>')
        x += glyphs[cmap[ord(ch)]].width * k - size * 0.015
    return "".join(out)


def build(name, animated):
    defs, body = [], []
    for row in range(ROWS):
        near = row / (ROWS - 1)
        for side, color in (("blue", BLUE), ("red", RED)):
            frames = [row_path(side, row, f / FRAMES) for f in range(FRAMES)]
            _, base, scale = frames[0]
            gid = f"{side[0]}{row}"
            defs.append(
                f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" x2="0" '
                f'y1="{base:.0f}" y2="{base - 130 * scale:.0f}">'
                f'<stop stop-color="{color}" stop-opacity="{0.10 + 0.14 * near:.2f}"/>'
                f'<stop offset=".35" stop-color="{color}" stop-opacity=".85"/>'
                f'<stop offset="1" stop-color="#fff"/></linearGradient>'
            )
            anim = ""
            if animated:
                values = ";".join(p[0] for p in frames + frames[:1])
                anim = f'<animate attributeName="d" dur="{SECONDS}s" repeatCount="indefinite" values="{values}"/>'
            body.append(f'<path d="{frames[0][0]}" stroke="url(#{gid})" stroke-width="{0.9 + 0.8 * near:.2f}">{anim}</path>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Iznardo">'
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>'
        f'<radialGradient id="bg" cx=".62" cy=".5" r=".6"><stop stop-color="#1e1140"/><stop offset="1" stop-color="{BG}"/></radialGradient>'
        f'{"".join(defs)}</defs>'
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#bg)"/>'
        f'<g fill="{BG}" stroke-linejoin="round">{"".join(body)}</g>'
        f'<g fill="#f2f4fa">{name}</g></g></svg>'
    )


if __name__ == "__main__":
    assets = Path(__file__).resolve().parent.parent / "assets"
    assets.mkdir(exist_ok=True)
    name = lettering(sys.argv[1], "Iznardo", 118, 48, 134)
    for filename, animated in (("hero.svg", True), ("hero-static.svg", False)):
        svg = build(name, animated)
        (assets / filename).write_text(svg, encoding="utf-8")
        print(filename, len(svg) // 1024, "KB")
