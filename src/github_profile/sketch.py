"""Self-contained paper illustrations with Excalifont and Rough.js strokes."""

from base64 import b64encode
from functools import cache
from importlib.resources import files
from math import atan2, cos, degrees, hypot, sin
from xml.sax.saxutils import escape

COLORS = {
    "light": dict(paper="#fcfaf1", ink="#292820", quiet="#615c50", guide="#bcb3a1",
                  blue="#315c97", red="#a63e37", yellow="#f4e4a6", lilac="#ede6f8"),
    "dark": dict(paper="#252622", ink="#f1ebd9", quiet="#c5bdad", guide="#807d70",
                 blue="#a6c8ff", red="#ffaba0", yellow="#453a22", lilac="#383246"),
}

# Generated with Rough.js 4.6.6 from a 100-unit line and a 10-unit circle.
STROKES = (
    "M1.57 1.65 C19.81 -2.79, 41.37 -0.9, 96.98 0.6 M1.26 -0.18 C20.66 -1.65, 42.12 -2.32, 100.75 -1.68",
    "M-0.43 -2.67 C19.78 -1.37, 39.26 -1.78, 103.18 2.39 M-0.21 0.19 C36.61 2.27, 73.58 1.48, 98.69 -0.22",
    "M-0.39 -1.88 C17.62 1.87, 42.54 -1.37, 99.2 3.14 M-0.02 1.53 C24.84 0.07, 49.97 -0.23, 99.81 -0.34",
    "M0.65 -1.22 C22.43 0.32, 37.4 -1.51, 99.32 0.7 M-0.65 -1.5 C22.66 -0.23, 40.46 0.22, 100.94 -0.42",
)
MARK = (
    "M1.83 -4.97 C2.57 -4.66, 2.16 -3.64, 2.66 -2.95 C3.16 -2.26, 4.55 -1.96, 4.84 -0.84 C5.12 0.28, 5.19 "
    "2.73, 4.37 3.79 C3.55 4.86, 1.07 5.44, -0.08 5.56 C-1.23 5.68, -1.97 5.26, -2.55 4.51 C-3.13 3.76, -3.39 "
    "2, -3.57 1.07 C-3.75 0.13, -3.82 -0.35, -3.61 -1.12 C-3.41 -1.9, -3.22 -2.79, -2.33 -3.6 C-1.44 -4.42, 1 "
    "-5.92, 1.73 -6.04 C2.47 -6.16, 2.34 -4.75, 2.09 -4.32 M-0.41 -4.44 C0.51 -5.2, 0.84 -5.98, 1.46 -5.56 "
    "C2.07 -5.15, 2.55 -2.95, 3.3 -1.96 C4.05 -0.96, 5.98 -0.52, 5.95 0.39 C5.93 1.31, 4.35 2.94, 3.15 3.53 "
    "C1.95 4.13, -0.14 3.56, -1.27 3.94 C-2.39 4.33, -2.9 6.5, -3.61 5.83 C-4.32 5.17, -5.61 1.32, -5.52 "
    "-0.05 C-5.42 -1.43, -3.56 -1.44, -3.03 -2.42 C-2.49 -3.4, -2.75 -5.57, -2.3 -5.93 C-1.84 -6.3, -0.65 "
    "-5.04, -0.3 -4.59"
)


@cache
def font_rule():
    font = files(__package__).joinpath("fonts", "Excalifont.woff2").read_bytes()
    data = b64encode(font).decode("ascii")
    return f"@font-face{{font-family:Excalifont;src:url(data:font/woff2;base64,{data}) format('woff2');}}"


def paper(width, height, title, description, theme, tint="paper"):
    colors = COLORS[theme]
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        f'<defs><style>{font_rule()}</style></defs>',
        f'<rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="5" fill="{colors[tint]}"/>',
        f'<g font-family="Excalifont, cursive" fill="{colors["ink"]}">',
    ]


def finish(lines):
    return "\n".join([*lines, "</g>", "</svg>"]) + "\n"


def letter(x, y, text, size, color=None, anchor="start"):
    fill = f' fill="{color}"' if color else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"{fill}>{escape(text)}</text>'


def stroke(x1, y1, x2, y2, color, width=1.35, variant=0):
    dx, dy = x2 - x1, y2 - y1
    angle = degrees(atan2(dy, dx))
    scale = hypot(dx, dy) / 100
    path = STROKES[variant % len(STROKES)]
    return (f'<path d="{path}" transform="translate({x1} {y1}) rotate({angle:.2f}) scale({scale:.4f} 1)" '
            f'fill="none" stroke="{color}" stroke-width="{width}" '
            'stroke-linecap="round" vector-effect="non-scaling-stroke"/>')


def arrow(x1, y1, x2, y2, color, variant=0):
    angle = atan2(y2 - y1, x2 - x1)
    lines = [stroke(x1, y1, x2, y2, color, variant=variant)]
    for offset in (-0.52, 0.52):
        x = round(x2 - 13 * cos(angle + offset), 1)
        y = round(y2 - 13 * sin(angle + offset), 1)
        lines.append(stroke(x, y, x2, y2, color, width=1.15, variant=variant))
    return lines


def ink_mark(x, y, color, scale=1):
    return (f'<path d="{MARK}" transform="translate({x} {y}) scale({scale})" '
            f'fill="none" stroke="{color}" stroke-width="1.15" stroke-linecap="round"/>')
